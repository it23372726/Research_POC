# Research master tracker: POC to datasets

**Status as of 2026-12-07 · implementation branch engine/v12-reference · UI baseline bbffd49**

This is the living roadmap. [PROJECT_STATUS.md](PROJECT_STATUS.md) records current evidence and known limitations; [CHANGELOG.md](CHANGELOG.md) and the individual design notes retain implementation history. A checked task means its stated scope is completed, not that every dependent scientific claim is validated.

## Objective and boundaries

The POC is a local chart, replay and research debugging environment. The end product of the data pipeline is versioned analysed market states/events, followed by strategy-specific executed trade records and causal ML-ready features and outcome labels. Research concerns strategy-performance prediction and generalization/transfer across heterogeneous strategies, not predicting BTC direction as the primary target. No live trading, order submission or manual drawing development. Detailed unpublished strategy and model specifications remain private and require separate approval before implementation.

User direction: preserve the original V12.1.3 behavior until reference acceptance; necessary port-fidelity corrections are allowed, but algorithm improvements and additional extraction rules must be separate versions after approval. See [reference policy](docs/REFERENCE_PARITY_POLICY.md). All existing candidate artifacts remain immutable. Data-source acceptance and reference parity are separate gates.

## Status at a glance

| Stage | Status | Deliverable / acceptance |
| --- | --- | --- |
| 0 | Complete | Research scope, repository and local environment |
| 1A | Operational; quality gate open | Verified historical candle store, V2 aggregation, source evidence |
| 1B | User-checked for current scope | Chart, navigation, replay, inspection and settings |
| 1C | Operational foundation | Independent contracts/coordinator, diagnostic runs, artifact transport |
| 2 | Operational reference candidate | 15M + 4H Goal 1, full-history and fixed-anchor exports |
| 3 | In progress | Exact reference comparison, POC acceptance and source/gap policy |
| 4 | Deferred | Separately approved SMC improvements, Goal 2 and other extraction modules |
| 5 | Candidate exists; final pending | Accepted analysed market dataset and feature contracts |
| 6 | Not started | Strategy specifications, independent execution simulator |
| 7 | Not started | Per-strategy trade datasets and validation |
| 8 | Not started | ML-ready sequences, labels, chronological splits and dataset release |
| 9 | Later / outside current dataset scope | Baselines, selective-transfer experiments, evaluation and final demonstration |

Stages 4–9 are a proposed ordering of future work, not authorization to implement unapproved algorithms or strategy details. Stage 3 source review and parity can proceed independently; both must close before promoting a research dataset.

## 0. Setup and reproducibility — complete

- [x] Establish local-first architecture and private data/public code boundary.
- [x] Pin Python 3.12.16, Node 24.23.0 and commit reviewed Python/npm lockfiles.
- [x] Bootstrap repository, tests, docs and feature branches.
- [x] Maintain raw and generated data outside Git; ignore machine-local configuration.
- [x] Preserve implementation checkpoints and independent artifact identities.
- [ ] At final POC acceptance, tag a reproducible baseline and decide integration into main through review; do not merge or publish private research material automatically.

## 1A. Market data — operational; research acceptance pending

### Completed
- [x] Binance USD-M BTCUSDT perpetual 1M UTC data, first observed 2019-09-08 17:57 through 2026-09-30 23:59.
- [x] Recover missing 2019 archive period with 115 daily REST JSON files; ingest 81 monthly archives January 2020–September 2026.
- [x] Verify 196 supplied source checksums, source inventory, CSV/JSON schemas, chronological order, duplicate handling, time alignment, OHLC/activity and exact precision.
- [x] Account for 3,714,122 observed of 3,714,123 expected minutes; preserve missing 2019-09-08 19:00 UTC without synthesis.
- [x] Exact scaled int64 canonical candles, 85 monthly Parquet partitions, logical/physical hashes and verified reuse.
- [x] Generate 5M, 15M, 30M, 1H, 2H, 4H, 1D, 1W derived candles, 680 partitions. Preserve wick-source minute and completeness/closed flags.
- [x] Version 2 trade-aware OHLC: ignore carried zero-trade geometry when a bucket contains trades; retain V1 and raw data unchanged. Monday UTC weekly convention checked by sampled references.
- [x] Verify all 765 canonical+V2 partitions, 42/42 reference candles and 41/41 direct-reference group samples (sets overlap, not 83 independent samples).
- [x] Bounded historical query, exact cutoff, bidirectional pagination, incomplete opt-in and real-data benchmarks.
- [x] Review all 52 zero-trade runs; 47 identical, five differing, zero request failures; preserve 197 disputed minutes, known broad windows and retrospective quality flags.
- [x] Persist inspection configuration only after geometry checks pass.

