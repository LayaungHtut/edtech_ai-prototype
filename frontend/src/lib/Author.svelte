<script lang="ts">
	import PdfImport from './PdfImport.svelte';
	import { api, modes, type Workspace, type Topic, type Rules } from './types';
	let {
		data,
		topic,
		refresh,
		member
	}: { data: Workspace; topic?: Topic; refresh: () => Promise<void>; member: number } = $props();
	function reveal(id: string) {
		const el = document.getElementById(id);
		if (el instanceof HTMLDetailsElement) {
			el.open = true;
			el.scrollIntoView({ block: 'start' });
		}
	}
	let curriculumName = $state('');
	let name = $state(''),
		course = $state(0),
		parent = $state<number | null>(null),
		requires = $state(0),
		lessons = $state(['', '', '', '', '']),
		active = $state(true),
		editing = $state(0);
	let prompt = $state(''),
		options = $state(['', '', '', '']),
		answer = $state(0),
		reasons = $state(['', '', '', '']),
		hints = $state(['', '', '']),
		mode = $state('Evaluation'),
		family = $state(''),
		target = $state<number | null>(null);
	let message = $state(''),
		text = $state(''),
		rules = $state<Partial<Rules>>({});
	const keys = ['seconds', 'days', 'passes', 'max_hint'] as const;
	async function save(path: string, body: unknown) {
		try {
			await api(data.room + '/' + path, body);
			await refresh();
			message = 'Saved.';
			return true;
		} catch (e) {
			message = (e as Error).message;
			return false;
		}
	}
	async function draft() {
		try {
			const result = await api<{
				value: {
					prompt: string;
					options: string[];
					reasons: string[];
					answer: number;
					hints: string[];
				};
			}>(data.room + '/generate', { text });
			({ prompt, options, reasons, answer, hints } = result.value);
			message = 'Review every option before publishing.';
		} catch (e) {
			message = (e as Error).message;
		}
	}
	function edit(n: Topic) {
		editing = n.id;
		name = n.name;
		course = n.course;
		parent = n.parent;
		lessons = [...n.lessons];
		active = !!n.active;
	}
</script>

