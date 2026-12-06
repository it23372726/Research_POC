# Stage 1A.3 historical source ingestion

> **Status update (2026-12-07):** Full source inventory and baseline audit reproduced on target; 196 supplied checksums and 3,714,122 observed rows. Subsequent targeted source review found unresolved disagreements, separately flagged; checksum integrity is not proof of source equivalence. [Current status](../PROJECT_STATUS.md) · [Master tracker](../RESEARCH_TRACKER.md). Original checkpoint details below are preserved, including historical pending/expected statements.

The source adapter is deliberately independent of Parquet, the API server and market engines. It reads one bounded source file at a time, verifies its bytes against the supplied checksum, validates each exact canonical row, and rejects malformed, unordered, duplicate or out-of-period rows before returning a verified source. The audit consumes sources in chronological order, accounts for missing timestamp ranges across source boundaries, and never fills gaps.

## Dataset layout (relative to a caller-supplied dataset root)

- raw/klines/1m/BTCUSDT-1m-YYYY-MM.zip and .CHECKSUM
- raw/api_recovery/klines/1m/BTCUSDT-1m-YYYY-MM-DD.json and .sha256

Expected inventory is intentionally fixed for this research acquisition: 115 daily API responses (2019-09-08 17:57 UTC through year-end), then 81 monthly archives (2020-01 through 2026-09). Extra matching source files and missing required files or sidecars are rejected. New instruments and periods require an explicit later acquisition contract. The ZIP member must be the corresponding CSV; no archive is extracted to the raw tree. CSV headers must match the observed Binance header exactly, or the first row must be valid headerless data. Numeric fields are parsed exactly by the schema v1 contract; the original ignore field is retained only in raw bytes.

The size limit is 32 MiB for source payloads and uncompressed CSV, 4 KiB for sidecars. This exceeds observed files; if a future source exceeds it, review the limit rather than silently dropping rows.

## Run locally

From backend/ with the repository's Python pin:

```sh
uv run --no-project --python 3.12.16 python -m unittest discover -s tests -v
PYTHONPATH=src uv run --no-project --python 3.12.16 python -m research_poc.market_data.audit --dataset-root "$DATASET_ROOT" > "$DATASET_ROOT/source_audit.json"
```

Set DATASET_ROOT to your local dataset directory first. The JSON report includes relative paths, source and sidecar hashes, checksum authority, period boundaries, observed counts and first/last timestamps, aggregate formats, gap ranges and baseline match. Exit 0 means the baseline count and exact known gap match; malformed input or unexpected coverage exits nonzero. The report is a validation record, not yet the versioned canonical Parquet manifest or logical fingerprint.

## Evidence (2026-12-04)

Isolated Linux Python 3.13.5: 23 unit tests passed. Full uploaded source audit exit 0, 196 sources, 3,714,122 observed rows, 3,714,123 expected rows, 712 zero-volume rows. Only gap: [1567969200000, 1567969260000) UTC milliseconds. All accompanying checksums matched. This confirms parsing and coverage, not independent authentication of sidecars or comparison against a second market feed.

Target macOS run pending for this increment. No raw files were changed. The audit is single-instrument and fixed-period; no general data-provider API, canonical persistence, aggregation or engine behavior is implemented yet.
