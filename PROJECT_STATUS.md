# Project status

Stage 0 and Stage 1A inspection foundation verified; research-grade data acceptance remains open. Current branch engine/v12-reference. Primary objective: analysed market-state/event dataset, later strategy-specific execution datasets and strategy-performance prediction.

## Verified target
- Full-history 15m-only run at 2fdb28e: 133 backend and 26 frontend tests, production build, independent May regression and 672-record full-history prefix, API smoke check passed.
- Full range 2019-09-08 20:00 UTC through 2026-10-01 00:00 UTC: 247600 states, 2376 parser events, 19647 pivots. Run 11fed6f77d6db0ba956a3ef73285431943f8e690d2c2d2d8e5072c906bd8e48e.
- Screenshot confirms 15m SMC overlays at dataset end, 3000 loaded candles. 15m Pine parity unverified, 197 disputed minutes; no model approval.

## Current implementation
- Combined 15m + 4h Goal 1 candidate controller, hybrid and CHoCH-only, completed 4h checks and reference Failed CHoCH restoration separately labelled. Full-history typed state and separate 4h ledger export and causal projection; previous artifacts unchanged. See docs/PRIMARY_GOAL1.md.
- 12 added backend and 2 added frontend tests, new real-data smoke script. Not executed in current environment. Target expected 145 backend/28 frontend. No actual 4h counts yet.
- Next: target verify, compare Pine events/state, improve algorithm and lifecycle/provenance policies. No Goal 2, strategies or ML until separately specified and engine/dataset accepted.
