<script lang="ts">
	import { onMount } from 'svelte';
	import Invite from '#lib/Invite.svelte';
	import Profile from '#lib/Profile.svelte';
	import Login from '#lib/Login.svelte';
	import Author from '#lib/Author.svelte';
	import Brand from '#lib/Brand.svelte';
	import { api, modes, type Workspace, type Quiz, type Result, type Topic } from '#lib/types';
	let inviteOnly = $state(false),
		joinCode = $state('');
	let demoEnabled = $state(false);
	let data = $state<Workspace>(),
		loading = $state(true),
		error = $state(''),
		view = $state('Overview');
	let selected = $state(0),
		member = $state(0),
		mode = $state(0),
		filter = $state(''),
		roomName = $state('');
	let quiz = $state<Quiz>(),
		result = $state<Result>(),
		choice = $state<number | null>(null),
		confidence = $state<string | null>(null),
		hint = $state(''),
		left = $state(0),
		busy = $state(false);
	let text = $state(''),
		reply = $state(''),
		friction = $state(0);
	let teacher = $derived(data?.role === 'teacher');
	let person = $derived(data?.people?.find((p) => p.id === member) ?? data?.people?.[0]);
	let topics = $derived(data?.topics ?? []);
	let topic = $derived(topics.find((t) => t.id === selected) ?? topics.at(-1));
	let progress = $derived(person?.progress ?? {});
	let mistakes = $derived(topics.filter((t) => progress[t.id]?.problem));
	let due = $derived(
		topics
			.filter((t) => progress[t.id]?.due)
			.sort((a, b) => progress[a.id].due - progress[b.id].due)
	);
	let history = $derived(person?.history ?? []);
	let openAttempt = $derived(history.find((a) => !a.finished));
	let nav = $derived(
		teacher
			? ['Overview', 'Concept map', 'Class mistakes', 'Reviews', 'Class studio', 'Classrooms']
			: ['Overview', 'Concept map', 'Practice', 'Mistakes', 'Reviews', 'Classrooms']
	);
	const mobileLabels: Record<string, string> = {
		Overview: 'Home',
		'Concept map': 'Map',
		'Class mistakes': 'Errors',
		Mistakes: 'Errors',
		Reviews: 'Review',
		'Class studio': 'Studio',
		Classrooms: 'Classes',
		Practice: 'Practice'
	};
	let suggested = $derived(topics.find((t) => t.id === data?.next?.topic));
	const actionLabels: Record<string, string> = {
		Evaluation: 'Start evaluation',
		Practice: 'Guided practice',
		Check: 'Start unseen quiz'
	};
	const affected = (id: number) => data?.people.filter((p) => p.progress[id]?.problem).length ?? 0;
	const date = (n: number) =>
		new Date(n * 1000).toLocaleDateString('en', { month: 'short', day: 'numeric' });
	const get = (id: number) => topics.find((t) => t.id === id);
	const prereqs = (id: number) =>
		topics.filter((t) => data?.edges.some((e) => e.topic === id && e.requires === t.id));
	const status = (id: number) => progress[id]?.status ?? 'Not started';
	const tone = (id: number) =>
		({ Mastered: 'green', 'Active mistake': 'red', 'Needs review': 'amber' })[status(id)] ?? '';
	async function refresh(room = data?.room ?? 0) {
		data = await api<Workspace>('state?room=' + room);
	}
	async function run(fn: () => Promise<void>) {
		if (busy) return;
		busy = true;
		error = '';
		try {
			await fn();
		} catch (e) {
			error = (e as Error).message;
		} finally {
			busy = false;
		}
	}
	function open(page: string, n?: Topic) {
		view = page;
		error = '';
		result = undefined;
		reply = '';
		text = '';
		filter = '';
		if (n) {
			selected = n.id;
			mode =
				{ 'Minor mistake': 4, 'Question misunderstanding': 2 }[
					progress[n.id]?.problem?.result ?? ''
				] ?? 0;
		}
		window.scrollTo(0, 0);
	}
	async function start(kind: string, n = topic) {
		if (!n) return;
		await run(async () => {
			const q = await api<Quiz>(data?.room + '/start', { topic: n.id, mode: kind });
			quiz = q;
			selected = q.topic;
			choice = null;
			confidence = null;
			hint = '';
			result = undefined;
			left = q.deadline ? q.deadline - q.now : 0;
			expires = Date.now() + left * 1000;
		});
	}
	let expires = 0;
	async function submit() {
		await run(async () => {
			result = await api<Result>(data?.room + '/submit/' + quiz?.id, { choice, confidence });
			quiz = undefined;
			await refresh();
		});
	}
	async function ask() {
		await run(async () => {
			const r = await api<{ value: string; provider: string }>(
				data?.room + '/tutor?derive=' + (friction === 1),
				{ text: topic?.name + ' — ' + text }
			);
			reply = r.provider + ' · ' + r.value;
		});
	}
	async function enter() {
		await refresh();
		if (joinCode && data?.role === 'student') {
			try {
				const id = await api<number>('classroom', { name: joinCode });
				await refresh(id);
			} catch (e) {
				error = (e as Error).message;
				view = 'Classrooms';
			}
		}
		if (joinCode) window.history.replaceState(null, '', location.pathname);
	}
	onMount(() => {
		joinCode = new URLSearchParams(location.hash.slice(1)).get('join') ?? '';

		Promise.all([
			api<{ authenticated: boolean; demo: boolean }>('session'),
			api<{ invite_only: boolean }>('config')
		])
			.then(([session, config]) => {
				inviteOnly = config.invite_only;
				demoEnabled = session.demo;
				if (session.authenticated) return enter();
			})
			.catch((e) => {
				error = e.message;
			})
			.finally(() => (loading = false));
		const timer = setInterval(() => {
			if (quiz?.deadline) {
				left = Math.max(0, Math.ceil((expires - Date.now()) / 1000));
				if (!left && !busy && !error) submit();
			}
		}, 250);
		return () => clearInterval(timer);
	});