### Remaining (gate D: accepted source policy)
- [ ] Review detailed local checkpoint evidence and competing archive/REST reconstructions; reproduce discrepant windows independently where possible.
- [ ] Specify an explicit source precedence or exclusion/sensitivity policy. No silent corrections, gap filling or retrospective quality flags as historical features.
- [ ] Decide handling of missing/incomplete/inactive candles, startup history, reset/continuity and warmup. Disagreement effects can propagate through subsequent SMC states; simply deleting disputed bars is not sufficient.
- [ ] Verify instrument metadata/tick assumption, historical precision, and source versus TradingView candle differences; record scope of checks.
- [ ] If a new source policy changes data, produce a new immutable dataset identity and repeat validation; otherwise document the approved retained baseline and limitations.
- [ ] Record explicit research-data acceptance decision and sensitivity plan. Current status is pending_source_review, not training approved.

Evidence and contracts: [data policy](docs/DATA_POLICY.md), [source ingestion](docs/SOURCE_INGESTION.md), [candle schema](docs/CANDLE_SCHEMA.md), [canonical storage](docs/CANONICAL_STORAGE.md), [aggregation](docs/TIMEFRAME_AGGREGATION.md), [queries](docs/HISTORICAL_QUERIES.md), [validation](docs/VALIDATION.md), [checkpoint](docs/STAGE1A_CHECKPOINT.md).

## 1B. Chart and replay POC — complete for current UI scope

- [x] Local FastAPI + React/TypeScript/Lightweight Charts, nine display timeframes, OHLC/volume, UTC and exact candle inspector.
- [x] Bounded bidirectional history loading, pan/zoom, chart reset, crosshair readout, appearance and density settings.
- [x] Independent replay clock (1M, 15M, 4H steps), play/pause, 1x/2x/4x speeds, UTC jump, select bar, reference/engine/data-end shortcuts and keyboard navigation.
- [x] Causal developing display candles reconstructed from available completed 1M observations; never engine input.
- [x] Coherent validated replay frames, incremental candle/volume updates, bounded retained history and follow/detach; no future frame retained when rewinding.
- [x] Independent engine layers, event confirmation navigation, tabbed/resizable inspector, active/historical structural lines and label collision handling.
- [x] Dark/light themes, chart focus, grouped toolbar/dropdowns, categorized chart settings, separate engine settings, collapsible replay dock.
- [x] User confirms latest workspace and prior smooth replay work correctly. Latest screenshot shows daily display with combined full-history CHoCH-only selection and paused 2026-06-26 00:00 UTC cutoff; not an exact algorithm comparison.
- [x] Manual drawing UI removed from active workspace by user choice.
- [ ] Retain final regression checklist and capture exact latest full suite/build transcript when packaging baseline. 51 frontend tests expected at latest UI checkpoint; latest user acceptance is reported, not a separately inspected raw 51-test log.
- [ ] Optional later usability only: further pixel polish, browser automation, additional accessibility/performance testing as needed; no new charting scope required before reference validation.

Evidence: [chart workspace](docs/CHART_WORKSPACE.md), [engine foundation](docs/ENGINE_FOUNDATION.md), [chart UX](docs/CHART_UX.md), [replay UX](docs/REPLAY_UX.md), [workspace layout](docs/WORKSPACE_LAYOUT.md).

## 1C. Engine infrastructure — operational foundation

