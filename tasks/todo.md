# CK dashboard — build checklist

## Step A — clear the old flipbook site
- [x] `git rm` old flipbook files (now in ck-vegan-not-vegan)
- [x] `.gitignore`: node_modules, build, .svelte-kit, logs, nested repos
- [x] Commit "Remove flipbook files now hosted in ck-vegan-not-vegan"

## Step B — scaffold
- [x] package.json / .npmrc / svelte.config.js / vite.config.ts / tsconfig.json
- [x] src/app.html, src/app.d.ts, src/routes/+layout.ts
- [x] static/.nojekyll, favicon.svg, robots.txt, images/
- [x] .github/workflows/deploy.yml (master branch, BASE_PATH=/ck)
- [x] tools/verify-build.mjs
- [x] npm install → package-lock.json

## Step C — dashboard
- [x] src/lib/projects.ts
- [x] src/lib/manifest.ts + tests
- [x] src/lib/github.ts (ETag cache, Link header, relativeTime) + tests
- [x] src/lib/csv.ts + tests
- [x] src/lib/live/{flipbook,sheet}.ts + tests
- [x] src/lib/dashboard.svelte.ts (runes store, 5-min refresh, pause when hidden)
- [x] Components: ProjectCard, GithubBlock, Flipbook/Capture/Sheet panels, QrCode, StatusPill
- [x] +layout.svelte + app.css tokens, +page.svelte
- [x] tools/dev-siblings.mjs (CORS static server for local `devLive` URLs)

## Verify
- [x] npm run check clean (0 errors, 0 warnings)
- [x] npm test green (25 tests)
- [x] npm run dev + Playwright pass at 390px and 1280px: 3 cards Live via dev-siblings, flipbook 93 screens / 11 sections, capture tag QR swap, sheet summary, QR overlay (Escape + Close), Share → clipboard toast, "Repo not found yet" for the 3 uncreated repos, GitHub 200 + 304 path against wolfwdavid/ck
- [x] BASE_PATH=/ck build → npm run verify → preview at /ck/
- [x] Commit "Add CK dashboard connecting the project repos"

## Deploy (2026-11-10)
- [x] Pages switched to build_type=workflow; Actions deploy green; live at https://wolfwdavid.github.io/ck/
- [x] Project repos created + Pages enabled: ck-vegan-not-vegan, ck-contact-capture, ck-food-rescue (all 200, ck.json CORS-open)
- [x] Live dashboard verified headlessly: 3 cards Live, GitHub blocks populated, flipbook/capture/sheet panels render, no page errors

## Owner follow-ups
- [ ] contact-capture: set `FORMSUBMIT_TARGET` in js/config.js, submit once + click the activation email, flip `configured` in ck.json
- [ ] food-rescue: set `SHEET_ID` in js/config.js and `sheetId` in ck.json once the team's sheet exists
- [ ] restyle pass once CK reacts to the first version

## Review
- Local dev needs `npm run dev:siblings` (not `python -m http.server`): the dashboard fetches `ck.json` cross-origin, and only GitHub Pages / the Node helper send `Access-Control-Allow-Origin`.
- Before a project repo exists the GitHub block shows "Repo not found yet" and the card is Down; both resolve on the next 5-minute refresh once the site is published.
- Each refresh costs up to 9 unauthenticated GitHub requests (3 per repo); unchanged responses come back 304 and do not count against the 60/hr limit.

## Project log (2026-11-10)
- [x] src/lib/notes.ts + tests: open issues on wolfwdavid/ck become notes; labels give the project and the working-on flag
- [x] ChatLog panel above the cards (log, project picker, Send opens a prefilled GitHub issue); "Working on" pill on the active card
- [x] Labels created on wolfwdavid/ck: working-on, vegan-not-vegan, contact-capture, food-rescue
- [x] `npm run note -- -t "text" -b "" -l food-rescue -l working-on` posts from the terminal
- [x] npm run check clean, npm test green (31), browser pass at 390px and 1280px with sample notes
- [x] Commit and push to deploy

### Review
- The working-on project is the project label on the newest open issue that also carries `working-on`; closing an issue removes it from the log.
- Only issues from the repo owner, members or collaborators are shown, so strangers cannot post to the dashboard.
- One extra unauthenticated GitHub request per refresh; the log shows the newest 30 open notes.

