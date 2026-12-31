#!/usr/bin/env bash
# Local dev: build the site, serve public/ over HTTP, rebuild when sources change.
# Refresh the browser to see changes. A failed build stops it, with an error exit.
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

build() {
  uv run --quiet build.py && return
  echo "run-dev: build failed, so public/ is out of date. Stopping: fix the error above and rerun." >&2
  exit 1
}

# The server, and fswatch if it's in use
cleanup() { pkill -P $$ 2>/dev/null || true; }
trap cleanup EXIT

build
# Serve from a stable directory: build.py replaces public/ on every run.
python3 -m http.server "$PORT" --bind 127.0.0.1 --directory "$ROOT" >/dev/null 2>&1 &

echo "Serving: http://127.0.0.1:${PORT}/public/index.html"
echo "         http://127.0.0.1:${PORT}/public/cv.html"
echo "Watching: ${WATCH[*]}  (Ctrl-C to stop)"

if command -v fswatch &>/dev/null; then
  # Not a pipe: build's exit must end this script, not just a subshell.
  while read -r _; do build; done < <(exec fswatch -o -r "${WATCH[@]}")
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
