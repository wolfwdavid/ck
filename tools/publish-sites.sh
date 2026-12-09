#!/usr/bin/env bash
# Publishes sites/<slug>/ to the public repo wolfwdavid/ck-<slug> and turns on GitHub Pages (Actions build).
# Safe to re-run: existing repos are reused and unchanged sites make no commit.
#   bash tools/publish-sites.sh [slug ...]      (no slugs = every folder in sites/)
set -euo pipefail
export MSYS_NO_PATHCONV=1   # Git Bash would rewrite /repos/... API paths into Windows paths
cd "$(dirname "$0")/.."
OWNER=wolfwdavid
slugs=("$@")
[ ${#slugs[@]} -eq 0 ] && slugs=($(ls sites))

for slug in "${slugs[@]}"; do
	dir="sites/$slug" repo="$OWNER/ck-$slug"
	[ -f "$dir/static/ck.json" ] || { echo "$slug: not built, skipping"; continue; }
	name=$(grep -m1 '"name"' "$dir/static/ck.json" | sed 's/.*"name": "\(.*\)",/\1/')

	[ -d "$dir/.git" ] || git -C "$dir" init -q -b main
	git -C "$dir" add -A
	if ! git -C "$dir" diff --cached --quiet; then
		if git -C "$dir" rev-parse -q --verify HEAD >/dev/null; then msg="Update $name project site"; else msg="Add $name project site"; fi
		git -C "$dir" commit -q -m "$msg"
	fi

	if ! gh repo view "$repo" >/dev/null 2>&1; then
		gh repo create "$repo" --public --description "$name: a Cosmic Kitty project site" >/dev/null
		sleep 2   # creating many repos in a burst trips GitHub's abuse limit
	fi
	git -C "$dir" remote get-url origin >/dev/null 2>&1 || git -C "$dir" remote add origin "https://github.com/$repo.git"
	# Pages must be set to "GitHub Actions" before the deploy workflow's first run can succeed.
	gh api "repos/$repo/pages" >/dev/null 2>&1 || gh api -X POST "repos/$repo/pages" -f build_type=workflow >/dev/null 2>&1 || true
	git -C "$dir" push -q -u origin main
	gh api "repos/$repo/pages" >/dev/null 2>&1 || { gh api -X POST "repos/$repo/pages" -f build_type=workflow >/dev/null; gh workflow run deploy.yml -R "$repo" >/dev/null; }
	echo "$slug: pushed to https://github.com/$repo"
done
