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
- Added read-only primary_audit CLI and four tests to inspect the already selected run without changing engine identity or rebuilding. Checks partition integrity, state grid, event ledger consistency, prior volatility, pre-final Weak, final-wick origin, surviving eligible targets, provenance, first events and long phase/cycle episodes. Audit passed on target; no Pine parity claim.
- Next: complete the POC for faithful V12.1.3 reference comparison. No algorithm improvements, lifecycle redesign, parameter optimization, Goal 2, strategy or ML implementation in this phase. See docs/REFERENCE_PARITY_POLICY.md.

## Primary audit target result
1542457: 4/4 audit tests passed, 296 partitions verified, no findings. Pullback 183330/247600 rows (74.04%), candidate 49275 (19.90%), longest confirmed pullback 96.19 days, first BOS after 181.83 days. Restored protection 12224 rows. These are observations, not algorithm acceptance. Added read-only mode_comparison CLI with five tests, exact persisted selected trace replay, both existing modes, cycle and wait-gate attribution. Comparison passed on target; do not optimize event counts or change the reference algorithm. No strategy/ML development.

## Reference parity checkpoint and explicit scope decision (2026-12-06)
20c64d9: all 5 comparison tests passed. Selected hybrid reproduced all 247600 persisted traces exactly. Both modes have identical internal structural hash 0a59edd7c4a6c3b37ce753140d55f3dc73c914d88c240a03946413e4818fe3c7. CHoCH-only produced 45 BOS, 24 CHoCH, 5 Failed CHoCH; hybrid 42/20/3. 54 exact matching events, 11 shared boundaries with different event payloads, 9 CHoCH-only event boundaries. Same initial BOS delay in both. This proves deterministic candidate replay, not Pine equivalence. No preference inferred from counts.

User explicitly directs preservation of V12.1.3 algorithm semantics until the POC is complete and they have visually compared it with the original Pine in TradingView. Only faithful port corrections and necessary infrastructure/POC adaptations are allowed. Preserve questionable reference behavior and document it for later, not fix it now. Full-history initialization is a distinct profile; matched-anchor parity must precede interpretation of differences. Prior suggestions of algorithm improvements are deferred. See the controlling policy in docs/REFERENCE_PARITY_POLICY.md. Reference parity and research acceptance remain false.

## Fixed-anchor comparison workspace
Original Pine hash and input/rendering sections reopened; calculation defaults match candidate settings (tick external, provisional). Separate fixed-anchor pointer/selector, CLI settings, read-only settings and source identity in inspector, first-event comparison cases, corrected 4h historical line-origin projection and event styling. Existing algorithm/export code and full-history selection untouched. Target verification pending (157 backend, 30 frontend expected), then first controlled visual comparison possible. Remaining reference rendering and source-code parity review recorded in docs/PARITY_WORKSPACE.md; no claim of complete POC or algorithm parity. No strategy/ML development.

## Reference visual and run workspace
User reuploaded exact 2700-line V12.1.3 source (hash unchanged). Preliminary user 4H screenshots show consistent overlapping structure, not matched exact price/time verification; direct 15M limited by TradingView history. Implemented separate fingerprinted visual index, historical weak/strong/transition lines, confirmed swing labels, current candidate/developing labels, display-only start, dashboard and explicit local graphical settings/build/saved-run selection. Existing combined engine/export and data hashes unchanged. 10 new backend and two frontend tests, real visual/selection smoke script; target expected 167 backend / 32 frontend, not yet executed. See docs/REFERENCE_VISUAL_WORKSPACE.md for remaining renderer and port parity gaps. No algorithm optimization or training approval.

## Verified visual checkpoint and UI/UX increment
6b5ccc2 passed 167 backend/32 frontend tests, both visual indices and saved-run checks, production build. User requests TradingView-style appearance and interaction only. New frontend-only compact workspace skin, dark/light themes, grid, focus/reset, crosshair OHLC, tabbed inspector, event confirmation navigation and click-to-select replay start (selected open is cutoff). Four new helper tests pass in isolated Node; full target build/browser check pending (36 frontend tests expected). Backend, data/engine/export and existing fingerprints untouched. See docs/CHART_UX.md. Reference parity and research acceptance still pending; no improvements to SMC rules, strategies or ML.

## Smooth replay and chart navigation
User confirmed previous UI ran successfully; reported blinking/recentering and inability to pan while playing. Implemented atomic validated replay frames, incremental candle/volume updates, bounded retained history, follow/detach, edge loading during playback, resizable inspector, label collision avoidance and stable status layout. 12 new helper tests pass in isolated Node with exact staged blob identity; full target 48 frontend tests/build/browser checks pending. Backend and all engine/data/validator code unchanged. See docs/REPLAY_UX.md. No Pine parity or research acceptance claim.

## Workspace chrome and settings organization
User confirmed smooth replay worked. TradingView-inspired grouped toolbar/dropdowns, compact indicator status, bottom navigation, collapsible replay dock and separate chart/engine settings dialogs. Original calculations, replay frame/viewport implementations, request validators, run operations and dataset fingerprints preserved. Three new isolated layout helper tests passed, exact Git hashes verified; target 51 frontend tests and browser/build pending. See docs/WORKSPACE_LAYOUT.md. Reference parity/research acceptance pending.
