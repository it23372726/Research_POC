# Project status — 2026-12-07

Current branch: engine/v12-reference. UI implementation baseline bbffd49. This is a documentation checkpoint, not a change in runtime behavior. See [master tracker](RESEARCH_TRACKER.md) for the living roadmap and gates.

## Current decision

User confirmed the latest grouped toolbar/settings layout and earlier smooth replay behavior work. The screenshot shows the combined full-history engine with CHoCH-only mode on 1D display, structural labels and a paused 2026-06-26 00:00 UTC replay cutoff. This confirms interface operation, not exact reference parity or which artifact fingerprint is selected. Core UI scope is complete; further polish optional. Next work: reference validation, source acceptance, then separate approved algorithm improvements and dataset construction. No strategy or ML implementation yet.

## Verified data and artifact identities

| Artifact | Fingerprint / scope |
| --- | --- |
| Canonical 1M | 4d985c1c093ead39be100f0931196495ee2c1e33f426bceb086380c62ed0d265 |
| Derived V1 retained | 45815707afbb13a9f6dd9a957c02427b12d28c9b3e029d2c7d4f38ec35581bab |
| Derived V2 inspection | 8c713e899e1308bb3b58c9e1bcd665f1bceebaf9c6264c75039a41e8b203a511 |
| 15M-only full-history candidate | 11fed6f77d6db0ba956a3ef73285431943f8e690d2c2d2d8e5072c906bd8e48e |
| Combined full-history hybrid baseline | 0e04f764717993253c60abc788743999ea180d1401311b1cdee5df104dbe103e |
| Combined fixed-anchor baseline | 83a02e1b5862d654b0d12bab1ed498856c51bd35134d437d81ec3082a6307a18 |

Identities above record previously verified runs; UI run selection is local and may change. No inference that current selection equals baseline. Source Pine SHA-256 d08854131eaa14ba186f309480414178f487975e4dd856c86f15ec6a7c06f817.

Raw coverage 3,714,122/3,714,123 observed minutes, 196 source files, one missing minute 2019-09-08 19:00 UTC. 85 canonical and 680 derived partitions verified, all 42 original and 41 direct reference samples matched V2 (overlap). 197 disputed minutes across five runs; 47 identical runs, zero failed requests. Inspection configuration written; pending_source_review. No unconditional research acceptance.

Combined full usable history 2019-09-08 20:00 UTC to 2026-10-01 00:00 UTC, 247600 states, 2376 internal events, 19647 pivots, 65 Primary events (42 BOS, 20 CHoCH, 3 Failed CHoCH). Fixed-anchor May 1 2024 through same end: 84768 states. Visual indices for original selected profiles: full 151 lines/87 pivot labels; fixed 68 lines/35 pivot labels. CHoCH-only comparison 45/24/5 events; internal structure identical. Full-history audit no findings, independent 672-state prefix and mode reproduction passed. These are candidate consistency checks, not Pine equivalence.

## Verification record

| Checkpoint | Evidence |
| --- | --- |
| 1cff88b | 97 backend tests, V2 build/reuse, 765 partition checks, reference samples, source review and config |
| 2fdb28e | 133 backend / 26 frontend, 15M full history and prefix |
| e81e9f7 | 145 backend / 28 frontend, combined export/prefix/API smoke/build |
| 1542457 / 20c64d9 | Primary audit and deterministic mode comparison passed |
| 282fa0d | 157 backend / 30 frontend, fixed-anchor build and event cutoff checks |
| 6b5ccc2 | 167 backend / 32 frontend, visual indices, causal projection, run selection and production build |
| 2b0acb2 | 36 frontend expected; user reported successful run |
| 0a68ad2 | 48 frontend expected; user confirmed smooth replay worked |
| bbffd49 | 51 frontend expected; user confirmed latest layout works; screenshot supplied |

Last captured complete backend suite was 167; later changes are frontend-only. Latest raw 51-test transcript not independently inspected; no new test run in this documentation checkpoint.

## Open gates and known limitations

