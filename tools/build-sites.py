# Fills the project-site template once per entry in src/lib/collections.json and writes sites/<slug>/.
# Content comes from the tracked files of ../pendallum, so audio, video and oversized files never get in.
#
#   uv run --with pillow --with pillow-heif python tools/build-sites.py [--build] [slug ...]
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

from PIL import Image, ImageOps
from pillow_heif import register_heif_opener

register_heif_opener()

CK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PEND = os.path.join(CK, 'pendallum')
TEMPLATE = os.path.join(CK, 'project-site')
SITES = os.path.join(CK, 'sites')
OWNER = 'wolfwdavid'

IMAGES = {'.jpg', '.jpeg', '.png', '.heic'}
DOCS = {'.pdf', '.docx', '.doc', '.txt'}
# Other people's personal details: counted on the site, never named or copied.
PRIVATE = ('contacts/', 'drive/42/CONTACT LIST', 'liberatory-learners/People who have said yes',
           'drive/office-hours/Office Hours- 2026.xlsx', 'drive/acting-modelling/Cosmic_Fee - HN Talent Release Form')
# Listed by name only: applications with personal details, third-party course material and fonts.
NAME_ONLY = ('drive/grants-and-awards/', 'drive/42/GRANTS/', 'drive/artist-roadmap/', 'drive/42/CARD EDITIONS/fonts/')

EMAIL = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
PHONE = re.compile(r'(?<!\d)(?:\+?\d{1,3}[-. ]?)?\(?\d{3}\)?[-. ]\d{3}[-. ]\d{4}(?!\d)')


def redact(text):
    return PHONE.sub('[phone removed]', EMAIL.sub('[email removed]', text))


def human(b):
    if b < 1024 * 1024:
        return f'{max(1, round(b / 1024))} KB'
    return f'{b / 1024 ** 2:.1f} MB'


def tracked(source):
    out = subprocess.run(['git', '-C', PEND, 'ls-files', '-z', '--', source], capture_output=True, check=True).stdout
    return [p for p in out.decode('utf-8').split('\0') if p]


def parse_note(path, rel, used):
    lines = open(path, encoding='utf-8').read().splitlines()
    title = os.path.splitext(os.path.basename(rel))[0]
    if lines and lines[0].startswith('# '):
        title, lines = lines[0][2:].strip(), lines[1:]
    lines = [l for l in lines if not re.fullmatch(r'_From .*_', l.strip())]
    body = re.sub(r'\n{3,}', '\n\n', '\n'.join(l.rstrip() for l in lines)).strip()
    # Apple Notes repeats the title as the first line of the body.
    if body.split('\n', 1)[0].strip().lower() == title.lower():
        body = body.split('\n', 1)[1].strip() if '\n' in body else ''
    stem = os.path.splitext(os.path.basename(rel))[0]
    m = re.match(r'(\d{4}-\d{2}-\d{2})-(.*)', stem)
    slug = re.sub(r'[^a-z0-9-]+', '-', stem.lower()).strip('-') or 'note'
    while slug in used:
        slug += '-2'
    used.add(slug)
    return {'slug': slug, 'title': redact(title), 'date': m.group(1) if m else '', 'body': redact(body)}


def parse_index(path):
    """drive/<name>/INDEX.md: the Drive folder link and the table of files that are not in the repo."""
    folder, media = None, []
    for line in open(path, encoding='utf-8'):
        if line.startswith('Drive folder: '):
            folder = line.split(': ', 1)[1].strip()
        m = re.match(r'\| (.+) \| ([\d.]+ [KMG]B) \| (?:\[open\]\((.+?)\)|.*) \|$', line.strip())
        if m:
            media.append({'name': m.group(1), 'size': m.group(2), 'link': m.group(3) or ''})
    return folder, media


def web_image(src, key, img_dir):
    """Returns (file, thumb, w, h) for a web-sized JPEG pair, or None if the file cannot be read."""
    full, thumb = os.path.join(img_dir, key + '.jpg'), os.path.join(img_dir, key + '_t.jpg')
    try:
        if not (os.path.exists(full) and os.path.exists(thumb)):
            im = ImageOps.exif_transpose(Image.open(src))
            if im.mode in ('RGBA', 'LA', 'P'):
                im = im.convert('RGBA')
                flat = Image.new('RGB', im.size, 'white')
                flat.paste(im, mask=im.getchannel('A'))
                im = flat
            im = im.convert('RGB')
            im.thumbnail((1600, 1600))
            im.save(full, 'JPEG', quality=82)
            im.thumbnail((480, 480))
            im.save(thumb, 'JPEG', quality=76)
        with Image.open(thumb) as t:
            return key + '.jpg', key + '_t.jpg', t.width, t.height
    except Exception as e:  # unreadable image: the caller lists it by name instead
        print(f'  skip image {src}: {e}')
        return None


