# Architecture

Current implementation as of 2026-12-07. See [master tracker](../RESEARCH_TRACKER.md) for acceptance gates and later proposed stages.

## Implemented boundaries

- backend/src/research_poc/core: exact candle domain contracts, independent of framework.
- market_data: source adapters, audit, versioned aggregation, validation, source-quality/checkpoint.
- storage: monthly Parquet, manifests, history queries and configured inspection.
- engine: contracts, coordinator, diagnostic runs, independent 15M candidate and combined Primary Goal 1, typed exports, audits, comparison and visual projection. Registry foundation, not finalized general plugin interface.
- api: loopback FastAPI candle/developing/engine transport and explicit local run management. No generic shell/filesystem operations. Build/select guarded and separate from normal read requests.
- frontend: React/TypeScript/Lightweight Charts presentation. Exact values transported as strings where needed; plotting conversion only. No authoritative market-structure calculation in browser.

## Actual locked stack

Python 3.12.16/uv, Polars 1.35.2, FastAPI 0.128.2, Uvicorn 0.48.0, httpx 0.28.1 for dev verification; unittest. Node 24.23.0, React 19.3.1, TypeScript 5.9.3, Vite 8.4.1, Lightweight Charts 5.2.1, Node test runner. Initial planned DuckDB/SQLite, Tailwind/shadcn, Zustand, pytest/Hypothesis, Vitest/Playwright and other libraries were not introduced simply for their own sake. Evaluate later only as needed; current implementation uses locked actual dependencies.

## Data flow

Raw immutable Binance sources -> canonical 1M -> versioned derived timeframes -> chronological 15M + completed 4H coordinator -> fingerprinted engine states/events/pivots/Primary events -> separate visual projection -> as-of API -> chart/replay/inspector.

Analysis and presentation are independent. Chart switching, zoom and display filters cannot reset engine state. Replay commits a coherent validated frame, retains only safe earlier cutoff during forward load, rejects future frames on rewind. Developing display candles use only completed 1M prefix; engine consumes completed decision slots. Full-history and fixed-anchor profiles remain separate.

## Future data flow (not implemented)

Accepted market data + accepted versioned SMC/extraction engine -> approved market-state feature projection -> independent strategy decision and causal execution simulator -> separate trade outcome ledgers -> decision-time sequences/query features + future outcome targets + chronological split manifests -> ML experiments. See tracker stages 4–9. No strategy or model contract finalized here.

## Scientific requirements

Exact source geometry, explicit occurrence/qualification/availability, chronological ordering, immutable confirmed events, deterministic identities, prefix invariance, no future-dependent inputs, separate features/outcomes and quality/provenance metadata. Gate source acceptance, reference acceptance and final dataset acceptance separately. Preserve original Pine until reference acceptance; improvements in separately versioned experimental engines only.

## Storage and publication

External dataset root holds raw, processed canonical/derived and reports/smc_history, smc_primary and smc_visuals artifacts. Ignored local config selects explicit fingerprints. Whole-run recomputation for new identities; no persisted resumable engine checkpoint. Manifests include logical/physical hashes. Public Git contains implementation, small reference hashes/tests and documentation, not private data. No live execution/cloud/authentication in current scope.