- Reference parity remains false: exact matched-anchor 15M comparison limited by historical access, preliminary 4H visual agreement only; feed/initialization/tick/mode equality and exact price/time/state checks outstanding. Original Pine input and state-machine mapping must be verified before any improvement.
- Source quality acceptance remains false; source disagreement propagation, startup/gap/inactive policy and provisional 0.10 USDT tick need explicit review.
- Visual projection reconstructs post-decision states, not every same-slot Pine drawing operation. Coarse projection, label suppression and exact dashboard outcome text remain limitations. Inspect exact provenance in artifacts.
- No resumable persisted engine checkpoints, universal registry finalization, final feature schema or released ML dataset. Existing whole-run export works.
- Goal 2, further extraction modules, algorithm optimization, strategy simulation, funding policy, trade datasets and ML remain deferred pending respective specification and approval.
- No private raw data, source or detailed research documents published.

## Historical implementation log (preserved)

The following records describe their original checkpoint; old pending/expected statements are superseded by the current status above.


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

## Experimental SMC structure checkpoint
User authorized new Python swing research separately from V12.1.3, prioritizing established SMC terminology and price relationships over fixed magnitude thresholds. Branch experiment/smc-structure: geometric three-candle hierarchy and separate close-confirmed variant, 13 isolated tests passed, local visual comparison report. Reference baseline retained, parity and source acceptance still open. See docs/SMC_SWING_STUDY.md. Mac real-data and browser verification pending. No BOS/CHoCH, protection, extraction, strategies or training in this experiment yet.

## Experimental swing checkpoint 2
User identified consecutive same-side geometric pivots. Added independent alternating anchor-wick pullback detector, immutable finalized H/L, exact HH/HL/LH/LL classification and v2 local comparison report with developing endpoint and gap-aware connected legs. 10 isolated tests passed, exact blobs checked. Original hierarchy and V12.1.3 retained. Visual acceptance, outside-bar policy and Internal/Swing scale mapping open; no BOS/CHoCH or protection yet. See docs/SMC_SWING_STUDY.md.

## Experimental swing checkpoint 3
Separate exact extreme from previous-candle reversal evidence, wick and close variants; retain prior candidates. Full independent raw reconstruction and audit (3,714,122 minutes; 247,609 15M and 15,476 4H buckets) passed event-integrity invariants. July 2021 empty region resolved in both new variants; event-frequency trade-off and outside ambiguity remain. Added repeatable swing_audit CLI and visual study v3. 14 new isolated tests and 10 prior pullback tests passed. Configured Mac suite and UI pending; no research acceptance. See docs/SMC_SWING_STUDY.md.

## Experimental swing checkpoint 4
User prefers previous-wick as base candidate, PC retained. Read-only full-history exact-match and minute first-crossing audit: 477 15M and 63 4H PC-only swings; 21,342 of 21,510 PW deferrals have distinct-minute first-crossing order, 168 same-minute. 12 isolated tests passed, full configured-store check pending. Proposed continuous Internal Structure with causal external range context; not implemented. See docs/SMC_INTERNAL_SWING_DESIGN.md.

## Experimental swing checkpoint 5
Checkpoint 4 Mac audit and all 216 tests passed. Added optional minute-informed PW for strictly separated traded-minute threshold crossings; ordinary, interleaved and ambiguous cases use baseline logic. Independent full-history candidate audit passed (105870 15M and 6653 4H finalized swings, 99.57%/99.17% baseline geometry retained). 12 new isolated tests passed. Visual study v4 optional flag; original PW remains default. No changes to existing engines or datasets. Configured Mac run, UI validation and candidate selection pending. See docs/SMC_INTERNAL_SWING_DESIGN.md.

## Experimental Internal Structure checkpoint 6
Checkpoint 5 passed 228 tests on Mac; user authorized structural comparison. Added separate shared-rule Internal Structure candidate with PW default and minute-PW alternative, strict parent-close BOS/CHoCH, frozen Weak and provenance-based Strong levels, causal re-establishment diagnostics, independent full-history audit and replay study. 12 new isolated tests passed (36 including existing review/minute tests). Full reconstructed history passed invariants; 15M PW 5362 BOS/2793 CHoCH, minute 5807/2990; 4H PW 415/198, minute 451/218. Transition and initialization semantics require review; target Mac full suite and visual acceptance pending. No external Swing Structure or training release. See docs/SMC_INTERNAL_STRUCTURE_V1.md.

