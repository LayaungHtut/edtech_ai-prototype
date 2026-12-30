<script lang="ts">
	import { untrack } from 'svelte';
	import Brand from './Brand.svelte';
	import { api } from './types';
	let {
		done,
		demoEnabled,
		inviteOnly,
		joinCode,
		initialError
	}: {
		done: () => Promise<void>;
		demoEnabled: boolean;
		inviteOnly: boolean;
		joinCode: string;
		initialError: string;
	} = $props();
	let invite = $state(untrack(() => joinCode));
	let register = $state(untrack(() => !!joinCode)),
		role = $state('student'),
		email = $state(''),
		password = $state(''),
		error = $state(''),
		busy = $state(false);
	async function submit(demo = '') {
		busy = true;
		error = '';
		try {
			await api(
				'login',
				demo
					? { email: demo + '@branch.test', password: 'branch-demo' }
					: { email, password, role: register ? role : null, invite: register ? invite.trim() : '' }
			);
			await done();
		} catch (e) {
			error = (e as Error).message;
		} finally {
			busy = false;
		}
	}
</script>

<main class="login">
	<section>
		<Brand />
		<form
			onsubmit={(e) => {
				e.preventDefault();
				submit();
			}}
		>
			<h1>{register ? 'Create your account' : 'Welcome back'}</h1>
			<p>
				{register
					? 'Choose your role to get started.'
					: 'First visit? Create an account below to get started.'}
			</p>
			{#if register}<label>
					Role<select bind:value={role}>
						<option value="student">Student</option><option value="teacher">Teacher</option>
					</select>
				</label>{/if}
			{#if register && (inviteOnly || (role === 'student' && joinCode))}
				<label>
					{role === 'teacher' ? 'Teacher registration code' : 'Class invite code'}<input
						required
						autocomplete="off"
						bind:value={invite}
					/>
				</label>
			{/if}
			{#if joinCode}<p>
					Your teacher will see your email, answers and hints. Use a test email and a unique
					password.
				</p>{/if}
			<label>
				Email address<input
					type="email"
					autocomplete="username"
					placeholder="you@school.edu"
					required
					bind:value={email}
				/>
			</label>
			<label>
				Password<input
					type="password"
					autocomplete={register ? 'new-password' : 'current-password'}
					minlength="8"
					placeholder="At least 8 characters"
					required
					bind:value={password}
				/>
			</label>
			{#if error || initialError}<p role="alert">{error || initialError}</p>{/if}
			<button class="primary" disabled={busy}>
				{register ? 'Create account' : 'Sign in'} <span>→</span>
			</button>
			<button
				class="link"
				type="button"
				onclick={() => {
					error = '';
					register = !register;
				}}
			>
				{register ? 'Already registered? Sign in' : 'New to Branch? Create an account'}
			</button>
			{#if demoEnabled && !register}
				<div class="divider">Explore sample class</div>
				<div class="row">
					{#each ['student', 'teacher'] as type (type)}<button
							type="button"
							disabled={busy}
							onclick={() => submit(type)}
						>
							{type === 'teacher' ? 'Teacher' : 'Student'} demo
						</button>{/each}
				</div>
			{/if}
		</form>
	</section>
	<article>
		<div class="poster">
			<small>MATHEMATICS &nbsp; / &nbsp; ALGEBRA</small>
			<h1>See how it all<br />connects.</h1>
			<svg viewBox="0 0 470 345" aria-label="Concepts leading to quadratic equations">
				<g stroke="#b2afff" stroke-width="2" fill="none">
					<path
						d="M100 60V95Q100 115 120 115H215Q235 115 235 135V265M370 60V95Q370 115 350 115H235"
					/>
				</g>
				{#each [[6, 16, 'Negative numbers', '−3 × −4'], [274, 16, 'Distribution', 'a(b + c)'], [140, 145, 'Factorization', '(x + 2)(x + 3)'], [140, 258, 'Quadratics', 'x² + 5x + 6 = 0']] as n, i (i)}
					<g transform={'translate(' + n[0] + ',' + n[1] + ')'}>
						<rect
							width="190"
							height="76"
							rx="14"
							fill={i === 2 ? 'white' : '#4540c9'}
							stroke="#a5b4fc"
						/><text
							x="95"
							y="29"
							text-anchor="middle"
							fill={i === 2 ? '#4f46e5' : 'white'}
							font-weight="600"
						>
							{n[2]}
						</text><text x="95" y="54" text-anchor="middle" fill={i === 2 ? '#545584' : '#dedfff'}>
							{n[3]}
						</text>
					</g>
				{/each}
			</svg>
		</div>
	</article>
</main>
