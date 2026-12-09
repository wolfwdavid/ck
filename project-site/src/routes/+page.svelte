<script>
	import { base } from '$app/paths';
	import content from '$lib/content.json';

	const { notes, images, documents, media, other, driveFolders, privateCount } = content;
	const sections = [
		{ id: 'writing', label: 'Writing', n: notes.length },
		{ id: 'gallery', label: 'Images', n: images.length },
		{ id: 'documents', label: 'Documents', n: documents.length },
		{ id: 'media', label: 'Audio and video', n: media.length }
	].filter((s) => s.n);
	const empty = !sections.length;
</script>

<svelte:head>
	<title>{content.name} · Cosmic Kitty</title>
</svelte:head>

<header class="hero">
	<h1>{content.name}</h1>
	<p class="blurb">{content.blurb}</p>
	{#if sections.length}
		<ul class="chips" aria-label="On this page">
			{#each sections as s (s.id)}
				<li><a class="chip" href="#{s.id}"><b>{s.n}</b> {s.label}</a></li>
			{/each}
		</ul>
	{/if}
</header>

<main>
	{#if notes.length}
		<section id="writing" aria-labelledby="h-writing">
			<h2 id="h-writing">Writing</h2>
			<ul class="notes">
				{#each notes as n (n.slug)}
					<li>
						<a href="{base}/notes/{n.slug}/">{n.title}</a>
						{#if n.date}<time datetime={n.date}>{n.date}</time>{/if}
					</li>
				{/each}
			</ul>
		</section>
	{/if}

	{#if images.length}
		<section id="gallery" aria-labelledby="h-gallery">
			<h2 id="h-gallery">Images</h2>
			<ul class="grid">
				{#each images as im (im.src)}
					<li>
						<a href="{base}/{im.src}" target="_blank" rel="noopener">
							<img src="{base}/{im.thumb}" alt={im.caption} width={im.w} height={im.h} loading="lazy" />
						</a>
					</li>
				{/each}
			</ul>
		</section>
	{/if}

	{#if documents.length}
		<section id="documents" aria-labelledby="h-documents">
			<h2 id="h-documents">Documents</h2>
			<ul class="files">
				{#each documents as d (d.href)}
					<li><a href="{base}/{d.href}">{d.name}</a> <span class="size">{d.size}</span></li>
				{/each}
			</ul>
		</section>
	{/if}

	{#if media.length}
		<section id="media" aria-labelledby="h-media">
			<h2 id="h-media">Audio and video</h2>
			<p class="hint">These files live in Google Drive. The links open there and need access to the shared folder.</p>
			<details open={media.length <= 30}>
				<summary>{media.length} files</summary>
				<ul class="files">
					{#each media as m, i (i)}
						<li>
							{#if m.link}<a href={m.link} target="_blank" rel="noopener">{m.name}</a>{:else}{m.name}{/if}
							<span class="size">{m.size}</span>
						</li>
					{/each}
				</ul>
			</details>
		</section>
	{/if}

	{#if other.length || privateCount || driveFolders.length || empty}
		<section aria-labelledby="h-more">
			<h2 id="h-more">More in this project</h2>
			{#if empty && !other.length}
				<p class="hint">Nothing from this project is published here yet.</p>
			{/if}
			{#if driveFolders.length}
				<p>
					Drive {driveFolders.length === 1 ? 'folder' : 'folders'}:
					{#each driveFolders as f, i (f.url)}{i ? ', ' : ''}<a href={f.url} target="_blank" rel="noopener">{f.name}</a>{/each}
				</p>
			{/if}
			{#if other.length}
				<details>
					<summary>{other.length} working {other.length === 1 ? 'file' : 'files'} listed but not published</summary>
					<ul class="files plain">
						{#each other as o, i (i)}<li>{o}</li>{/each}
					</ul>
				</details>
			{/if}
			{#if privateCount}
				<p class="hint">
					{privateCount}
					{privateCount === 1 ? 'file is' : 'files are'} kept private because {privateCount === 1 ? 'it holds' : 'they hold'} other people's
					personal details.
				</p>
			{/if}
		</section>
	{/if}
</main>
