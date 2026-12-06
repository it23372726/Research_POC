#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/backend"
uv sync --locked --python 3.12.16
uv run --locked python -m unittest discover -s tests -v
# 10 stored cents = provisional 0.10 USDT instrument tick; override as needed.
PYTHONPATH=src uv run --locked python -m research_poc.api.parity_smoke --tick-units "${1:-10}"
cd "$ROOT/frontend"
npm ci
npm test
npm run build
echo "PASS: fixed-anchor comparison checkpoint (not reference parity certification)"
