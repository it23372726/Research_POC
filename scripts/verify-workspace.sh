#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/backend"
uv sync --locked --python 3.12.16
uv run --locked python -m unittest discover -s tests -v
PYTHONPATH=src uv run --locked python -m research_poc.api.smoke
cd "$ROOT/frontend"
npm ci
npm test
npm run build
echo "PASS: workspace verification (browser manual check still required)"
