"""Copy the published Ana Not Ana site into sites/ananotana/ so GitHub Pages can serve it under BASE.

The site is server-rendered (TanStack Start) and its source is not available, so this mirrors the
published output: every page as <route>/index.html, plus the scripts, styles, images and downloads
they reference, with root-absolute addresses moved under BASE.

    uv run python tools/mirror-site.py

Safe to re-run: pages, scripts and styles are fetched again; images and downloads already on disk
are kept (their addresses carry a content id); files the site no longer references are removed.
Nothing here posts to the site.
"""
import json
import pathlib
import re
import urllib.error
import urllib.request

ORIGIN = 'https://ananotana.com'
BASE = '/ck-ananotana'
OUT = pathlib.Path(__file__).resolve().parent.parent / 'sites' / 'ananotana'
MANIFEST = {
    'slug': 'ananotana',
    'name': 'Ana Not Ana',
    'version': '1.0.0',
    'blurb': 'Artist website: songs and albums, music and social links, the press kit, and the email list signup.',
    'repo': 'wolfwdavid/ck-ananotana',
    'live': 'https://wolfwdavid.github.io/ck-ananotana/',
    'data': {'kind': 'site'},
}

# Root-absolute prefixes that are files, not pages.
FILES = r'assets/|__l5e/assets-v1/|downloads/|favicon'
FILE_REF = re.compile(r'''(["'`(=])/(?=%s)''' % FILES)
TEXT = ('.js', '.css')

# Runs before the app's own scripts on every page of the copy.
MIRROR_JS = r"""// Added by tools/mirror-site.py. This copy is static: there is no server behind it.
(() => {
	const LIVE = %(origin)s, BASE = %(base)s;
	// The welcome pop-up is an email signup, which cannot work here; the app skips it once this is set.
	try { sessionStorage.setItem('ana-welcome-session-seen', '1'); } catch {}
	// Server functions do not exist here. A request that never settles keeps the server-rendered data on screen.
	const realFetch = window.fetch;
	window.fetch = (input, init) =>
		String(input && input.url ? input.url : input).includes('/_serverFn/') ? new Promise(() => {}) : realFetch(input, init);
	// Move between pages with full page loads, so each page arrives with its own data.
	addEventListener('click', (e) => {
		const a = e.target.closest && e.target.closest('a[href]');
		if (a && a.origin === location.origin && a.pathname !== location.pathname) e.stopPropagation();
	}, true);
	// Forms that post to the server are replaced by a link to the same place on the live site.
	const swap = () => {
		for (const form of document.querySelectorAll('form:not([data-mirror])')) {
			if (!form.querySelector('input[type=email]')) continue;
			form.dataset.mirror = '1';
			form.style.display = 'none';
			const section = form.closest('[id]');
			const link = document.createElement('a');
			link.href = LIVE + (location.pathname.slice(BASE.length).replace(/\/$/, '') || '/') + (section && section.id !== 'main' ? '#' + section.id : '');
			link.textContent = 'Use this form on ananotana.com';
			link.style.cssText = 'display:inline-block;font-weight:700;text-decoration:underline';
			const note = document.createElement('p');
			note.append('This copy of the site cannot send forms. ', link, '.');
			form.before(note);
		}
	};
	// Wait until the app has taken over the page, so it does not find markup it did not render.
	const ready = () => {
		if (window.$_TSR) return setTimeout(ready, 150);
		swap();
		new MutationObserver(swap).observe(document.body, { childList: true, subtree: true });
	};
	addEventListener('DOMContentLoaded', ready);
})();
"""


def fetch(path: str) -> tuple[int, bytes]:
    req = urllib.request.Request(ORIGIN + path, headers={'User-Agent': 'Mozilla/5.0 site-mirror'})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def rewrite_html(html: str, static: bool = False) -> str:
    # Lovable's badge, its styles and script, and Lovable's analytics.
    html = re.sub(r'<style>\s*#lovable-badge.*?</style>', '', html, flags=re.S)
    html = re.sub(r'<aside\s+id="lovable-badge".*?</aside>', '', html, flags=re.S)
    html = re.sub(r"<script>\s*\(\(\) => \{\s*if \(window\.self !== window\.top.*?</script>", '', html, flags=re.S)
    html = re.sub(r'<script[^>]*src="/__l5e/events[^>]*></script>', '', html)
    assert 'lovable-badge' not in html and '/__l5e/events' not in html, 'Lovable badge or analytics left in a page'
    if static:
        html = re.sub(r'<script\b.*?</script>', '', html, flags=re.S)
        html = re.sub(r'<link rel="modulepreload"[^>]*>', '', html)
    # Page links get a trailing slash: Pages serves <route>/index.html there without a redirect.
    html = re.sub(
        r'href="/(?!%s|/)([^"#?]*)' % FILES,
        lambda m: f'href="{BASE}/{m.group(1).strip("/")}{"/" if m.group(1).strip("/") else ""}',
        html,
    )
    html = FILE_REF.sub(rf'\1{BASE}/', html)
    return html.replace('<head>', f'<head><script src="{BASE}/mirror.js"></script>', 1)


