.PHONY: dev hooks build check test lint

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
	node --test tests/

lint:
	uvx ruff check build.py tests
