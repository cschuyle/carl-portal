.PHONY: dev hooks build check test lint fetch-cv publish-cv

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
	node --test tests/*.test.js

lint:
	uvx ruff check build.py tests scripts/fetch-cv.py scripts/publish-cv.py scripts/dev-server.py

# The CV's versions (docs/cv-for-this-site.md), into data/cv/: from a published set (URL=<its URL>)
# or a folder (FROM=<folder>)
fetch-cv:
	uv run scripts/fetch-cv.py $(if $(FROM),--from "$(FROM)","$(URL)")

# Publish a CV set from a folder to S3: FROM=<folder> BUCKET=<bucket> [PREFIX=cv] [PROFILE=<aws profile>]
publish-cv:
	uv run --with boto3 scripts/publish-cv.py "$(FROM)" --bucket "$(BUCKET)" --prefix "$(or $(PREFIX),cv)" $(if $(PROFILE),--profile "$(PROFILE)")