def build_site(p):
    slug, repo = p['slug'], f"{OWNER}/ck-{p['slug']}"
    dest = os.path.join(SITES, slug)
    for stale in ('src', os.path.join('static', 'files')):
        shutil.rmtree(os.path.join(dest, stale), ignore_errors=True)
    shutil.copytree(TEMPLATE, dest, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns('node_modules', '.svelte-kit', 'build'))
    img_dir, file_dir = os.path.join(dest, 'static', 'img'), os.path.join(dest, 'static', 'files')
    os.makedirs(img_dir, exist_ok=True)
    os.makedirs(file_dir, exist_ok=True)

    c = {'slug': slug, 'name': p['name'], 'blurb': p['blurb'], 'accent': p['accent'], 'repo': repo,
         'driveFolders': [], 'notes': [], 'images': [], 'documents': [], 'media': [], 'other': [], 'privateCount': 0}
    used, keep = set(), set()
    for source in p['sources']:
        for rel in sorted(tracked(source)):
            path = os.path.join(PEND, rel)
            inner = rel[len(source):].lstrip('/')
            ext = os.path.splitext(rel)[1].lower()
            key = hashlib.sha1(rel.encode()).hexdigest()[:12]
            if not os.path.isfile(path):
                continue  # tracked but not on disk (the two videos Windows cannot check out)
            if rel.startswith(PRIVATE):
                c['privateCount'] += 1
            elif source.startswith('drive/') and inner == 'INDEX.md':
                folder, media = parse_index(path)
                if folder:
                    c['driveFolders'].append({'name': source.split('/', 1)[1], 'url': folder})
                c['media'] += media
            elif rel.startswith(NAME_ONLY):
                c['other'].append(inner)
            elif ext == '.md':
                c['notes'].append(parse_note(path, rel, used))
            elif ext in IMAGES and (made := web_image(path, key, img_dir)):
                keep.update(made[:2])
                c['images'].append({'src': 'img/' + made[0], 'thumb': 'img/' + made[1], 'w': made[2], 'h': made[3],
                                    'caption': os.path.splitext(os.path.basename(rel))[0]})
            elif ext in DOCS:
                name = key[:6] + '-' + re.sub(r'[^A-Za-z0-9._-]+', '-', os.path.basename(rel)).strip('-')
                shutil.copyfile(path, os.path.join(file_dir, name))
                c['documents'].append({'name': inner, 'href': 'files/' + name, 'size': human(os.path.getsize(path))})
            else:
                c['other'].append(inner)
    for f in os.listdir(img_dir):
        if f not in keep:
            os.remove(os.path.join(img_dir, f))

    live = f'https://{OWNER}.github.io/ck-{slug}/'
    counts = {k: len(c[k]) for k in ('notes', 'images', 'documents', 'media')}
    manifest = {'slug': slug, 'name': p['name'], 'version': '1.0.0', 'blurb': p['blurb'], 'repo': repo, 'live': live,
                'data': {'kind': 'collection', **counts}}
    dump = lambda o, *parts: json.dump(o, open(os.path.join(dest, *parts), 'w', encoding='utf-8', newline='\n'),
                                       ensure_ascii=False, indent='\t')
    dump(c, 'src', 'lib', 'content.json')
    dump(manifest, 'static', 'ck.json')
    with open(os.path.join(dest, 'README.md'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(f"# {p['name']}\n\n{p['blurb']}\n\nLive at {live}\n\nA Cosmic Kitty project site, built with SvelteKit. "
                 f"The content is in `src/lib/content.json` and `static/`.\n\n```sh\nnpm install\nnpm run dev\n```\n")
    # Self-check: every note link is unique and every published file exists.
    assert len({n['slug'] for n in c['notes']}) == len(c['notes'])
    for item in c['images'] + c['documents']:
        assert os.path.isfile(os.path.join(dest, 'static', item.get('src') or item['href'])), item
    print(f"{slug:24} notes {counts['notes']:3}  images {counts['images']:3}  docs {counts['documents']:3}  "
          f"media {counts['media']:3}  other {len(c['other']):3}  private {c['privateCount']}")
    return dest, c


def vite_build(dest, c):
    # sites/ sits under ck/, so Node finds the dashboard's node_modules; no install per site.
    env = dict(os.environ, BASE_PATH=f"/ck-{c['slug']}")
    r = subprocess.run('npx vite build', cwd=dest, env=env, shell=True, capture_output=True, text=True, encoding='utf-8')
    out = os.path.join(dest, 'build')
    ok = (r.returncode == 0 and os.path.isfile(os.path.join(out, 'index.html'))
          and os.path.isfile(os.path.join(out, 'ck.json'))
          and all(os.path.isfile(os.path.join(out, 'notes', n['slug'], 'index.html')) for n in c['notes']))
    print(f"  build {'ok' if ok else 'FAILED'}")
    if not ok:
        print((r.stdout + r.stderr)[-1500:])
    return ok


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    projects = json.load(open(os.path.join(CK, 'src', 'lib', 'collections.json'), encoding='utf-8'))
    unknown = set(args) - {p['slug'] for p in projects}
    if unknown:
        sys.exit(f'unknown slug: {sorted(unknown)}')
    failed = []
    for p in projects:
        if args and p['slug'] not in args:
            continue
        dest, c = build_site(p)
        if '--build' in sys.argv and not vite_build(dest, c):
            failed.append(p['slug'])
    sys.exit(f'FAILED: {failed}' if failed else 0)
