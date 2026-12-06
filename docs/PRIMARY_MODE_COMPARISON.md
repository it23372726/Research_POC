# Controlled Primary mode comparison

> **Status update (2026-12-07):** The target comparison passed five tests, reproduced selected hybrid traces exactly, and verified identical internal structure across both modes. Hybrid counts 42/20/3 and CHoCH-only 45/24/5 are diagnostics, not tuning objectives. [Current status](../PROJECT_STATUS.md) · [Master tracker](../RESEARCH_TRACKER.md). Original checkpoint details below are preserved, including historical pending/expected statements.

The verified combined audit has zero findings, 296 checked partitions and 4/4 audit tests. The hybrid run spent 183330/247600 states in active pullback and 49275 in candidate. First confirmed BOS was 181.83 days after initialization. Longest confirmed pullback 96.1875 days. This is not proof of a bug.

Exact Pine source (SHA-256 d08854131eaa14ba186f309480414178f487975e4dd856c86f15ec6a7c06f817) checked at lines 1933–2067 (candidate creation, cancellation and confirmation), 2069–2158 (active pullback/recovery), 2333–2447 (4h event priority). Hybrid confirmation requires a structural CHoCH anchor, macro depth, directional evidence and progress or BOS support. CHoCH-only qualifies immediately on opposite CHoCH. Long active pullbacks can persist while no eligible close-break or matching invalidation occurs.

Run mode_comparison on the same frozen data and initialization as the currently selected combined artifact. It executes both existing modes without modifying their code, parameters other than hybrid flag, selected artifact or dataset. The selected-mode replay must exactly match every persisted state trace, and partition hashes are verified. Compare state disagreement, event boundary overlap, annual events, phase/cycle durations and priming resets. Internal structure hashes omit evidence but include pivots, events and state/level provenance. Evidence may differ between modes without structural changes. Hybrid candidate-wait attribution uses pre-external evidence and final candidate geometry on surviving candidate bars; creation bars are separately labelled, and overlapping failed gates are counted both individually and in combinations. The audit does not explain every historical transition or establish Pine parity.

From root after update:
```sh
cd backend
uv run --locked python -m unittest discover -s tests -p test_mode_comparison.py -v
PYTHONPATH=src uv run --locked python -m research_poc.engine.mode_comparison
```
All five tests and the full comparison passed on target. The selected hybrid trace exactly matched all 247600 persisted rows. Hybrid 42 BOS/20 CHoCH/3 Failed CHoCH; CHoCH-only 45/24/5; identical internal structural hashes. 54 exact event matches, 11 same-boundary different events, nine CHoCH-only boundaries. Both modes have the same first BOS delay. These are regression observations, not a reason to change mode or rules. Both modes remain unvalidated candidates. User requires faithful V12.1.3 behavior and a complete POC for visual TradingView comparison before any algorithm improvements. See [reference parity policy](REFERENCE_PARITY_POLICY.md). No strategies or ML yet.