- [x] Independent domain contracts, chronological decision batches, 15M/4H coordinator and two explicitly non-SMC diagnostic engines.
- [x] Separate event, level, snapshot and provenance contracts; chart consumes precomputed artifacts, not authoritative browser calculations.
- [x] Versioned run identities, immutable artifact storage, schema/physical/logical validation and as-of API.
- [x] Engine selector, settings, compatible saved-run inventory and explicit local build/selection with atomic pointer changes on success.
- [x] Visual projection separate from structural calculations; display timeframe and display-start do not reset engine.
- [ ] Before further engine variants, formalize stable extensibility/versioning contract and regression suite as needed. Persistent resumable engine checkpoints and general registry refinements are not currently implemented; whole run rebuild is acceptable for now.

## 2. V12.1.3 candidate — operational, reference parity not certified

- [x] Record exact original 2700-line Pine source SHA-256 without publishing private source.
- [x] Port candidate 15M adaptive DC, evidence, volatility, swing qualification, bootstrap/priming, BOS, CHoCH and Failed CHoCH.
- [x] Port candidate 4H Goal 1 with hybrid and CHoCH-only pullback modes, completed 4H event scheduling, pre-final-slot Weak identity and provenance.
- [x] Preserve reference Failed CHoCH restoration and close-seed fallback behavior, rather than optimize it.
- [x] Generate 15M-only and combined full-history candidate artifacts; separate May 2024 fixed-anchor profile for comparison.
- [x] Export typed monthly state, internal event, raw pivot and separate Primary event ledgers; exact geometry/availability/qualification fields, forensic traces and manifest.
- [x] Verify independent prefix replay (672 decision rows), selected combined mode trace equality, state/event integrity audit and mode comparison.
- [x] Render confirmed BOS/CHoCH/Failed CHoCH, Weak/Strong, HH/HL/LH/LL, transition and candidate/developing geometry; provide dashboard and exact inspector.
- [x] Original numeric settings and modes configurable; full-history and fixed-anchor pointers separate.
- [x] Preliminary overlapping 4H TradingView screenshot comparison appears consistent. Direct 15M comparison limited by TradingView history availability.
- [ ] Close gate R below before calling the port reference-equivalent.

Verified full-history default hybrid baseline: 247,600 states, 2,376 internal parser events (1,307 BOS, 539 CHoCH, 172 Failed CHoCH, 265 bootstrap, 93 priming reset), 19,647 raw pivots, 65 Primary events (42 BOS, 20 CHoCH, 3 Failed CHoCH). CHoCH-only comparison: 45/24/5 Primary events with identical internal trace hash. These counts characterize the candidate, not performance or correctness targets. Current local run selection can differ from this historical verified baseline.

Evidence: [15M](docs/REFERENCE15.md), [analysed dataset](docs/ANALYSED_DATASET.md), [Goal 1](docs/PRIMARY_GOAL1.md), [audit](docs/PRIMARY_AUDIT.md), [mode comparison](docs/PRIMARY_MODE_COMPARISON.md), [comparison workspace](docs/PARITY_WORKSPACE.md), [visuals/run manager](docs/REFERENCE_VISUAL_WORKSPACE.md).

## 3. Reference validation and baseline freeze — NEXT

### Gate R: reference fidelity
- [ ] Obtain a matched-input reference trace or manually recorded cases from original Pine on BINANCE:BTCUSDT.P, UTC, ordinary candles, original May 1 2024 anchor and same mode/settings/tick. Check effective initialization and source OHLC first.
- [ ] Compare actual 15M BOS/CHoCH/Failed CHoCH, swing prices, source/qualification/trigger/confirmation and state sequence; if history is limited, find accessible overlapping coverage or a separately identified matched-anchor validation fixture. Do not compare unmatched warmup states as parity evidence.
- [ ] Compare 4H events, Weak/Strong origins and lifecycle, priming, transitions, failed reclaim and both modes; inspect exact timestamp and price, not only chart shape or aggregate counts.
- [ ] Review exact Pine-to-Python state-machine mapping, floating-point/tick boundary cases, frozen Weak equality (price/time vs qualification/provenance), and processing/reset ordering. Preserve original unusual behavior; only correct verified port differences.
- [ ] Distinguish algorithm differences from input feed, initialization, tick and visual projection. Record first divergence and minimal reproducible regression cases. If reference coverage is unavailable, record unresolved comparison rather than assert parity.
- [ ] Determine whether remaining visual approximations (coarse timeframe projection, same-slot object mutation, object eviction, dashboard outcome text and post-update scales) matter to acceptance; implement only necessary faithful presentation or record limitations.
- [ ] User reviews final comparison and approves reference baseline with explicit scope; mark parity verified only with evidence. No inference of 15M equivalence solely from a 4H match.