## Experimental Internal Structure checkpoint 7
User rejected v1 visual coverage and repeated same-direction CHoCH labels. Reproduced 4H hidden opposite direction re-establishments. Added separate responsive internal pivot-break candidate (v2), strict preexisting references, no hidden bias flips, no Strong/Weak gating or promotion. 9 new and 45 total isolated review tests pass; full reconstructed-history audit passes. V2 has substantially more local events; semantic review and Mac validation pending. V1 and swing detectors preserved. See docs/SMC_INTERNAL_STRUCTURE_V2.md.

## External-first structure checkpoint 8
Mac checkpoint 7: 249 tests and exact responsive audit reproduction; user rejects v2 semantic output and changes order to external-first. Added independent Swing Structure candidate (PW default, optional minute-PW), close-confirmed corrective qualification, frozen Weak, provenance-based protection and explicit CHoCH transition. 8 isolated engine tests passed, exact tested blobs and chart JS checked. New full-history/configured audit and visual review pending. Previous Internal v1/v2 remain unaccepted comparison candidates. See docs/SMC_SWING_STRUCTURE_V1.md.

## External Swing Structure website checkpoint 9
User requests main POC full-history inspection. Added experimental PW/minute-PW engine selectors, read-only cached external index, 15M/4H overlays and causal state/event projection, original reports retained. Six new isolated projection tests and eight prior engine tests passed; API/frontend tests added, target suite and browser pending. No external semantic or dataset changes. See docs/SMC_SWING_WORKSPACE.md.

## Swing hierarchy qualification checkpoint 10
User rejects oversized external v1 scale on website. Added six independent selection-only hierarchy modes (geometric/PW/minute-PW × IT/LT) with causal rank promotion, alternating selected turns and existing website replay projection. Nine isolated core tests and targeted Jan–Mar 2026 geometric/PW diagnostic passed; new projection/frontend tests and full configured audit pending. External v1 and existing detectors/datasets unchanged. No new BOS/CHoCH or protection until scale accepted. See docs/SMC_SWING_HIERARCHY.md.

## Hierarchy external checkpoint 11
User visually approves hierarchy candidates for further investigation but identifies geometric IT missing tail. Mac checkpoint 10: 275/276 backend (gap fixture error), 56 frontend and build passed. Repaired fixture and selection lock with actual ordered unranked candle extreme fallback. 9 repaired hierarchy and 5 new external core tests pass in isolation; targeted Jan–Sep 2026 scan restores tail and checks new hierarchy-driven external breaks. Six new website modes, active protection and responsive qualified Weak supersession, original external v1 unchanged. Target full suite, MIPW/full history and visual acceptance pending. See docs/SMC_HIERARCHY_EXTERNAL.md.

## Concurrent structural cycles checkpoint 12
User rejects rank-only Weak supersession inside the active external range. New experimental PW/MIPW concurrent external/internal cycle candidate, immutable own boundaries, exact impulse and correction evidence, explicit reclaim and temporal ownership. Existing candidates retained. See docs/SMC_NESTED_CYCLES.md. Regression, configured full-history and browser acceptance remain to be verified. No research acceptance.

## Checkpoint 13 — Adaptive leg selection
Nested V1 rejected for oversized structures despite green suites. Added three independent adaptive PW selection-only modes, prior rolling median log-leg scale, separate chart overlays and audit. Full test and chart review pending. See docs/SMC_ADAPTIVE_LEGS.md.

## Checkpoint 14 — Adaptive SMC comparison
Checkpoint 13 passed full suites and configured audits; user prefers fine/medium visually, coarse remains comparison. Added separate adaptive SMC active progression candidates without altering selected paths, with explicit reference/protection breaks and retained context. Validation pending; see docs/SMC_ADAPTIVE_STRUCTURE.md.

## Checkpoint 15 — Adaptive SMC lifecycle V2
Fine preferred visually, V1 screenshot exposed reference reversal mutating primary phase/protection. V2 separate confirmed/provisional/active states, phase-owned target and invalidation, optional reference events. V1 and paths preserved; verification pending. See docs/SMC_ADAPTIVE_LIFECYCLE.md.

## Checkpoint 16 — Range-owned structure
Adaptive V2 rejected; preserve prior candidates but hide rejected experiments from normal selector. Add unchanged PW/MIPW Swing parents with range-owned child instances on both timeframes, 15M continuous, causal range ownership and containment diagnostics. V12.1.3 baseline retained; V12-specific child adapter deferred. See docs/SMC_RANGE_OWNED.md. Verification pending.