## Replies in the project log (2026-11-11)
- [x] tools/reply.mjs + .github/workflows/reply.yml: a new note or a comment from someone with repo access gets an automatic reply in the thread
- [x] Dashboard shows thread replies under each note (one more GitHub request per refresh)
- [x] npm run check clean, npm test green (34)
- [ ] Owner: add the `ANTHROPIC_API_KEY` repository secret, then post a note to test the reply end to end

### Review
- The reply job only runs for the owner, members and collaborators; comments from anyone else are neither answered nor sent to the model.
- The bot can only post comments. Labels and closing notes stay manual.

## Collection sites (2026-12-08)
- [x] `project-site/` SvelteKit template (home, note pages) sharing the dashboard's tokens
- [x] `tools/build-sites.py`: content from pendallum's tracked files, web-sized images, private files withheld, emails and phone numbers redacted
- [x] 39 sites built locally (39/39 `vite build` ok); screenshots at 390px and 1280px, no page errors, no horizontal scroll
- [x] Dashboard: `collection` manifest kind + test, cards without the GitHub block (rate limit)
- [x] `tools/publish-sites.sh`: repos created, Pages on Actions, pushed
- [x] Published (2026-12-09): 39 public repos `wolfwdavid/ck-<slug>`, every `ck.json` returns 200; live dashboard shows 42 cards, none down, no page errors

### Review
- Each site is an archive page of what the project folder holds, not a designed site. Thin ones (recordings or withheld files only): Tara, Videos from Hard Drive, Rehearsal, Live Performances, Contacts, Grants and Awards, Artist Roadmap, Magic.
- Withheld from the public sites: 18 files with other people's contact details (counted only); grant applications, Artist Roadmap worksheets and fonts (listed by title only); emails and phone numbers inside notes (redacted). Audio and video are Drive links.
- Two projects named in `pendallum/PROJECTS.md` have no files and so no site: the Titties app and the Vegan Musician App.
- The publish run was killed once at 22/39 when the machine ran low on memory; the script is idempotent, so re-running it finished the rest.
- Editorial, grant, alt-text and transcription tools for these projects are in the private repo `wolfwdavid/ck-tools` (`ai_tools/ck_tools/` on this machine). Checked with `--dry-run` only: no API key on this machine.

## Lovable sites on GitHub Pages (2026-12-20)

Two projects in the "ana's Lovable" workspace: Liberatory Learners (TanStack Start, unpublished in Lovable) and Ananotana (published in Lovable; its code is not readable from this account: 403 `project_blocked_by_connection_access`).

Decided with the owner: code reaches GitHub through Lovable's GitHub sync; the Pages copy of the contact form posts to FormSubmit; public repos now.

- [x] Dashboard cards for both sites as `external` entries (2026-12-20): Ananotana links to ananotana.com; Liberatory Learners shows Draft and links to the Lovable preview. Checked in Chrome at 390px and 1280px: 44 cards, none down, no page errors
- [ ] Owner: Connect GitHub in each Lovable project. Repo name must not be `ck-liberatory-learners` (taken by the collection site)
- [ ] Owner: the email address the FormSubmit contact form should deliver to
- [ ] Clone both repos next to `sites/`; check `.env` and history for anything that is not a publishable key
- [ ] Liberatory Learners: static build for Pages in a separate vite config (base path, prerender all routes), leaving Lovable's own build untouched
- [ ] Liberatory Learners: copy the 7 images served from Lovable's `/__l5e/assets-v1/` path into the repo
- [ ] Liberatory Learners: ContactForm posts to FormSubmit in the Pages build only
- [ ] Ananotana: same static build; check what the EmailOctopus signup needs once the code is readable
- [ ] Each repo: `.github/workflows/deploy.yml`, `ck.json`, Pages set to Actions
- [ ] Dashboard: `site` manifest kind + test, two entries in `src/lib/projects.ts`, README table
- [ ] Verify: both sites load at 390px and 1280px with no page errors, every route by direct URL, form submits, dashboard shows both cards Live

### Owner follow-ups
- [ ] Read through the published sites (personal writing, photos of people, Office Hours) and say what should come down
- [ ] Set `ANTHROPIC_API_KEY` and run each `ck_tools` command once against the live API
