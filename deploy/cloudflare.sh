#!/usr/bin/env bash
# Deploy to Cloudflare Pages: it serves public/ from what's pushed to GitHub, so deploying is
# pushing. Runs the tests and a release build (fails on draft/TODO content), refuses if public/
# is stale or there are uncommitted changes, tags the commit release-v<version> (deploy time
# and commit), pushes the tag, then the branch. Cloudflare Pages: build command empty, build
# output directory public.
set -e
cd "$(dirname "$0")/.."  # the repo root

usage() {
  echo "Usage: $0 [-h|--help] [--skip-tests]
    --skip-tests  deploy without running the unit tests and lint first" >&2
}

tests=true
while [ $# -gt 0 ]; do
  case "$1" in
    -h|--help) usage; exit 0 ;;
    --skip-tests) tests=false ;;
    *) usage; exit 1 ;;
  esac
  shift
done

if [ -n "$(git status --porcelain)" ]; then
  echo "Error: there are uncommitted changes. Commit or stash them before deploying." >&2
  exit 1
fi

# Nothing on origin that isn't here: a deploy from behind it would undo what's there.
git fetch --quiet origin || { echo "Error: couldn't fetch from origin; not deploying." >&2; exit 1; }
upstream="$(git rev-parse --abbrev-ref --symbolic-full-name '@{u}' 2>/dev/null || echo origin/master)"
behind="$(git rev-list --count "HEAD..$upstream")"
if [ "$behind" -gt 0 ]; then
  echo "Error: $upstream has $behind commit(s) not pulled here. Pull them before deploying." >&2
  exit 1
fi

if [ "$tests" = true ]; then
  { uv run --quiet pytest -q tests && node --test tests/*.test.js >/dev/null; } \
    || { echo "Error: a test failed; not deploying." >&2; exit 1; }
  uvx ruff check build.py tests || { echo "Error: lint failed; not deploying." >&2; exit 1; }
fi

# Release build into a temp dir and compare with the committed public/.
uv run --quiet build.py --check --release || {
  echo "Error: not deploying. Fix draft/TODO content, or run 'uv run build.py' and commit public/." >&2
  exit 1
}

# Version: the deploy time in UTC and the commit, YYYY-MM-DD_hh.mm.ss_<short sha>.
version="$(date -u +%Y-%m-%d_%H.%M.%S)_$(git rev-parse --short HEAD)"
tag="release-v${version}"
git tag -a "$tag" -m "Deploy carlschuyler-home version ${version} to Cloudflare Pages"
git push origin "$tag"

# Last, the branch: this is what Cloudflare Pages builds from.
git push
echo "Pushed. Cloudflare Pages deploys $(git rev-parse --short HEAD) from GitHub."
