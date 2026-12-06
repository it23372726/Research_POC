# Combined candidate audit

> **Status update (2026-12-07):** The target audit passed all four dedicated tests, verified 296 partitions and found no internal consistency findings for the recorded hybrid baseline. This is not external Pine parity or research acceptance. [Current status](../PROJECT_STATUS.md) · [Master tracker](../RESEARCH_TRACKER.md). Original checkpoint details below are preserved, including historical pending/expected statements.

Target e81e9f7 passed 145 backend/28 frontend tests, build and real full-history smoke. 65 Primary events over 247600 decision slots; first BOS March 8 2020 16:00 UTC, 181.83 days after initialization. Frequency alone is not a correctness criterion. Exact Pine source reopened: lines 2417–2447 require first eligible completed 4h close, pre-final Weak and post-final pullback wick; 2494–2505 require prior volatility. Audit examines these properties from persisted traces. It cannot establish full Pine parity or detect all invalid/missing pullback qualifications. It does not change the engine, its artifact fingerprint or active selection.

From repository root, fetch/fast-forward then:
```sh
cd backend
uv run --locked python -m unittest discover -s tests -p test_primary_audit.py -v
PYTHONPATH=src uv run --locked python -m research_poc.engine.primary_audit
```
This verifies existing partitions and returns an audit report, annual counts, time in phases, longest episodes, provenance and first-event dates. Nonzero exit if findings. No new dependencies or full-history recalculation. Four new tests and actual audit pending target execution. Findings are diagnostic; investigate before correcting algorithm. Reference parity remains pending and source quality unresolved. Some older private specification attachments may require reupload. No strategies or ML.