</script>

<svelte:head><title>Branch · Learning workspace</title></svelte:head>
{#if loading}<main class="loading"><Brand />Loading workspace…</main>
{:else if !data}<Login
		{demoEnabled}
		{joinCode}
		{inviteOnly}
		initialError={error}
		done={async () => {
			error = '';
			await enter();
		}}
	/>
{:else}
	<div class="shell">
		<aside>
			<Brand /><small>{teacher ? 'Teacher' : 'Student'} workspace</small>
			<nav aria-label="Workspace">
				{#each nav as page, i (i)}<button
						class={{ current: view === page }}
						aria-label={page}
						aria-current={view === page ? 'page' : undefined}
						disabled={!!quiz}
						onclick={() => open(page)}
					>
						<svg
							viewBox="0 0 24 24"
							width="19"
							height="19"
							fill="none"
							stroke="currentColor"
							stroke-width="1.7"
							stroke-linejoin="round"
							stroke-linecap="round"
							aria-hidden="true"
						>
							<path
								d={[
									'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
									'M9 3h6v5H9zM3 16h6v5H3zM15 16h6v5h-6zM12 8v4H6v4m6-4h6v4',
									teacher
										? 'M12 3a9 9 0 1 0 0 18 9 9 0 1 0 0-18M12 7v6m0 3h.1'
										: 'M12 3a9 9 0 1 0 0 18 9 9 0 1 0 0-18M10 8l6 4-6 4z',
									teacher
										? 'M3 6h18v15H3zM7 3v6m10-6v6M3 11h18'
										: 'M12 3a9 9 0 1 0 0 18 9 9 0 1 0 0-18M12 7v6m0 3h.1',
									teacher
										? 'M4 19l4-1L21 5l-3-3L5 15zM14 6l3 3'
										: 'M3 6h18v15H3zM7 3v6m10-6v6M3 11h18',
									'M2 8l10-5 10 5-10 5zM6 11v6q6 5 12 0v-6'
								][i]}
							/>
						</svg><span class="desktop-label">{page}</span><span class="mobile-label">
							{mobileLabels[page]}
						</span>
					</button>{/each}
			</nav>
			<footer>
				<Profile
					{data}
					sample={demoEnabled &&
						['student@branch.test', 'teacher@branch.test'].includes(data.email)}
					disabled={!!quiz}
					onSaved={(name, avatar) => {
						if (data) {
							data.display_name = name;
							data.avatar = avatar;
						}
					}}
				/>
				<button
					class="link"
					onclick={() =>
						run(async () => {
							await api('logout', {});
							location.reload();
						})}
				>
					Sign out
				</button>
			</footer>
		</aside>
		<main class="workspace">
			<header>
				<div>
					<small>{data.rooms.find((r) => r.id === data?.room)?.name ?? 'Branch'}</small>
					<h1>{quiz?.mode ?? (result ? 'Your result' : view)}</h1>
				</div>
				{#if teacher && data.people?.length}<select
						aria-label="Selected student"
						disabled={!!quiz}
						value={person?.id}
						onchange={(e) => (member = Number(e.currentTarget.value))}
					>
						{#each data.people as p (p.id)}<option value={p.id}>
								{p.display_name ? p.display_name + ' (' + p.email + ')' : p.email}{Object.keys(
									p.rules
								).length
									? ' · Custom'
									: ''}
							</option>{/each}
					</select>{/if}
			</header>
			{#if error}<div role="alert">{error}</div>{/if}
			{#if quiz}
				<section class="card stack">
					<div class="row">
						<small>{topic?.name}</small>{#if quiz.deadline}<b class="timer">{left}s</b>{/if}
					</div>
					<h2>{quiz.prompt}</h2>
					{#each quiz.options as option, i (i)}<button
							class={['answer', { current: choice === i }]}
							onclick={() => (choice = i)}
						>
							{'ABCD'[i]} &nbsp; {option}
						</button>{/each}
					<div class="row">
						{#each ['Minimum hint', 'Partial solution', 'Full solution'].slice(0, quiz.max_hint) as label, i (i)}<button
								onclick={() =>
									run(async () => {
										hint = await api(data?.room + '/hint/' + quiz?.id + '?level=' + (i + 1), {});
									})}
							>
								{label}
							</button>{/each}
					</div>
					{#if hint}<div class="lesson">{hint}</div>{/if}
					<label>
						Confidence · optional<select bind:value={confidence}>
							<option value={null}>Skip</option><option>Guessing</option><option>
								Somewhat sure
							</option><option>Sure</option>
						</select>
					</label>
					<button
						class="primary"
						disabled={busy || (choice === null && (!quiz.deadline || left > 0))}
						onclick={submit}
					>
						Submit answer
					</button>
				</section>
			{:else if result && topic}
				<section class="card stack">
					<small>{topic.name}</small>
					<h2>
						{result.result === 'Correct'
							? 'Correct'
							: result.result === 'Time pressure'
								? 'Time pressure'
								: 'Possible ' + result.result.toLowerCase()}
					</h2>
					<p>{result.reason}</p>
					<strong>{result.answer}</strong>
					<p>{result.solution}</p>
					{#if data.next && suggested}
						<div class="lesson">
							<strong>Next · {suggested.name}</strong>
							<p>{data.next.message}</p>
							<button
								disabled={busy}
								onclick={() => start(data?.next?.mode ?? 'Evaluation', suggested)}
							>
								{actionLabels[data.next.mode]} →
							</button>
						</div>
					{/if}
					{#if result.result !== 'Correct' && result.result !== 'Time pressure'}
						<h3>Which step was difficult?</h3>
						{#each prereqs(topic.id) as n (n.id)}<button onclick={() => open('Practice', n)}>
								Review {n.name} →
							</button>{/each}{/if}
					<div class="row">
						<button onclick={() => open('Practice', topic)}>Practice {topic.name}</button><button
							class="primary"
							onclick={() => open('Overview')}
						>
							Back to overview
						</button>
					</div>
				</section>
			{:else if !data.room || view === 'Classrooms'}
				<section class="card stack">
					{#if teacher}
						<section class="lesson">
							<small>Ready to teach · Algebra</small>
							<h2>Try a complete lesson</h2>
							<p>
								Start with 8 connected concepts and 15 questions. Invite your friend to solve a
								quadratic, practice factorization and try fresh questions. Progress starts empty.
							</p>
							<button
								class="primary"
								disabled={busy}
								onclick={() =>
									run(async () => {
										const id = await api<number>('algebra', {});
										await refresh(id);
										selected = 0;
										member = 0;
										open('Overview');
									})}
							>
								Create algebra lab
							</button>
						</section>
					{/if}
					<h2>{teacher ? 'Create a classroom' : 'Join a classroom'}</h2>
					<form
						onsubmit={(e) => {
							e.preventDefault();
							run(async () => {
								const id = await api<number>('classroom', { name: roomName });
								await refresh(id);
								roomName = '';
								open(teacher ? 'Class studio' : 'Overview');
							});
						}}
					>
						<label>
							{teacher ? 'Class name' : 'Invite code'}<input required bind:value={roomName} />
						</label><button class="primary">
							{teacher ? 'Create classroom' : 'Join classroom'}
						</button>
					</form>
					{#each data.rooms as r (r.id)}<button
							onclick={() =>
								run(async () => {
									await refresh(r.id);
									member = 0;
									selected = 0;
									open('Overview');
								})}
						>
							{r.name}
							{r.code ?? ''}
						</button>{/each}
				</section>
			{:else}
				{#if !teacher && openAttempt}<button
						class="primary"
						onclick={() => start(openAttempt.mode, get(openAttempt.topic))}
					>
						Resume open question →
					</button>{/if}
				{#if view === 'Overview'}
					{#if teacher}
						<Invite
							code={data.rooms.find((r) => r.id === data?.room)?.code ?? ''}
							count={data.people.length}
							refresh={() => run(() => refresh())}
						/>
					{/if}
					<div class="metrics">
						{#each [['Mastered', topics.filter((n) => status(n.id) === 'Mastered').length, 'green'], ['Active mistakes', mistakes.length, 'red'], ['Reviews scheduled', due.length, 'amber']] as m (m[0])}
							<div class="card">
								<span class={String(m[2])}>{m[0]}</span><strong>{m[1]}</strong>
							</div>{/each}
					</div>
					{#if suggested && !teacher}
						<section class="hero">
							<div>
								<small>Recommended next</small>
								<h2>{suggested.name}</h2>
								<p>{data.next?.message}</p>
								<button
									class="primary"
									disabled={busy}
									onclick={() => start(data?.next?.mode ?? 'Evaluation', suggested)}
								>
									{actionLabels[data.next?.mode ?? 'Evaluation']} →
								</button>
							</div>
							{#if data.rooms.find((r) => r.id === data?.room)?.name.startsWith('Algebra')}
								<div class="formula">
									x² + bx + c<br /><span>↙ &nbsp; ↘</span><br />(x + p)(x + q)
								</div>
							{/if}
						</section>
					{:else if !teacher && topics.length && !openAttempt}
						<section class="card">
							<h2>{due.length ? 'Progress saved' : 'Explore your lessons'}</h2>
							<p>
								{due.length
									? 'Open Reviews for your next check. Your teacher can add more questions.'
									: 'There are no fresh questions yet. Start with a concept.'}
							</p>
							<button onclick={() => open(due.length ? 'Reviews' : 'Concept map')}>
								{due.length ? 'View reviews' : 'Explore concepts'}
							</button>
						</section>
					{:else if !topics.length}<p>
							{teacher
								? 'Open Class studio to add your first curriculum and concept.'
								: 'Your teacher has not added concepts yet.'}
						</p>{/if}
					<div class="columns">
						<section class="card">
							<h2>Recent activity</h2>
							{#each history
								.filter((a) => a.finished)
								.slice(-6)
								.reverse() as a (a.id)}<div class="entry">
									<strong>{get(a.topic)?.name}</strong>
									<p>{a.prompt}</p>
									<small>
										{a.result} · {date(a.finished)} · Hint {a.level}
										{a.confidence ?? ''}
									</small>
								</div>{:else}<p>No completed questions yet.</p>{/each}
						</section>
						<section class="card">
							<h2>Upcoming reviews</h2>
							{#each due.slice(0, 5) as n (n.id)}<button
									class="entry"
									onclick={() => open('Reviews', n)}
								>
									{n.name}<b>{date(progress[n.id].due)}</b>
								</button>{:else}<p>Complete a question to schedule a review.</p>{/each}
						</section>
					</div>
				{:else if view === 'Class studio' && teacher}
					<label>
						Selected concept<select
							value={topic?.id}
							onchange={(e) => (selected = Number(e.currentTarget.value))}
						>
							{#each topics as n (n.id)}<option value={n.id}>{n.name}</option>{/each}
						</select>
					</label>
					{#key selected}<Author
							{data}
							{topic}
							member={person?.id ?? 0}
							refresh={() => refresh()}
						/>{/key}
				{:else if view === 'Reviews'}
					<section class="card">
						<h2>Retention schedule</h2>
						<p>Independent checks passed toward delayed verification</p>
						{#each due as n (n.id)}
							<div class="entry">
								<strong>{n.name}</strong> · {progress[n.id].due * 1000 < Date.now()
									? 'Due now'
									: 'Next review'}
								{date(progress[n.id].due)}
								<div class="row">
									<progress value={progress[n.id].passes} max={person?.effective.passes}
									></progress>{progress[n.id].passes} / {person?.effective.passes}
									{#if !teacher}<button
											disabled={!n.available?.Check}
											onclick={() => start('Check', n)}
										>
											{n.available?.Check ? 'Fresh check' : 'No fresh checks'}
										</button>{/if}
								</div>
							</div>{:else}<p>No reviews scheduled.</p>{/each}
					</section>
				{:else if view.includes('istakes')}
					{#if teacher}<section class="card">
							<h2>Across the class</h2>
							{#each topics as n (n.id)}{#if affected(n.id)}<button
										class="entry"
										onclick={() => open('Class studio', n)}
									>
										{n.name} · {affected(n.id)} affected →
									</button>{/if}{/each}
						</section>{/if}
					<section class="card">
						<h2>
							{person?.display_name
								? person.display_name + ' (' + person.email + ')'
								: (person?.email ?? 'Individual')} · active mistakes
						</h2>
						{#each mistakes as n (n.id)}
							<div class="entry">
								<strong>{n.name} · {progress[n.id].errors} errors</strong>
								<p>{progress[n.id].problem?.result} · {progress[n.id].problem?.reason}</p>
								<p>{progress[n.id].passes} checks passed · {progress[n.id].status}</p>
								{#each prereqs(n.id) as pre (pre.id)}<button
										onclick={() => open(teacher ? 'Class studio' : 'Practice', pre)}
									>
										Review {pre.name}
									</button>{/each}
								<button onclick={() => open(teacher ? 'Class studio' : 'Practice', n)}>
									Practice {n.name}
								</button>
							</div>{:else}<p>No active mistakes.</p>{/each}
						{#each topics.filter((n) => progress[n.id]?.pace) as n (n.id)}<p>
								{n.name} · {progress[n.id].pace} timeouts, tracked separately
							</p>{/each}
					</section>
				{:else}
					<div class="columns">
						<section class="card map">
							<h2>Curriculum</h2>
							<input
								placeholder="Search concepts"
								aria-label="Search concepts"
								bind:value={filter}
							/>
							{#each data.courses as c (c.id)}<h3>{c.name}</h3>
								{#each topics.filter((n) => n.course === c.id && n.name
											.toLowerCase()
											.includes(filter.toLowerCase())) as n (n.id)}
									<button
										class={{ current: topic?.id === n.id }}
										style:padding-left={n.parent
											? get(n.parent)?.parent
												? '40px'
												: '24px'
											: '10px'}
										onclick={() => open(view, n)}
									>
										{n.parent ? '↳ ' : ''}{n.name}<span class={tone(n.id)}>
											{n.active ? status(n.id) : 'Paused'}
										</span>
									</button>{/each}{/each}
						</section>
						{#if topic}
							<section class="card stack">
								<small>Level {topic.difficulty} · {status(topic.id)}</small>
								<h2>{topic.name}</h2>
								{#if prereqs(topic.id).length}<p>Builds on</p>
									<div class="row">
										{#each prereqs(topic.id) as pre (pre.id)}<button
												onclick={() => open(view, pre)}
											>
												↖ {pre.name}
											</button>{/each}
									</div>{/if}
								<div class="row">
									{#each modes as m, i (i)}<button
											class={{ current: mode === i }}
											onclick={() => (mode = i)}
										>
											{m}
										</button>{/each}
								</div>
								<div class="lesson">
									{#if !mode && topic.name === 'Factorization' && data.rooms
											.find((r) => r.id === data?.room)
											?.name.startsWith('Algebra')}<div class="area">
											<span>x²</span><span>2x</span><span>3x</span><span>6</span>
										</div>{/if}
									{topic.lessons[mode]}
								</div>
								{#each data.assets.filter((a) => a.topic === topic?.id) as a (a)}<img
										src={a.url}
										alt={topic.name + ' teaching diagram'}
									/>{/each}
								{#if teacher}<button onclick={() => open('Class studio', topic)}>
										Manage concept
									</button>
								{:else if topic.active}
									{#if topic.available?.Evaluation}<button onclick={() => start('Evaluation')}>
											Start evaluation
										</button>{/if}
									<h3>Practice intensity</h3>
									<div class="row">
										{#each ['Explain to AI', 'Derivation', 'Unseen quiz'] as f, i (i)}<button
												class={{ current: friction === i }}
												style:border-bottom={'4px solid ' + ['#a5b4fc', '#818cf8', '#4f46e5'][i]}
												onclick={() => {
													friction = i;
													reply = '';
												}}
											>
												{f}
											</button>{/each}
									</div>
									{#if friction < 2}
										<label>
											{friction
												? 'Reconstruct each step and justify it.'
												: 'Explain the concept to a beginner.'}<textarea
												bind:value={text}
												maxlength="1600"></textarea>
										</label>
										<p>
											Feedback sends your text to an external AI provider. Omit personal details.
										</p>
										<button disabled={!text || busy} onclick={ask}>Ask for feedback</button>
										<p>{reply}</p>
										<button
											class="primary"
											disabled={!topic.available?.Practice}
											onclick={() => start('Practice')}
										>
											{topic.available?.Practice ? 'Guided practice →' : 'No fresh guided practice'}
										</button>
									{:else}<p>
											{person?.effective.passes ?? data.rules.passes} or more fresh passes and a
											delayed check are required. Only a small clue is available.
										</p>
										<button
											class="primary"
											disabled={!topic.available?.Check}
											onclick={() => start('Check')}
										>
											{topic.available?.Check ? 'Start unseen quiz →' : 'No fresh checks'}
										</button>{/if}
								{/if}
							</section>{/if}
					</div>
				{/if}
			{/if}
		</main>
	</div>
{/if}
