#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/backend"
# First chart checkout introduces dependencies; lock resolution is required.
uv lock --python 3.12.16
uv sync --locked --python 3.12.16
uv run --locked python -m unittest discover -s tests -v
PYTHONPATH=src uv run --locked python -m research_poc.api.smoke
cd "$ROOT/frontend"
if [[ -f package-lock.json ]]; then
  npm ci
else
  npm install
fi
npm test
npm run build
echo "PASS: workspace verification (browser manual check still required)"
