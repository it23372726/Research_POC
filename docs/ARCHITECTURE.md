# Architecture

## Boundaries
- `backend/src/research_poc/core`: domain contracts; no framework or storage imports.
- `market_data`: source adapters, canonical validation, UTC aggregation.
- `storage`: Parquet/DuckDB and SQLite adapters; not engine semantics.
- `engines`: independent, replaceable chronological implementations (Stage 1C onward).
- `services`: orchestration, query and run services.
- `api`: FastAPI transport, not computation.
- `frontend`: presentation; never recomputes authoritative market structure.

Only implemented directories will be added. Domain dependencies point inward. Both charts and engines consume the same canonical data. Engine computation must be independent of display timeframe, scrolling and frontend availability.

## Approved stack
Python 3.12/uv, FastAPI/Pydantic, Polars/NumPy, Parquet/DuckDB, SQLite, React/TypeScript/Vite/Lightweight Charts, Tailwind/shadcn/ui, Zustand, pytest/Hypothesis, Vitest/Playwright. Introduce and lock dependencies only when needed.

## Roadmap
1A data foundation; 1B chart; 1C engine contracts and synthetic engines; Stage 2 reference port; Stage 3 validation and corrections. V12.1.3 is a reference, not correctness authority. Goal 2 and other extraction modules require separate specification approval. No trading, ML, cloud, authentication or live execution in Stage 1A.

## Scientific requirements
Chronological completed-candle processing; explicit availability timestamps; exact source wick geometry; deterministic initialization, versioned configurations and provenance; immutable confirmed events; prefix invariance; no future-dependent inputs; separate research features and labels. Detailed engine rules are deferred.
