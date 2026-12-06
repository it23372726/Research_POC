# Project status

Stage 0 and Stage 1A inspection foundation verified; research-grade data acceptance remains open. Current branch engine/v12-reference. Primary objective: analysed market-state/event dataset, later strategy-specific execution datasets and strategy-performance prediction.

## Verified target
- Full-history 15m-only run at 2fdb28e: 133 backend and 26 frontend tests, production build, independent May regression and 672-record full-history prefix, API smoke check passed.
- Full range 2019-09-08 20:00 UTC through 2026-10-01 00:00 UTC: 247600 states, 2376 parser events, 19647 pivots. Run 11fed6f77d6db0ba956a3ef73285431943f8e690d2c2d2d8e5072c906bd8e48e.
- Screenshot confirms 15m SMC overlays at dataset end, 3000 loaded candles. 15m Pine parity unverified, 197 disputed minutes; no model approval.

## Verified combined target
- e81e9f7: 145 backend tests, 28 frontend tests, build (339 ms), full-history export and 672-state prefix check passed. All three first-event boundary smoke checks passed. Screenshot shows 4h overlays at dataset end.
- Run 0e04f764717993253c60abc788743999ea180d1401311b1cdee5df104dbe103e: 247600 states, 2376 internal parser events, 19647 pivots, 65 Primary events (42 BOS, 20 CHoCH, 3 Failed CHoCH). First Primary BOS 2020-03-08 16:00 UTC, 181.83 days after initialization. This count/delay is an investigation target, not proof of error.

## Current implementation
- Combined 15m + 4h Goal 1 candidate controller, hybrid and CHoCH-only, completed 4h checks and reference Failed CHoCH restoration separately labelled. Full-history typed state and separate 4h ledger export and causal projection; previous artifacts unchanged. See docs/PRIMARY_GOAL1.md.
- Added read-only primary_audit CLI and four tests to inspect the already selected run without changing engine identity or rebuilding. Checks partition integrity, state grid, event ledger consistency, prior volatility, pre-final Weak, final-wick origin, surviving eligible targets, provenance, first events and long phase/cycle episodes. New audit not yet executed on target; no Pine parity claim.
- Next: target verify, compare Pine events/state, improve algorithm and lifecycle/provenance policies. No Goal 2, strategies or ML until separately specified and engine/dataset accepted.

## Primary audit target result
1542457: 4/4 audit tests passed, 296 partitions verified, no findings. Pullback 183330/247600 rows (74.04%), candidate 49275 (19.90%), longest confirmed pullback 96.19 days, first BOS after 181.83 days. Restored protection 12224 rows. These are observations, not algorithm acceptance. Added read-only mode_comparison CLI with five tests, exact persisted selected trace replay, both existing modes, cycle and wait-gate attribution. New comparison not yet executed; do not optimize event counts or modify engine before reviewing evidence. No strategy/ML development.
