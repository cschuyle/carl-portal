#!/usr/bin/env bash
# Pulls the demo apps' newest images on the demos VM and restarts what changed. Also copies
# DEMOS-CHEATSHEET.md to ~ there, for reading while signed in.
set -euo pipefail
cd "$(dirname "$0")"

scp -q DEMOS-CHEATSHEET.md demos:
ssh demos 'cd /opt/demos && docker compose pull && docker compose up -d'
