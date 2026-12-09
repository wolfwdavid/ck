<script>
	import { base } from '$app/paths';
	import content from '$lib/content.json';

	let { data } = $props();
</script>

<svelte:head>
	<title>{data.note.title} · {content.name}</title>
</svelte:head>

<main class="note">
	<p class="crumb"><a href="{base}/#writing">← {content.name}</a></p>
	<h1>{data.note.title}</h1>
	{#if data.note.date}<time datetime={data.note.date}>{data.note.date}</time>{/if}
	<div class="body">{data.note.body}</div>

	<nav class="pager" aria-label="More writing">
		{#if data.prev}<a href="{base}/notes/{data.prev.slug}/">← {data.prev.title}</a>{:else}<span></span>{/if}
		{#if data.next}<a href="{base}/notes/{data.next.slug}/">{data.next.title} →</a>{/if}
	</nav>
</main>
