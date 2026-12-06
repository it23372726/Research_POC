# Stage 1A.4 canonical storage

> **Status update (2026-12-07):** The complete 85-partition canonical dataset was built and verified reused on target; its identity is recorded in PROJECT_STATUS.md. The current inspection configuration selects V2 derived data separately. No source repairs or changes to canonical bytes. [Current status](../PROJECT_STATUS.md) · [Master tracker](../RESEARCH_TRACKER.md). Original checkpoint details below are preserved, including historical pending/expected statements.

The builder uses the source audit callback to consume already verified candles in order, accumulating at most one UTC calendar month of canonical records. Output is local, outside Git:

processed/canonical/1m/<dataset_fingerprint>/YYYY-MM.parquet
processed/canonical/1m/<dataset_fingerprint>/manifest.json

Expected: 85 partitions including four months assembled from API recovery, 3,714,122 rows and the known single missing minute. No gap filling. All 12 persisted columns are signed Int64 (including derived available_at_ms), using schema v1 scales. Polars 1.35.2 is pinned; Zstandard compression and 8192-row groups are the initial storage choices.

## Identity and publication

Logical partition hashes use ordered, big-endian signed int64 rows in the manifest's explicit column order. The dataset fingerprint hashes sorted compact UTF-8 JSON containing manifest version, encoding, column order, the entire source audit (including source and sidecar hashes and gaps) and logical partition descriptions. It excludes absolute paths, generation time, and physical Parquet encoding. Physical file sizes, hashes and Polars writer version are stored separately. Recompression does not by itself change logical identity.

Each partition is written to temporary staging and read back with exact schema and row-digest validation. Publication is a same-filesystem directory rename after baseline and total row checks. Existing matching identities are verified and reused, never overwritten. A corrupt existing dataset is rejected; no automatic deletion. Concurrent builds are not coordinated; a competing publish can fail and be retried. Atomic visibility is not a guarantee of crash durability; abrupt process termination may leave staging directories.

## Local verification

From backend/:

```sh
uv sync --locked --python 3.12.16
uv run --locked python -m unittest discover -s tests -v
PYTHONPATH=src uv run --locked python -m research_poc.storage.canonical --dataset-root "$DATASET_ROOT"
```

Run the final command twice: the fingerprint should be identical and the second run should report reused=true. It deliberately re-audits and stages the raw dataset before checking the existing version. Use the committed uv.lock, which was reviewed for the intended public dependency sources.

## Evidence and outstanding checks

Stage 1A.3 verified on target Mac: 23 tests and full source audit match the baseline. Stage 1A.4 isolated Linux Python 3.13.5: 29 tests passed, one actual Parquet test skipped (PyPI DNS unavailable). The six transaction/fingerprint tests use a synthetic codec and synthetic fixtures, not real Parquet. Target Mac subsequently passed all 30 tests, built 85 partitions with 3,714,122 rows, and verified reuse with identical fingerprint. The reviewed user-generated uv.lock is now committed. No aggregation, query service or engine yet.
