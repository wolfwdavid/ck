import adapter from '@sveltejs/adapter-static';

/** @type {import('@sveltejs/kit').Config} */
export default {
	kit: {
		adapter: adapter({ pages: 'build', assets: 'build', fallback: '404.html', strict: true }),
		paths: { base: process.env.BASE_PATH ?? '', relative: false },
		prerender: {
			handleHttpError: 'fail',
			handleMissingId: 'fail',
			// a project with no notes never links to /notes/[slug]
			handleUnseenRoutes: 'ignore'
		}
	}
};
