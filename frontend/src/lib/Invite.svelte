<script lang="ts">
	let { code, count, refresh }: { code: string; count: number; refresh: () => void } = $props();
	let feedback = $state('');
	let link = $derived(location.origin + '/#join=' + encodeURIComponent(code));
	async function copy() {
		try {
			await navigator.clipboard.writeText(link);
			feedback = 'Invite link copied.';
		} catch {
			feedback = 'Select and copy the link below.';
		}
	}
</script>

<section class="card invite">
	<div class="row">
		<h2>Invite a learner</h2>
		<button class="link" onclick={refresh}>Refresh progress</button>
	</div>
	<p>
		Share this link privately. Anyone with it can join this class and see its lessons. You can see
		each learner’s email, answers and hints.
	</p>
	<div class="row">
		<input
			readonly
			aria-label="Student invitation link"
			value={link}
			onclick={(e) => e.currentTarget.select()}
		/><button class="primary" onclick={copy}>Copy invite link</button>
	</div>
	<p aria-live="polite">{feedback || count + ' enrolled'} · Class code <b>{code}</b></p>
</section>

<style>
	.invite {
		border-top: 3px solid var(--ink);
	}
	.row {
		justify-content: space-between;
	}
	.row input {
		flex: 1 1 200px;
		margin: 0;
		min-width: 0;
		background: #f8f9fb;
	}
	p {
		overflow-wrap: anywhere;
	}
</style>