### Gate P: POC baseline acceptance
- [ ] Run complete locked backend/frontend tests, production build and both profile verification; confirm deterministic manifests, event availability, replay rewind and user-facing UI.
- [ ] Record known limitations, accepted reference scope, supported configurations and user approval.
- [ ] Freeze/tag reference version, run manifest and comparison evidence, retain all original outputs. Separate later corrected/improved variants. Reference parity, POC acceptance and research-data acceptance are distinct decisions.

## 4. Improved SMC and additional extraction — deferred

- [ ] After Gate R and user approval, agree on exact problems and improvement requirements; maintain separate reference vs experimental engine versions.
- [ ] Investigate known original behavior (priming duration, pullback lifecycle/revision, post-BOS impulse geometry and failed-transition protection). Use evidence, not event count optimization. Define causal symmetric rules and tests before changes.
- [ ] Validate improved 15M structure and 4H Goal 1, both modes where relevant, on synthetic and chronological real data, comparing differences to frozen baseline.
- [ ] Discuss and specify 4H Goal 2 separately; confirm its output does not overwrite Goal 1. Implement only after approval.
- [ ] Specify each further extraction module separately, including inputs, event/state outputs, timestamps, invalidation, provenance and no-lookahead tests. No assumption that any unimplemented module is part of V12.1.3.
- [ ] Approve engine/version/config for the final analysed dataset. Do not optimize rules using future strategy labels or test outcomes.

## 5. Final analysed market dataset — candidate infrastructure done; release pending

Gate M requires approved source policy (D), accepted reference baseline (R/P), and any separately approved production analysis modules.

- [x] Existing full-history candidate exporter, monthly typed Parquet artifacts and exact as-of query.
- [ ] Finalize market-state feature dictionary: fields, units, nulls, categorical encodings, occurrence/qualification/availability distinction, warmup, version, provenance and feature eligibility.
- [ ] Define stable keys and chronological joins (instrument, decision boundary, run identity); use only completed 4H context and causally known 15M state; no future developing OHLC or retrospective labels.
- [ ] Choose accepted full-history initialization and gap/quality behavior; preserve explicit unavailable/warmup states rather than fabricate valid observations.
- [ ] Generate final full usable history using the approved engine and data identity, not chart-visible range. Reuse immutable candidate if and only if it meets all approved contracts and acceptance gates.
- [ ] Verify coverage, exact schemas, bounds, unique keys, event/snapshot consistency, no lookahead, prefix invariance across multiple historical windows, determinism and source quality sensitivity. Keep event/pivot ledgers separate from dense decision-state table.
- [ ] Publish a local immutable analysed release manifest: parent dataset/engine/config/profile fingerprints, code/source/schema, runtime locks, feature eligibility, row counts, hashes and validation report.
- [ ] Keep forensic trace and retrospective data-quality annotations out of predictive feature inputs. Produce an explicit approved feature projection. No strategy outcomes in this market dataset.
- [ ] Review release and mark research_accepted only with evidence.

## 6. Strategy specification and simulation — not started

Gate S requires accepted analysed dataset and approved independent strategy specifications.

