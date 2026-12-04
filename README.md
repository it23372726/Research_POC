# Research POC

Local-first research workspace for chronological BTCUSDT USD-M perpetual market-data analysis and independent, replaceable market-structure engines.

## Current scope
Stage 1A: repository and data foundation. See [PROJECT_STATUS.md](PROJECT_STATUS.md) and [architecture](docs/ARCHITECTURE.md). No working chart, market engine, trading system or ML pipeline yet.

## Development setup
Target: native macOS ARM64, uv-managed Python 3.12.16, Node.js 24.23.0 (frontend later).

```sh
uv python install 3.12.16
cd backend
uv run --python 3.12.16 python -m unittest discover -s tests -v
```

The bootstrap has no third-party runtime dependencies. Dependency locking and frontend package setup will be added as dependencies are introduced. Keep the raw historical dataset outside the repository; configure the data path locally in the ingestion stage.

## Public repository hygiene
Do not commit raw archives, derived data, private research documents, credentials, logs, local paths or unpublished reference scripts. Review staged changes before committing. See [data policy](docs/DATA_POLICY.md).
