# Public-facing Me Portal

Static site built by `build.py` (Python, Jinja2, Markdown, YAML) into `public/`.

## Layout

- `content/home.md` — home page prose (Markdown with front matter)
- `data/cv.yaml` — CV; `detail: true` and `[[full: ...]]` mark full-CV-only content
- `data/facets.yaml` — focus vocabulary shared by CV and portfolio
- `templates/` — Jinja2 page templates
- `static/` — copied verbatim into `public/` (CSS, JS, `_headers`, `robots.txt`)
- `public/` — generated; committed; the deployed site

## Development

```
make dev       # ./run-dev.sh: build, serve http://127.0.0.1:8765/public/, rebuild on change
make build     # uv run build.py
make check     # fail if public/ is stale
make test      # unit tests
make lint      # ruff
```

`uv run build.py --release` fails if any content is marked `draft: true` or contains `TODO`.

## Deploy

```
deploy/cloudflare.sh
```

Runs tests and lint, then a release build that must match the committed `public/` (no draft/TODO
content). Refuses uncommitted changes or a branch behind origin. Tags the commit
`release-v<version>`, pushes the tag and the branch; Cloudflare Pages deploys from GitHub
(build command empty, build output directory `public`). `make hooks` installs a pre-commit hook
that rejects commits while `public/` is stale.

Cloudflare URL: https://carl-portal.pages.dev/