<div class="card stack">
	<h2>Class studio</h2>
	<PdfImport
		room={data.room}
		limit={data.pdf_limit}
		{topic}
		onconcept={(c) => {
			name = c.name;
			editing = 0;
			active = true;
			parent = null;
			lessons = [...c.lessons];
			course = topic?.course ?? data.courses[0]?.id ?? 0;
			reveal('conceptEditor');
		}}
		onquestion={(q) => {
			({ prompt, options, reasons, answer, hints } = q);
			family = '';
			target = null;
			message = 'Review the draft before publishing.';
			reveal('questionEditor');
		}}
	/>
	<details>
		<summary>New curriculum</summary>
		<form
			onsubmit={(e) => {
				e.preventDefault();
				save('course', { name: curriculumName });
			}}
		>
			<label>Subject and chapter<input required bind:value={curriculumName} /></label><button>
				Create curriculum
			</button>
		</form>
	</details>
	<details id="conceptEditor">
		<summary>Concepts and prerequisites</summary>
		{#if topic}<button onclick={() => edit(topic)}>Edit {topic.name}</button>{/if}
		<form
			onsubmit={async (e) => {
				e.preventDefault();
				const ok = await save('concept?key=' + editing, {
					name,
					course,
					parent,
					lessons,
					active,
					difficulty: editing ? topic?.difficulty : 2
				});
				if (ok) editing = 0;
			}}
		>
			<label>
				Curriculum<select bind:value={course}>
					<option value={0}>Choose curriculum</option>{#each data.courses as c (c.id)}<option
							value={c.id}
						>
							{c.name}
						</option>{/each}
				</select>
			</label>
			<label>Concept name<input required bind:value={name} /></label>
			<label>
				Parent<select bind:value={parent}>
					<option value={null}>
						Root
					</option>{#each data.topics.filter((n) => n.course === course && n.id !== editing) as n (n.id)}<option
							value={n.id}
						>
							{n.name}
						</option>{/each}
				</select>
			</label>
			{#each modes as m, i (i)}<label>{m}<input required bind:value={lessons[i]} /></label>{/each}
			<label><input type="checkbox" bind:checked={active} /> Active</label>
			<button>{editing ? 'Save changes' : 'Add concept'}</button>
		</form>
		{#if topic}
			<label>
				{topic.name} requires<select bind:value={requires}>
					<option value={0}>
						Choose prerequisite
					</option>{#each data.topics.filter((n) => n.id !== topic?.id) as n (n.id)}<option
							value={n.id}
						>
							{n.name}
						</option>{/each}
				</select>
			</label>
			<button onclick={() => save('link', { topic: topic?.id, requires })}>
				Link prerequisite
			</button>
			<label>
				Public teaching diagram<input
					type="file"
					accept="image/jpeg,image/png"
					onchange={(e) => {
						const f = e.currentTarget.files?.[0];
						if (f && f.size <= 2000000) {
							const reader = new FileReader();
							reader.onload = () => save('image/' + topic?.id, { image: reader.result });
							reader.readAsDataURL(f);
						} else message = 'Choose a PNG or JPEG under 2 MB.';
					}}
				/>
			</label>
		{/if}
	</details>
	{#if topic}
		<details id="questionEditor">
			<summary>Publish question · {topic.name}</summary>
			<label>Optional AI brief or pasted notes<textarea bind:value={text}></textarea></label>
			<button onclick={draft}>Generate draft</button>
			<form
				onsubmit={(e) => {
					e.preventDefault();
					save('question', {
						topic: topic?.id,
						mode,
						prompt,
						family,
						options,
						reasons,
						answer,
						hints,
						target
					});
				}}
			>
				<label>
					Activity<select bind:value={mode}>
						{#each ['Evaluation', 'Practice', 'Check'] as m (m)}<option>{m}</option>{/each}
					</select>
				</label>
				<label>
					Audience<select bind:value={target}>
						<option value={null}>Whole class</option>{#each data.people as p (p.id)}<option
								value={p.id}
							>
								{p.display_name ? p.display_name + ' (' + p.email + ')' : p.email}
							</option>{/each}
					</select>
				</label>
				<label>
					Question family<input
						required
						placeholder="Shared identifier for similar problems"
						bind:value={family}
					/>
				</label>
				<label>Question<textarea required bind:value={prompt}></textarea></label>
				{#each options as _, i (i)}<label>
						Option {i + 1}<input required bind:value={options[i]} />
					</label>
					<label><input type="radio" bind:group={answer} value={i} /> Correct answer</label>
					{#if answer !== i}<input
							required
							aria-label="Distractor reason"
							placeholder="Reason, e.g. Minor mistake · sign"
							bind:value={reasons[i]}
						/>{/if}{/each}
				{#each ['Clue', 'Partial solution', 'Full solution'] as h, i (i)}<label>
						{h}<input required bind:value={hints[i]} />
					</label>{/each}
				<p>
					Review the key and distractor reasons above. Publishing makes this available immediately.
				</p>
				<button class="primary">Approve and publish</button>
			</form>
			{#each data.bank.filter((x) => x.topic === topic?.id) as q (q.prompt)}<p>
					{q.mode} · {q.prompt}
				</p>{/each}
		</details>{/if}
	<details>
		<summary>Class rules and overrides</summary>
		<p>Leave values blank to inherit defaults. Saving replaces the selected rule set.</p>
		{#each keys as key, i (i)}<label>
				{['Time limit in seconds', 'Review after days', 'Required passes', 'Highest practice hint'][
					i
				]} · class {data.rules[key]}<input type="number" bind:value={rules[key]} />
			</label>{/each}
		<button onclick={() => save('rules', rules)}>Save class rules</button>
		{#if member}<button onclick={() => save('rules?member=' + member, rules)}>
				Override selected student
			</button>{/if}
	</details>
	<p aria-live="polite">{message}</p>
</div>