PATCHES = [
    # Vite's preload helper builds chunk addresses from the site root.
    ('function(e){return`/`+e}', 'function(e){return`%s/`+e}' % BASE),
    # The app entry: tell the router it lives under BASE.
    ('TSS_ROUTER_BASEPATH:``', 'TSS_ROUTER_BASEPATH:`%s`' % BASE),
    ('basepath:``', 'basepath:`%s`' % BASE),
]
applied: set[str] = set()


def rewrite_text(text: str) -> str:
    text = FILE_REF.sub(rf'\1{BASE}/', text)
    for old, new in PATCHES:
        if old in text:
            text = text.replace(old, new)
            applied.add(old)
    return text


def main() -> None:
    written: set[pathlib.Path] = set()

    def write(rel: str, data: bytes | str) -> None:
        f = OUT / rel.lstrip('/')
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(data.encode('utf-8') if isinstance(data, str) else data)
        written.add(f)

    # Pages: follow internal links from the home page.
    pages: dict[str, str] = {}
    todo = ['/']
    while todo:
        route = todo.pop()
        if route in pages:
            continue
        status, body = fetch(route)
        assert status == 200, f'{route}: HTTP {status}'
        pages[route] = body.decode('utf-8')
        for href in re.findall(r'href="(/(?!%s|/)[^"#?]*)' % FILES, pages[route]):
            todo.append('/' + href.strip('/'))
    status, body = fetch('/this-page-does-not-exist')
    assert status == 404, f'not-found page: HTTP {status}'
    not_found = body.decode('utf-8')

    # Files: everything the pages reference, then everything those scripts and styles reference.
    ref = re.compile(r'''["'`(=](/(?:%s)[^"'`)\s\\<>]*)''' % FILES)
    chunk = re.compile(r'''["'`](?:\./|assets/)([\w.\-]+\.(?:js|css))["'`]''')
    queue = [p for html in [*pages.values(), not_found] for p in ref.findall(html)]
    seen: set[str] = set()
    while queue:
        path = queue.pop()
        if path in seen:
            continue
        seen.add(path)
        target = OUT / path.lstrip('/')
        if not path.endswith(TEXT) and target.is_file() and target.stat().st_size:
            written.add(target)
            continue
        status, body = fetch(path)
        assert status == 200, f'{path}: HTTP {status}'
        if path.endswith(TEXT):
            text = body.decode('utf-8')
            queue += ref.findall(text) + ['/assets/' + c for c in chunk.findall(text)]
            write(path, rewrite_text(text))
        else:
            write(path, body)

    missing = [old for old, _ in PATCHES if old not in applied]
    assert not missing, f'the published code changed, base path patches not applied: {missing}'

    for route, html in pages.items():
        write(f'{route}/index.html', rewrite_html(html))
    # The not-found page is served for any address, so it must not start the app on a route it was not rendered for.
    write('404.html', rewrite_html(not_found, static=True))
    status, robots = fetch('/robots.txt')
    if status == 200:
        write('robots.txt', robots)
    write('mirror.js', MIRROR_JS % {'origin': json.dumps(ORIGIN), 'base': json.dumps(BASE)})
    write('ck.json', json.dumps(MANIFEST, indent='\t') + '\n')
    write('.nojekyll', '')

    # Drop files from earlier runs that the site no longer uses.
    for f in OUT.rglob('*'):
        rel = f.relative_to(OUT)
        # .git, .github and the README belong to the repo, not to the mirrored site.
        if f.is_file() and f not in written and not rel.parts[0].startswith('.git') and rel.name != 'README.md':
            f.unlink()

    # Self-check: every local address in the copy resolves, and none still points at the site root.
    local = re.compile(r'''["'`(=]%s/([^"'`)\s\\<>#?]*)''' % re.escape(BASE))
    for f in written:
        if f.suffix not in ('.html', '.js', '.css'):
            continue
        text = f.read_text(encoding='utf-8')
        assert not FILE_REF.search(text), f'{f}: an address still points at the site root'
        for rel in local.findall(text):
            target = OUT / rel
            assert target.is_file() or (target / 'index.html').is_file(), f'{f}: {rel} is missing from the copy'
    size = sum(f.stat().st_size for f in written)
    print(f'{len(pages)} pages, {len(written)} files, {size / 1e6:.1f} MB -> {OUT}')


if __name__ == '__main__':
    main()
