<script>
	import { base } from '$app/paths';
	import content from '$lib/content.json';
	import '../app.css';

	let { children } = $props();
</script>

<svelte:head>
	<link rel="icon" href="{base}/favicon.svg" type="image/svg+xml" />
	<meta name="description" content={content.blurb} />
</svelte:head>

<div class="app" style="--accent: {content.accent}">
	<div class="band" aria-hidden="true"></div>
	<nav class="top" aria-label="Site">
		<a class="mark" href="https://wolfwdavid.github.io/ck/" aria-label="CK dashboard, all projects">CK</a>
		<a class="home" href="{base}/">{content.name}</a>
	</nav>

	{@render children()}

	<footer class="foot">
		<span>Part of the Cosmic Kitty universe.</span>
		<a href="https://wolfwdavid.github.io/ck/">All projects</a>
		<a href="https://github.com/{content.repo}">Source</a>
	</footer>
</div>
