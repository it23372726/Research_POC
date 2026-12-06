# Research POC

Local-first research workspace for chronological BTCUSDT USD-M perpetual market-data analysis and independent, replaceable market-structure engines.

## Current scope
Stage 1A: repository and data foundation. See [PROJECT_STATUS.md](PROJECT_STATUS.md), [architecture](docs/ARCHITECTURE.md), [source ingestion](docs/SOURCE_INGESTION.md) and [canonical storage](docs/CANONICAL_STORAGE.md) and [timeframe aggregation](docs/TIMEFRAME_AGGREGATION.md) and [historical queries](docs/HISTORICAL_QUERIES.md) and [validation](docs/VALIDATION.md) and [consolidated checkpoint](docs/STAGE1A_CHECKPOINT.md). The first chart workspace vertical slice is implemented; target build and browser verification pending. No market engine, trading system or ML pipeline yet.

## Development setup
Target: native macOS ARM64, uv-managed Python 3.12.16, Node.js 24.23.0 (frontend later).

```sh
uv python install 3.12.16
cd backend
uv sync --locked --python 3.12.16
uv run --locked python -m unittest discover -s tests -v
```

Polars 1.35.2 is the first runtime dependency. The reviewed uv.lock is committed; use locked sync for reproducibility. Keep the raw dataset outside the repository. Set DATASET_ROOT in each new shell session, then follow the canonical storage guide. Historical queries additionally require the selected canonical and derived fingerprints.

## Public repository hygiene
Do not commit raw archives, derived data, private research documents, credentials, logs, local paths or unpublished reference scripts. Review staged changes before committing. See [data policy](docs/DATA_POLICY.md).

For the current batched v2 data verification and persistent local inspection setup, follow [Stage 1A checkpoint](docs/STAGE1A_CHECKPOINT.md). Do not use provisional source-quality metadata as a model feature.

## Stage 1B workspace
From repository root on feature/chart-workspace, run `bash scripts/verify-workspace.sh` and then `bash scripts/dev.sh`. Open http://127.0.0.1:5173. Uses the existing inspection configuration; no dataset rebuild. See [chart workspace](docs/CHART_WORKSPACE.md). Python/npm locks reviewed and committed; verification uses locked synchronization.

## Current focused research workspace
Manual drawing tools are no longer part of the active interface. For causal developing candles, replay clock controls and explicitly non-SMC diagnostic engine overlays, use `bash scripts/verify-engine-workspace.sh` then `bash scripts/dev.sh` from the repository root. See [engine foundation](docs/ENGINE_FOUNDATION.md). This supersedes earlier manual-drawing and completed-only replay descriptions. Actual V12.1.3 SMC remains a separate reference-port stage.

## Reference candidate development
The first 15M V12.1.3 candidate is on engine/v12-reference. Run `bash scripts/verify-reference-workspace.sh` then `bash scripts/dev.sh` from root. See [reference candidate](docs/REFERENCE15.md). Candidate only: 4H structure and TradingView parity remain pending.

## Full-history analysed candidate dataset
Use `bash scripts/verify-history-workspace.sh` then `bash scripts/dev.sh` from root on engine/v12-reference. See [analysed dataset](docs/ANALYSED_DATASET.md). Candidate export only, not research or training approved.

## Combined 15M + 4H Goal 1 candidate
Run `bash scripts/verify-primary-workspace.sh` then `bash scripts/dev.sh`. See [Primary candidate](docs/PRIMARY_GOAL1.md). No strategy/model implementation or research acceptance.

## Current development priority: reference fidelity
The combined 15M + 4H candidate and full-history export are operational on the target. Preserve V12.1.3 behavior unchanged until the user completes visual reference validation. Only port fidelity corrections and necessary POC infrastructure adaptations are in scope. See [controlling reference parity policy](docs/REFERENCE_PARITY_POLICY.md) and [current status](PROJECT_STATUS.md); this supersedes older roadmap language about immediate algorithm improvements. No training approval.

## Matched-anchor comparison checkpoint
Run `bash scripts/verify-parity-workspace.sh` and `bash scripts/dev.sh` from root. Select V12.1.3 fixed-anchor comparison; full-history candidate remains separate. See [comparison instructions and remaining fidelity gaps](docs/PARITY_WORKSPACE.md).

## Reference visual workspace and run manager
Run `bash scripts/verify-reference-visuals.sh` then `bash scripts/dev.sh`. This uses both existing combined SMC runs, generates separate drawing indices, and adds original reference display controls and graphical run settings. See [visual workspace and remaining parity gaps](docs/REFERENCE_VISUAL_WORKSPACE.md). No algorithm semantics changed.