- [ ] Agree on each strategy's objective, entry/exit conditions, timeframe/state requirements and risk/trade parameters independently. Private detailed rules are not recorded here.
- [ ] Define decision and order timing (information known at decision; feasible execution later), entry/fill prices, long/short support, stop/target, expiry, timeouts, position sizing and overlap/concurrency policies.
- [ ] Define execution simulator using subsequent canonical minute data when appropriate, not future values at decision time. Handle same-bar stop/target ambiguity with explicit conservative or sensitivity policy; minute bars do not reveal tick ordering.
- [ ] Define fees, slippage, funding and holding-period assumptions; acquire and validate funding data if required by approved outcome definitions. No invented historical funding.
- [ ] Define cancelled, unfilled, rejected, open-at-end and ambiguous trades; avoid silently excluding losses or incomplete outcomes.
- [ ] Implement strategy interface, versioned settings, deterministic simulation, synthetic trade fixtures and chronological integration tests after user approval.
- [ ] Validate strategy logic with independent worked examples and chart inspection. Keep strategy rules separate from SMC analysis and execution assumptions.

## 7. Per-strategy trade datasets — not started

- [ ] Run each approved strategy independently across the same accepted market history and record all eligible decisions/executions according to the agreed sampling policy.
- [ ] Store separate strategy/version ledgers: stable trade and decision IDs, source run ID, entry decision/availability, execution and exit timestamps, direction, price/size, initial stop/target, costs, realized outcome and reason.
- [ ] Preserve entry-time context and immutable linkage to analysed market states; keep realized outcomes and future-derived metrics only in label/outcome data.
- [ ] Define outcome schema (for example net return or risk-normalized return and any agreed target), units and treatment of censored trades. No target definition asserted before strategy spec approval.
- [ ] Reconcile counts, trade lifecycle, costs and P&L; test ambiguous fills, gap windows, end-of-data, concurrent signals, duplicate IDs and reproducibility.
- [ ] Record distribution by strategy, time/regime, trade length, class/outcome and available sample support without tuning strategies to held-out outcomes.
- [ ] Publish immutable local strategy-specific trade datasets with manifests linking market data, SMC run, strategy version, simulation configuration and validation. Preserve rejected/unfilled records separately if sampling policy needs them.

## 8. ML-ready datasets — not started

Gate T requires validated trade datasets and an agreed experimental protocol.

- [ ] Define input contract as causal market-state sequence plus decision-time trade/strategy query features; target is later strategy trade outcome. Agree sequence length, feature set, target semantics and sample eligibility before training.
- [ ] Join each sample to states available no later than its decision. Never include execution/outcome information unavailable at decision, future windows, hindsight pivots or retrospective quality metadata as predictive input.
- [ ] Define chronological train/validation/test boundaries, purge overlapping label horizons and sequence dependencies where necessary, and document any embargo policy. Prevent cross-strategy leakage on shared market periods.
- [ ] Fit scalers, encoders, feature selection and sampling only on allowed training data; save transformations and split assignments. Preserve validation/test unchanged.
- [ ] Validate sequence coverage, masks, shape, dtype, missing values, target ranges, strategy IDs and reproducible sample IDs. Audit leakage and duplicate/overlapping samples.
- [ ] Record per-strategy and per-split support, distribution shifts, sample counts, class balance and common-time coverage. Do not use held-out outcomes to select preprocessing.
- [ ] Release feature/label/split manifests and reproducible build command; retain source lineage from raw minutes through SMC and trade ledgers.
- [ ] Explicit user approval: ML-ready release is accepted. Stop before model development unless next phase is authorized.

## 9. Later research and demonstration

After dataset release: approved strategy-specific baselines, pooled/transfer baselines, support-aware selective-transfer method and negative-transfer evaluation, leakage-safe experiment protocol, reproducible metrics/ablations and research reporting. Exact architecture, loss, transfer selection and evaluation details require separate specification and are intentionally not fixed here.

## Immediate action queue

1. Freeze UI scope and capture final POC baseline test/build evidence.
2. Resolve reference comparison coverage and exact matched-input parity cases; review first divergence and only correct port differences.
3. Review source-quality/gap/tick policy in parallel; obtain explicit source acceptance.
4. Freeze the accepted V12.1.3 baseline, then discuss improvements and extraction requirements as a separate stage.
5. Finalize approved analysed dataset, then strategy rules, execution simulation and trade datasets; build ML-ready dataset last.

