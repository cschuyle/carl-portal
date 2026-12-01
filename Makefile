.PHONY: dev deploy hooks build check test lint

# deploy: hooks → release build → commit public/ if changed → require clean tree → push

dev:
	./run-dev.sh

hooks:
	@chmod +x scripts/install-git-hooks.sh .githooks/pre-commit 2>/dev/null || true
	./scripts/install-git-hooks.sh

build:
	uv run build.py

check:
	uv run build.py --check

test:
	uv run pytest -q tests

lint:
	uvx ruff check build.py tests

deploy: hooks
	uv run build.py --release
	@git diff --quiet HEAD -- public 2>/dev/null && [ -z "$$(git ls-files --others --exclude-standard public)" ] || (git add public && git commit -m "chore: rebuild static site ($$(date +%Y-%m-%d))")
	@if [ -n "$$(git status --porcelain)" ]; then \
		echo >&2 "deploy: uncommitted changes remain — commit or stash before pushing."; \
		git status --short >&2; \
		exit 1; \
	fi
	@git push
