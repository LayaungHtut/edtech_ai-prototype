<script lang="ts">
	import { api, type Workspace } from './types';
	let {
		data,
		disabled,
		sample,
		onSaved
	}: {
		data: Workspace;
		disabled: boolean;
		sample: boolean;
		onSaved: (name: string, avatar: string) => void;
	} = $props();
	const palette: Record<string, string> = {
		indigo: '#4f46e5',
		teal: '#0f766e',
		violet: '#7c3aed',
		rose: '#be185d',
		slate: '#475569'
	};
	let name = $state(''),
		color = $state('indigo'),
		current = $state(''),
		next = $state(''),
		confirm = $state('');
	let error = $state(''),
		notice = $state(''),
		busy = $state(false),
		security = $state(false);
	const initials = (value: string) =>
		(value.trim() || data.email.split('@')[0])
			.split(/\s+/)
			.slice(0, 2)
			.map((part) => Array.from(part)[0])
			.join('')
			.toUpperCase();
	function clear() {
		current = '';
		next = '';
		confirm = '';
		error = '';
		notice = '';
	}
	function show() {
		clear();
		security = false;
		name = data.display_name;
		color = data.avatar;
		const dialog = document.getElementById('profile-dialog');
		if (dialog instanceof HTMLDialogElement) dialog.showModal();
	}
	async function save() {
		if (busy) return;
		busy = true;
		error = '';
		notice = '';
		try {
			if (security) {
				if (next !== confirm) throw Error('New passwords do not match.');
				await api('profile/password', { current_password: current, new_password: next });
				clear();
				notice = 'Password updated. Other sessions have been signed out.';
			} else {
				const result = await api<{ display_name: string; avatar: string }>('profile', {
					display_name: name,
					avatar: color
				});
				name = result.display_name;
				onSaved(name, result.avatar);
				notice = 'Profile saved.';
			}
		} catch (e) {
			error = (e as Error).message;
		} finally {
			busy = false;
		}
	}
</script>

<button
	class="account"
	aria-label="Profile settings"
	aria-haspopup="dialog"
	{disabled}
	onclick={show}
>
	<span class="avatar" style:background={palette[data.avatar]}>{initials(data.display_name)}</span>
	<span class="identity">
		<strong>{data.display_name || 'Profile'}</strong><span>{data.email}</span>
	</span>
	<span class="short">Profile</span>
</button>
<dialog
	id="profile-dialog"
	aria-labelledby="profile-title"
	onclose={clear}
	oncancel={(e) => {
		if (busy) e.preventDefault();
	}}