No strategy, new extraction module or ML work has been started. Do not interpret unchecked tasks as authorization to bypass the stage gates.

## Revised experimental structure work (user-authorized)
The user authorizes separate Python swing-engine experiments before full reference parity is closed. Preserve the original reference and its open acceptance gates. Use established Swing/Internal terminology; no custom Local/Major designation, no arbitrary magnitude thresholds by default. See [swing study](docs/SMC_SWING_STUDY.md).
- [x] Add independent geometric swing hierarchy and close-confirmation candidate, exact timestamps and isolated tests.
- [x] Add local visual comparison report (target execution pending).
- [ ] Review real 15M/4H swings with user; evaluate candle-based valid-pullback detector and equality/ambiguity policies.
- [ ] Integrate accepted swing candidate into existing chart workspace and formalize Internal/Swing relationship.
- [ ] Specify and validate BOS/CHoCH, Strong/Weak protection and structural lifecycle before further extraction.
- [ ] Full-history causal validation and accepted structural release. Source and parity limitations remain recorded.

### Alternating swing experiment
- [x] Separate raw geometric pivots from selected alternating legs; add threshold-magnitude-free anchor-wick candidate and 10 regression tests.
- [x] Add cutoff-aware developing swing, connected legs and confirmation provenance to local study.
- [ ] Verify real-market 15M/4H output, missed pullbacks and outside-bar cases with user; define accepted swing qualification and scale mapping before BOS/CHoCH.

### Large-candle lock and broad-history audit
- [x] Reproduce extreme-candle lock on full history and introduce separate previous-wick/previous-close confirmation references; preserve exact leg geometry.
- [x] Full reconstructed-history invariant checks, gap/frequency diagnostics, 14 regression tests, comparison report and repeatable audit command.
- [ ] Verify configured-store audit and visually compare wick vs close on July 2021, other worst-gap windows and dense periods.
- [ ] Agree on base swing qualification, internal/external structure hierarchy, inside/outside and ambiguous-order behavior before implementing BOS/CHoCH.

### PW edge-case and structural hierarchy research
- [x] User selects PW as preferred base candidate, retain PC benchmark.
- [x] Full-history exact swing overlap and 1M first-crossing review; preserve counterexample and 12 tests.
- [ ] Verify configured-store audit and inspect PC-only swings and reversal-first deferrals.
- [ ] Specify separate minute-informed PW candidate and same-minute ambiguity policy; test before adoption.
- [ ] Develop and visually validate continuous Internal Structure with distinct Swing Structure qualification and causal range association (see [design](docs/SMC_INTERNAL_SWING_DESIGN.md)).

### Minute-informed swing candidate
- [x] Verify checkpoint 4 on configured Mac (216 tests and exact audit reproduction).
- [x] Implement independent conservative minute-informed PW, exact evidence timestamps, full reconstructed-history comparison, 12 regression tests, optional visual study.
- [ ] Verify new candidate on configured Mac; inspect same-parent two-turn cases, baseline-only swings, ambiguity fallbacks and replay; decide whether to adopt it.
- [ ] Develop continuous Internal Structure with close-confirmed eligible breaks, protected level provenance and distinct Swing context. Formalize structural rules before implementation; no new custom SMC terminology or arbitrary magnitude thresholds.

### Internal Structure candidate v1
- [x] Checkpoint 5 target verification (228 tests and audit reproduced); user selects ordinary PW as initial structural input, minute-PW retained.
- [x] Implement shared-rule close-confirmed Internal BOS/CHoCH, Strong/Weak lifecycle and immutable provenance, independent full-history audit and visual study.
- [ ] Verify full Mac suite, configured-store audit and visual correctness; inspect transition re-establishment and long internal range behavior; select detector based on structural usefulness.
- [ ] Formalize Swing Structure qualification, multi-timeframe evidence and causal Internal–Swing relation. Preserve accepted Internal logic separately.

