import { browser } from '$app/environment';
import { fetchGithub, type GithubStatus } from './github';
import { fetchFlipbook, type FlipbookSummary } from './live/flipbook';
import { fetchBoard, type BoardSummary } from './live/sheet';
import { parseManifest, type Manifest } from './manifest';
import { fetchNotes, workingOn, type Note } from './notes';
import { liveUrl, projects, type Project } from './projects';

export type LivePanel =
	| { kind: 'flipbook'; summary: FlipbookSummary }
	| { kind: 'capture' }
	| { kind: 'collection' }
	| { kind: 'site' }
	| { kind: 'sheet-csv'; board: BoardSummary };

export type ProjectState = {
	project: Project;
	url: string;
	status: 'checking' | 'live' | 'down' | 'draft';
	error: string;
	manifest: Manifest | null;
	live: LivePanel | null;
	liveError: string;
	github: GithubStatus | null;
};

export const REFRESH_MS = 5 * 60_000;

function initial(project: Project): ProjectState {
	return {
		project,
		url: liveUrl(project),
		status: 'checking',
		error: '',
		manifest: null,
		live: null,
		liveError: '',
		github: null
	};
}

async function loadManifest(url: string): Promise<Manifest> {
	const res = await fetch(new URL('ck.json', url).href, { cache: 'no-store' });
	if (!res.ok) throw new Error(`ck.json ${res.status}`);
	const manifest = parseManifest(await res.json());
	if (!manifest) throw new Error('ck.json is not a valid manifest');
	return manifest;
}

async function loadLive(manifest: Manifest, url: string): Promise<LivePanel> {
	const d = manifest.data;
	if (d.kind === 'flipbook') return { kind: 'flipbook', summary: await fetchFlipbook(url, d.content) };
	if (d.kind === 'sheet-csv') return { kind: 'sheet-csv', board: await fetchBoard(d, url) };
	return { kind: d.kind };
}

const message = (e: unknown) => (e instanceof Error ? e.message : String(e));

class Dashboard {
	items = $state<ProjectState[]>(projects.map(initial));
	refreshedAt = $state<Date | null>(null);
	loading = $state(false);
	notes = $state<Note[]>([]);
	notesError = $state('');
	working = $derived(workingOn(this.notes));

	async refresh() {
		if (!browser || this.loading) return;
		this.loading = true;
		await Promise.all([...this.items.map((item) => this.loadOne(item)), this.loadNotes()]);
		this.refreshedAt = new Date();
		this.loading = false;
	}

	private async loadNotes() {
		try {
			this.notes = await fetchNotes();
			this.notesError = '';
		} catch (e) {
			this.notesError = message(e);
		}
	}

	private async loadOne(item: ProjectState) {
		const { external } = item.project;
		if (external?.draft) {
			item.status = 'draft';
			return;
		}
		item.status = 'checking';
		item.error = '';
		if (external) {
			// shortcut: an opaque request only proves the host answers, so a 5xx still reads as live. Give the site a ck.json to upgrade.
			try {
				await fetch(item.url, { mode: 'no-cors', cache: 'no-store' });
				item.status = 'live';
			} catch (e) {
				item.status = 'down';
				item.error = message(e);
			}
			return;
		}
		const site = (async () => {
			try {
				item.manifest = await loadManifest(item.url);
				item.status = 'live';
				try {
					item.live = await loadLive(item.manifest, item.url);
					item.liveError = '';
				} catch (e) {
					item.live = null;
					item.liveError = message(e);
				}
			} catch (e) {
				item.status = 'down';
				item.error = message(e);
				item.live = null;
			}
		})();
		// Three GitHub calls per card would pass the 60-an-hour anonymous limit with 40 collection sites.
		const { repo, collection } = item.project;
		const gh = collection || !repo ? null : fetchGithub(repo).then((g) => (item.github = g));
		await Promise.all([site, gh]);
	}

	start(): () => void {
		if (!browser) return () => {};
		void this.refresh();
		const tick = () => {
			if (document.hidden) return;
			const age = this.refreshedAt ? Date.now() - this.refreshedAt.getTime() : Infinity;
			if (age >= REFRESH_MS) void this.refresh();
		};
		const timer = setInterval(tick, 30_000);
		document.addEventListener('visibilitychange', tick);
		return () => {
			clearInterval(timer);
			document.removeEventListener('visibilitychange', tick);
		};
	}
}

export const dashboard = new Dashboard();
