# V12.1.3 Primary Goal 1 candidate integration

> **Status update (2026-12-07):** Combined full-history target verified at e81e9f7: 145 backend, 28 frontend, 247600 states and 65 Primary events for the recorded hybrid baseline, prefix and API smoke passed. Subsequent fixed-anchor, visual and run-manager work operational; reference parity and source acceptance remain open. [Current status](../PROJECT_STATUS.md) · [Master tracker](../RESEARCH_TRACKER.md). Original checkpoint details below are preserved, including historical pending/expected statements.

The verified 15m-only checkpoint at 2fdb28e generated 247600 states, 2376 parser events (1307 BOS, 539 CHoCH, 172 Failed CHoCH, 265 bootstrap, 93 priming reset), 19647 pivots, 17 warmup rows. Run fingerprint 11fed6f77d6db0ba956a3ef73285431943f8e690d2c2d2d8e5072c906bd8e48e. Prefix 672 rows matched; 133 backend and 26 frontend tests and build passed on Mac. Screenshot shows dataset-end overlays and 3000 loaded candles. Preserve this artifact and code for comparison.

## Port boundary
Original Pine SMC_Research_Engine_v12_1_3.pine, lines 1580–2451, 2494–2580, scales 604–653, parameter defaults 141–148, was inspected. New primary4.py is a symmetric candidate port, not a claim of Pine parity. Default hybrid (as source); alternative CHoCH-only available. Seed only genuine internal BOS with opposite BOS-proven Strong. Freeze priming until completed 4h invalidation. Hybrid candidate depth 0.15, confirmation depth 0.30, prior vol4/noise, mandatory opposite 15m CHoCH, sequential evidence and progress or BOS support. CHoCH-only immediately qualifies on opposite CHoCH. Recovery candidate is optional, failure returns to active pullback; matching failed counter CHoCH revokes live unconfirmed pullback. Shared evidence resets propagate to following internal processing; combined traces distinguish pre-external evidence and post-external shared evidence.

Exactly 16 unique completed 15m slots per completed 4h, pre-final-slot Weak snapshot, prior 4h volatility, current pullback geometry including final 15m wick. CHoCH then failed-transition reclaim then first eligible BOS priority. The 4h parser is independent of display timeframe. No recovery CHoCH requirement for BOS. Existing 15m candidate remains unchanged. Reference behavior after Failed CHoCH restores transition extreme as protection: explicitly tag failed_choch_reclaim, never bos_strong. Preserve reference next-impulse close fallback as close_seed with no claimed source minute. Keep known snapshot revision/lifecycle issue (match live target identity, not revision equality); do not silently correct Pine. More detailed parity and corrected-engine experiments still required. Source code itself not added to public repository. No Goal 2.

## Combined output
Separate immutable run under reports/smc_primary/<fingerprint>. Existing smc_history and May artifacts remain valid. states includes prior internal columns plus Primary readiness, direction, leg, phase, cycle, revision, qualified Weak, protected, priming and transition reclaim price/time/provenance/geometry, developing and candidate geometry prices, and shared evidence. Detailed JSON trace preserves additional state. events is internal 15m event ledger; primary_events is separate 4h event ledger (both may confirm on same boundary); pivots retains raw internal pivots. UTC availability-month partitions with exact row/physical hashes, roundtrip verification, prefix replay, distinct mode and initialization identity. Export currently duplicates storage machinery from 15m exporter to isolate previously verified run identity; refactor only after both variants are verified. No persisted resumable engine checkpoints. No strategy/ML fields. Source-quality review, Pine comparison and model-data acceptance unresolved.

## Verification
New code includes 10 Primary controller tests, 2 combined export tests and 2 frontend transport tests. These tests, full build, real-data execution and browser integration have NOT been run in the current environment (Polars absent and package/GitHub download DNS inaccessible). Expected target totals 145 backend and 28 frontend tests. No actual 4h event counts known until target execution. Run from root on engine/v12-reference:
```sh
bash scripts/verify-primary-workspace.sh
bash scripts/dev.sh
```
The default combined selector shows independent 15m/4h events and qualified active levels; inspector displays context phase/cycle and provenance. Select the existing 15m full-history option for baseline comparison. Exact source bar/minute and availability in inspector; chart time projection remains approximate for coarser display TFs. Candidate/developing Primary geometry is stored but not yet separately overlaid. Alternative mode:
```sh
cd backend
PYTHONPATH=src uv run --locked python -m research_poc.engine.primary_export --tick-units 10 --mode choch_only
```
Use --profile pine_reference for fixed May 2024 anchor. Re-select hybrid by running same command with --mode hybrid. All run variants coexist. Tick .10 USDT provisional. No new dependencies, dataset regeneration or changes to raw data.