### Internal Structure candidate v2
- [x] Diagnose v1 sparse internal events and hidden direction changes from user charts and raw-history event replay.
- [x] Add independent continuously updated internal reference candidate, explicit directional break classification, audit, study and 9 tests.
- [ ] Run configured Mac suite/audit and visually validate both inputs; review over-selection and supersession cases.
- [ ] Specify protected levels independently of responsive Internal Structure; validate Swing Structure and causal association before downstream extraction.

### Revised development order — Swing Structure first (checkpoint 8)
- [x] Checkpoint 7 Mac verification (249 tests, exact audit); user rejects internal semantics. Retain v1/v2 as comparison only.
- [x] Implement independent external Swing Structure candidate with close-confirmed correction evidence, BOS/CHoCH, Strong/Weak and external-only chart/audit; 8 isolated tests.
- [ ] Verify full Mac suite, configured full-history external audit and 4H visual correctness.
- [ ] Validate 15M external structure, compare PW/minute-PW, refine external qualification and protection.
- [ ] Establish accepted external range context, then revisit continuous Internal Structure qualification and causal relation to Swing Structure. Earlier internal-first tasks superseded in development order; not accepted.

### External website inspection
- [x] Add PW/minute-PW external engine selectors, cached full-history as-of projection, existing chart/replay integration and six isolated projection tests.
- [ ] Verify API/cache tests, Mac backend/frontend suites and browser history/replay for both detectors; run checkpoint 8 full external audit.
- [ ] Visually accept external Swing Structure before revisiting Internal Structure.

### Swing hierarchy qualification
- [x] User visually confirms website external v1 comparison; reject oversized/frozen range scale for now.
- [x] Implement geometric/PW/MIPW × IT/LT ranked and alternating selection study, website integration, nine isolated core tests and targeted 2026 diagnostic.
- [ ] Verify full Mac tests, production build, replay and full configured audit; compare IT/LT on 4H and 15M and review delays/missed movements.
- [ ] Accept scale qualification before adding external BOS/CHoCH and Strong/Weak roles; then revisit Internal Structure.

### Hierarchy external structure checkpoint 11
- [x] Diagnose geometric IT tail and Mac gap fixture error; repair and reproduce 2026 tail.
- [x] Implement separate hierarchy external candidate and website modes, 5 new core tests and targeted diagnostic.
- [ ] Verify 282 backend / 58 frontend expected tests, build, full-history geometric/PW/MIPW and visual external semantics. Review prospective target supersession, remaining long protection ranges and delay.
- [ ] Accept external structure before Internal Structure; source acceptance still pending.

### Concurrent structural cycles checkpoint 12
- [x] Implement separate concurrent cycle candidate with fixed external Weak, internal ownership and replay projection; retain previous engines.
- [ ] Verify synthetic tests, full Mac suites/build, both full-history audits and known chart periods. Inspect qualification delay, protection, child/parent lifecycle and long internal ranges.
- [ ] Decide if further persistent scale / explicit primary-context promotion needed. No silent promotion or downstream release.

### Checkpoint 13
- [x] Separate continuous adaptive leg extraction from boundary tracking; compare three prespecified profiles.
- [ ] Verify suites and full-history selection audit; manually mark expected legs and review confirmation delay.
- [ ] Only after path acceptance derive BOS/CHoCH and protection, with separate major context.

### Checkpoint 14
- [x] Implement active adaptive SMC overlay for all three unchanged scale profiles.
- [ ] Verify full suites, configured audits, compare original and previously frozen chart windows, distinguish reference-only vs proven protection reversal.
- [ ] Decide accepted scale and boundary semantics; external/internal integration pending.

### Checkpoint 15
- [x] Add lifecycle-aware adaptive V2 comparisons; prevent ordinary CHoCH before BOS and during transition.
- [ ] Run suites and fine configured audit, compare screenshot sequence, confirm responsiveness remains acceptable.
- [ ] Resolve multiscale context and accepted protection/target policy before downstream use.

### Checkpoint 16
- [x] Implement range-owned PW/MIPW child structure and simplify normal engine selector without deleting experiments.
- [ ] Run complete suites, full-history audits and visual parent parity; inspect child coverage, containment reset rate and frozen ranges.
- [ ] Evaluate V12-specific child adapter after PW/MIPW ownership validated.
