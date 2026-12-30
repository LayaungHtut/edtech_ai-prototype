export type Topic = {
	id: number;
	name: string;
	course: number;
	parent: number | null;
	lessons: string[];
	difficulty: number;
	active: number;
	available?: Record<string, number>;
};
export type Attempt = {
	id: number;
	topic: number;
	prompt: string;
	finished: number;
	result: string;
	level: number;
	mode: string;
	reason: string;
	confidence: string;
};
export type Progress = {
	status: string;
	pace: number;
	passes: number;
	due: number;
	errors: number;
	problem: Attempt | null;
};
export type Rules = { seconds: number; days: number; passes: number; max_hint: number };
export type Person = {
	display_name: string | null;
	id: number;
	email: string;
	rules: Partial<Rules>;
	effective: Rules;
	progress: Record<number, Progress>;
	history: Attempt[];
};
export type Named = { id: number; name: string };
export type Workspace = {
	display_name: string;
	avatar: string;
	pdf_limit: number;
	local?: boolean;
	next?: { topic: number; mode: string; message: string } | null;
	email: string;
	role: string;
	rooms: (Named & { code?: string })[];
	room: number;
	rules: Rules;
	people: Person[];
	topics: Topic[];
	courses: Named[];
	edges: { topic: number; requires: number }[];
	bank: { topic: number; prompt: string; mode: string }[];
	assets: { topic: number; url: string }[];
};
export type Quiz = {
	id: number;
	topic: number;
	prompt: string;
	mode: string;
	options: string[];
	deadline: number;
	now: number;
	max_hint: number;
};
export type Result = { result: string; answer: string; reason: string; solution: string };
export const modes = ['Visual', 'Real life', 'Step by step', 'Derivation', 'Examples'];
export async function api<T>(path: string, data?: unknown): Promise<T> {
	const res = await fetch(
		'/api/' + path,
		data === undefined
			? {}
			: {
					method: 'POST',
					headers: { 'Content-Type': 'application/json', 'X-Branch': '1' },
					body: JSON.stringify(data)
				}
	);
	const value = await res.json().catch(() => null);
	if (!res.ok)
		throw Error(
			typeof value?.detail === 'string'
				? value.detail
				: (value?.detail?.[0]?.msg ?? 'Cannot reach the learning service.')
		);
	return value;
}
