<script lang="ts">
	import { api, type Topic } from './types';
	type Concept = {
		name: string;
		objective: string;
		prerequisites: string[];
		misconceptions: string[];
		evidence: string;
		lessons: string[];
	};
	type Draft = {
		prompt: string;
		options: string[];
		answer: number;
		reasons: string[];
		hints: string[];
	};
	type Output<T> = { provider: string; model: string; value: T };
	type Scan = {
		pages: { number: number; text: string }[];
		total: number;
		warning: string;
		model: string;
	};
	let {
		room,
		limit,
		topic,
		onconcept,
		onquestion
	}: {
		room: number;
		limit: number;
		topic?: Topic;
		onconcept: (c: Concept) => void;
		onquestion: (q: Draft) => void;
	} = $props();
	let file = $state<File>(),
		first = $state(1),
		count = $state(1),
		text = $state(''),
		busy = $state(''),
		error = $state(''),
		scanInfo = $state(''),
		warning = $state('');
	let analysis = $state<Output<{ summary: string; concepts: Concept[] }>>(),
		index = $state(0),
		focus = $state(''),
		writer = $state('');
	let concept = $derived(analysis?.value.concepts[index]);
	async function perform(label: string, fn: () => Promise<void>) {
		if (busy) return;
		busy = label;
		error = '';
		try {
			await fn();
		} catch (e) {
			error = (e as Error).message;
		} finally {
			busy = '';
		}
	}
	async function scan() {
		if (!file) return;
		if (file.size > limit * 1024 * 1024) throw Error('Choose a PDF up to ' + limit + ' MiB.');
		const res = await fetch('/api/' + room + '/imports/ocr?first=' + first + '&count=' + count, {
			method: 'POST',
			headers: { 'Content-Type': 'application/pdf', 'X-Branch': '1' },
			body: file
		});
		const body = await res.json().catch(() => null);
		if (!res.ok || !body)
			throw Error(
				typeof body?.detail === 'string'
					? body.detail
					: 'Cannot read the PDF. Check your page range and connection.'
			);
		const result: Scan = body;
		text = result.pages.map((p) => '[Page ' + p.number + ']\n' + p.text).join('\n\n');
		warning = result.warning;
		scanInfo =
			'UnoRouter · ' +
			result.model +
			' · ' +
			result.pages.length +
			' of ' +
			result.total +
			' pages transcribed';
		analysis = undefined;
		writer = '';
	}
	async function analyze() {
		analysis = await api(room + '/imports/analyze', { text });
		index = 0;
		focus = '';
		writer = '';
	}
	async function generate() {
		if (!concept || !topic) return;
		const output = await api<Output<Draft>>(room + '/imports/question', {
			text,
			concept: topic.name,
			objective: concept.objective,
			focus
		});
		writer = 'Draft from ' + output.provider + ' · ' + output.model;
		onquestion(output.value);
	}
</script>

<details class="import">
	<summary>Import from PDF</summary>
	<p>
		Draft a lesson or question from a textbook. Review each step before publishing. Unsaved drafts
		disappear when you leave this view.
	</p>
	<fieldset disabled={!!busy}>
		<h3>1. Read selected pages</h3>
		<label>
			PDF · up to {limit} MiB<input
				type="file"
				accept="application/pdf,.pdf"
				onchange={(e) => {
					file = e.currentTarget.files?.[0];
					error = '';
				}}
			/>
		</label>
		<div class="row">
			<label>First page<input type="number" min="1" bind:value={first} /></label>
			<label>
				Pages to read<select bind:value={count}>
					{#each [1, 2, 3, 4, 5] as n (n)}<option value={n}>{n}</option>{/each}
				</select>
			</label>
		</div>
		<p>
			Selected page images go to UnoRouter. Analysis and drafting send the transcript to configured
			AI providers. Use authorized materials without student data. Provider fees may apply.
		</p>
		<button
			class="primary"
			disabled={!file || !Number.isInteger(first) || first < 1}
			onclick={() => perform('Reading pages…', scan)}
		>
			{text ? 'Replace transcript with OCR' : 'Read with UnoRouter'}
		</button>
		{#if scanInfo}<p>{scanInfo}</p>{/if}
		{#if warning}<p role="alert">{warning}</p>{/if}
		<h3>2. Verify the transcript</h3>
		<label>
			Check equations, symbols and page references
			<textarea
				rows="7"
				placeholder="Read pages above or paste text here"
				bind:value={text}
				oninput={() => {
					analysis = undefined;
					writer = '';
				}}></textarea>
		</label>
		<p>{text.length.toLocaleString()} / 50,000 characters</p>
		<button
			disabled={!text.trim() || text.length > 50000}
			onclick={() => perform('Finding concepts…', analyze)}
		>
			Analyze material
		</button>
		{#if analysis && concept}
			<h3>3. Review suggested concepts</h3>
			<small>{analysis.provider} · {analysis.model}</small>
			<p>{analysis.value.summary}</p>
			<label>
				Concept<select
					bind:value={index}
					onchange={() => {
						focus = '';
						writer = '';
					}}
				>
					{#each analysis.value.concepts as c, i (i)}<option value={i}>{c.name}</option>{/each}
				</select>
			</label>
			<div class="lesson">
				<strong>{concept.objective}</strong>
				<p>{concept.evidence}</p>
				<p>Suggested prerequisites · {concept.prerequisites.join(', ') || 'None'}</p>
				<p>Possible mistakes · {concept.misconceptions.join(', ') || 'None'}</p>
			</div>
			<button onclick={() => onconcept(concept)}>
				Review five teaching modes in concept editor
			</button>
			{#if topic}
				<h3>4. Draft a question for {topic.name}</h3>
				<p>
					Check that the selected class topic matches the source. Generating replaces the question
					editor contents.
				</p>
				<label>
					Optional focus<textarea
						maxlength="2000"
						placeholder="Which misconception should this test?"
						bind:value={focus}></textarea>
				</label>
				<button class="primary" onclick={() => perform('Writing a question…', generate)}>
					Generate question for review
				</button>
				<p>{writer}</p>
			{:else}<p>Save a concept first to draft a question.</p>{/if}
		{/if}
	</fieldset>
	<p aria-live="polite">{busy}</p>
	{#if error}<p role="alert">{error}</p>{/if}
</details>

<style>
	fieldset {
		min-width: 0;
	}
	fieldset:disabled {
		opacity: 0.65;
	}
	input[type='file'] {
		padding: 10px;
	}
	input::file-selector-button {
		color: #4338ca;
		cursor: pointer;
		margin-right: 10px;
	}
	textarea {
		resize: vertical;
	}
</style>
