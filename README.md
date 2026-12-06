# Research POC

Local-first BTCUSDT USD-M perpetual market-structure research workspace. Inspect chronological market candles and versioned SMC analysis, replay without future data, compare the reference engine with Pine, and generate reproducible research datasets. The application is not a trading platform.

## Start here

- [Master research tracker: POC to datasets](RESEARCH_TRACKER.md) — completed work, remaining stages, dependencies and acceptance gates.
- [Current project status](PROJECT_STATUS.md) — verified checkpoints, identities and open limitations.
- [Reference fidelity policy](docs/REFERENCE_PARITY_POLICY.md) — controlling rule: no algorithm improvements before reference validation.
- [Architecture](docs/ARCHITECTURE.md) · [Data policy](docs/DATA_POLICY.md) · [Changelog](CHANGELOG.md)

## Current checkpoint (2026-12-07)

Active development branch: `engine/v12-reference`. Chart and replay interface accepted by user for current scope, including latest toolbar/settings layout. Full-history and fixed-anchor 15M + 4H Goal 1 candidate runs are operational. Preliminary overlapping 4H TradingView comparison is promising, not full reference certification. Source quality remains provisional; no training-approved dataset, strategy implementation or ML training. See master tracker for next tasks.

## Run locally

Native macOS ARM64 target; Python 3.12.16 via uv, Node 24.23.0. Both dependency locks are committed. Existing local configuration and artifacts are required; no data rebuild for ordinary UI use.

From repository root on the correct branch:

```sh
git fetch origin
git merge --ff-only origin/engine/v12-reference
(cd backend && uv sync --locked --python 3.12.16)
(cd frontend && npm ci)
bash scripts/dev.sh
```

Open http://127.0.0.1:5173. Backend binds 127.0.0.1:8000. Stop with Ctrl-C. Do not expose the local service remotely; no authentication or live trading. If new to the project, first follow [Stage 1A data configuration](docs/STAGE1A_CHECKPOINT.md), [combined export](docs/PRIMARY_GOAL1.md) and [reference visual workspace](docs/REFERENCE_VISUAL_WORKSPACE.md). Raw and generated data are not bundled.

## Verification

```sh
(cd backend && uv run --locked python -m unittest discover -s tests -v)
(cd frontend && npm test && npm run build)
```

Latest expected totals 167 backend / 51 frontend. Full 167 backend and 32 frontend tests plus visual smoke passed at 6b5ccc2; subsequent frontend updates were user-checked, latest raw full-suite transcript not captured. For reference artifact/visual verification use `bash scripts/verify-reference-visuals.sh`. For creating the separate fixed-anchor comparison run use `bash scripts/verify-parity-workspace.sh`. These scripts may build/reuse artifacts; read their docs first.

## Workspace

Nine display intervals, independent 1M/15M/4H replay clock, continuous incremental playback, pan/zoom and follow/detach, causal developing candles, exact-value inspector, SMC visibility, structural events/levels/pivots, themes and configurable saved-run management. Chart-only settings do not alter calculation. No manual drawings. Engine selection is distinct from display timeframe and initialization. See [layout](docs/WORKSPACE_LAYOUT.md), [replay](docs/REPLAY_UX.md) and [frontend guide](frontend/README.md).

## Documentation index

- Data: [ingestion](docs/SOURCE_INGESTION.md), [schema](docs/CANDLE_SCHEMA.md), [canonical](docs/CANONICAL_STORAGE.md), [aggregation](docs/TIMEFRAME_AGGREGATION.md), [queries](docs/HISTORICAL_QUERIES.md), [validation](docs/VALIDATION.md), [source review](docs/ZERO_TRADE_FOLLOWUP.md), [checkpoint](docs/STAGE1A_CHECKPOINT.md).
- Engine: [foundation](docs/ENGINE_FOUNDATION.md), [15M candidate](docs/REFERENCE15.md), [analysed data](docs/ANALYSED_DATASET.md), [Primary Goal 1](docs/PRIMARY_GOAL1.md), [audit](docs/PRIMARY_AUDIT.md), [mode comparison](docs/PRIMARY_MODE_COMPARISON.md), [parity workspace](docs/PARITY_WORKSPACE.md), [visual and run manager](docs/REFERENCE_VISUAL_WORKSPACE.md).
- UI: [initial chart](docs/CHART_WORKSPACE.md), [chart UX](docs/CHART_UX.md), [smooth replay](docs/REPLAY_UX.md), [workspace layout](docs/WORKSPACE_LAYOUT.md).

Individual design notes are historical implementation checkpoints; their old expected test counts and pending features may be superseded by the current status and tracker.

## Public repository hygiene

Never commit raw or generated datasets, private Pine/proposal material, credentials, local configuration, local paths or logs. Keep private detailed strategy/model specifications outside public Git. Chart attribution retained. Versioned outputs and source evidence stay in the external dataset root. No automatic repairs or training approval.