>
	<div class="heading">
		<h2 id="profile-title">Profile settings</h2>
		<form method="dialog">
			<button aria-label="Close profile" class="close" disabled={busy}>&times;</button>
		</form>
	</div>
	<div class="summary">
		<span class="avatar large" style:background={palette[color]}>{initials(name)}</span>
		<div>
			<strong>{data.role === 'teacher' ? 'Teacher' : 'Student'}</strong>
			<p>{data.email}</p>
		</div>
	</div>
	<div class="switch">
		<button
			class={{ current: !security }}
			aria-pressed={!security}
			disabled={busy}
			onclick={() => {
				clear();
				security = false;
			}}
		>
			Profile
		</button>
		<button
			class={{ current: security }}
			aria-pressed={security}
			disabled={busy}
			onclick={() => {
				clear();
				security = true;
			}}
		>
			Password
		</button>
	</div>
	<form
		onsubmit={(e) => {
			e.preventDefault();
			save();
		}}
	>
		{#if security}
			{#if sample}<p>Shared demo accounts use a fixed password.</p>
			{:else}
				<label>
					Current password<input
						type="password"
						required
						maxlength="128"
						autocomplete="current-password"
						bind:value={current}
					/>
				</label>
				<label>
					New password<input
						type="password"
						required
						minlength="8"
						maxlength="128"
						autocomplete="new-password"
						placeholder="At least 8 characters"
						bind:value={next}
					/>
				</label>
				<label>
					Confirm new password<input
						type="password"
						required
						minlength="8"
						maxlength="128"
						autocomplete="new-password"
						bind:value={confirm}
					/>
				</label>
				<p>Changing your password signs you out on other devices.</p>
			{/if}
		{:else}
			<label>
				Display name<input
					placeholder="Your name"
					autocomplete="nickname"
					maxlength="60"
					bind:value={name}
				/>
			</label>
			<p>
				{data.role === 'student'
					? 'Your teachers can see this name and your email.'
					: 'This name appears in your workspace.'}
			</p>
			<fieldset>
				<legend>Avatar color</legend>
				{#each Object.entries(palette) as [key, hex] (key)}
					<button
						type="button"
						class="swatch"
						aria-label={key}
						aria-pressed={color === key}
						style:background={hex}
						onclick={() => {
							color = key;
							notice = '';
						}}
					>
						{color === key ? '✓' : ''}
					</button>
				{/each}
			</fieldset>
		{/if}
		{#if error}<p role="alert">{error}</p>{/if}
		{#if notice}<p class="success" role="status">{notice}</p>{/if}
		{#if !security || !sample}<button class="primary save" disabled={busy}>
				{busy ? 'Saving…' : security ? 'Change password' : 'Save profile'}
			</button>{/if}
	</form>
</dialog>

<style>
	.account,
	.summary,
	.heading,
	.switch {
		display: flex;
		align-items: center;
		gap: 10px;
	}
	.account {
		width: 100%;
		padding: 6px 0;
		text-align: left;
		border: 0;
		min-height: 44px;
	}
	.identity {
		display: grid;
		min-width: 0;
	}
	.identity span,
	.identity strong {
		overflow: hidden;
		white-space: nowrap;
		text-overflow: ellipsis;
	}
	.identity span {
		font-weight: 400;
		color: #596275;
		font-size: 12px;
	}
	.short {
		display: none;
	}
	.avatar {
		flex: none;
		width: 34px;
		height: 34px;
		border-radius: 50%;
		display: grid;
		place-items: center;
		color: white;
		font-size: 13px;
		font-weight: 700;
	}
	dialog {
		margin: auto;
		padding: 24px;
		width: min(440px, 94vw);
		max-height: 90dvh;
		overflow: auto;
		background: white;
		color: #1f2937;
		border: 1px solid var(--line);
		border-radius: 20px;
		box-shadow: 0 20px 60px #11182730;
		font-size: 15px;
		overflow-wrap: anywhere;
	}
	dialog::backdrop {
		background: #11182766;
	}
	.heading {
		justify-content: space-between;
	}
	.close {
		font-size: 24px;
		line-height: 1;
		padding: 8px 12px;
		border: 0;
	}
	.large {
		width: 56px;
		height: 56px;
		font-size: 20px;
	}
	.summary {
		margin: 22px 0;
		gap: 14px;
	}
	.summary p {
		margin: 0;
	}
	.switch {
		background: #f8f9fb;
		padding: 4px;
		border-radius: 12px;
	}
	.switch button {
		flex: 1;
		border: 0;
		background: transparent;
	}
	.switch button.current {
		background: white;
		color: var(--ink);
		box-shadow: 0 1px 4px #0001;
	}
	fieldset {
		margin: 18px 0 0;
		min-width: 0;
		display: flex;
		gap: 8px;
		flex-wrap: wrap;
	}
	legend {
		font-weight: 600;
		font-size: 14px;
		margin-bottom: 8px;
	}
	.swatch {
		width: 36px;
		height: 36px;
		border: 0;
		border-radius: 50%;
		padding: 0;
		color: white !important;
		font-size: 18px;
	}
	.swatch[aria-pressed='true'] {
		box-shadow:
			0 0 0 2px white,
			0 0 0 4px #c7d2fe;
	}
	.save {
		width: 100%;
		margin-top: 16px;
	}
	.success {
		color: #166534;
		margin-top: 16px;
	}
	@media (max-width: 900px) {
		.identity {
			display: none;
		}
		.short {
			display: block;
		}
		.account {
			width: auto;
			gap: 5px;
			padding: 0 4px;
			font-size: 13px;
		}
		.avatar:not(.large) {
			height: 28px;
			width: 28px;
			font-size: 11px;
		}
		dialog {
			padding: 18px;
		}
	}
</style>
