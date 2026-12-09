import { error } from '@sveltejs/kit';
import content from '$lib/content.json';

export const entries = () => content.notes.map((n) => ({ slug: n.slug }));

export function load({ params }) {
	const i = content.notes.findIndex((n) => n.slug === params.slug);
	if (i < 0) error(404, 'Note not found');
	return { note: content.notes[i], prev: content.notes[i - 1] ?? null, next: content.notes[i + 1] ?? null };
}
