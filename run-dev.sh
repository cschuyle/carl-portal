#!/usr/bin/env bash
# Local dev: build the site, serve public/ over HTTP, rebuild when sources change.
# Refresh the browser to see changes.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

PORT=8765
while [[ $# -gt 0 ]]; do
  case "$1" in
    --port) PORT="${2:?--port requires a number}"; shift 2 ;;
    --port=*) PORT="${1#*=}"; shift ;;
    -h | --help)
      echo "Usage: $0 [--port N]"
      echo "  Builds into public/, serves http://127.0.0.1:\$PORT/ and rebuilds on changes to"
      echo "  content/, data/, templates/, static/ and build.py."
      exit 0
      ;;
    *) echo "Unknown option: $1" >&2; exit 1 ;;
  esac
done

WATCH=(content data templates static build.py)

build() { uv run --quiet build.py || true; }

SERVER_PID=""
cleanup() { [[ -n "$SERVER_PID" ]] && kill "$SERVER_PID" 2>/dev/null || true; }
trap cleanup EXIT

build
# Serve from a stable directory: build.py replaces public/ on every run.
python3 -m http.server "$PORT" --bind 127.0.0.1 --directory "$ROOT" >/dev/null 2>&1 &
SERVER_PID=$!

echo "Serving: http://127.0.0.1:${PORT}/public/index.html"
echo "         http://127.0.0.1:${PORT}/public/cv.html"
echo "Watching: ${WATCH[*]}  (Ctrl-C to stop)"

if command -v fswatch &>/dev/null; then
  fswatch -o -r "${WATCH[@]}" | while read -r _; do build; done
else
  echo "Tip: install fswatch for instant rebuilds (brew install fswatch). Using 1s polling." >&2
  sig() { find "${WATCH[@]}" -type f -exec stat -f '%m %N' {} + 2>/dev/null | shasum; }
  last=$(sig)
  while true; do
    sleep 1
    now=$(sig)
    if [[ "$now" != "$last" ]]; then last=$now; build; fi
  done
fi
