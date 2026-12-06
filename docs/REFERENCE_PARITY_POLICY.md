# V12.1.3 reference fidelity policy

> **Status update (2026-12-07):** Controlling policy remains in force. User accepted the core POC UI and reported preliminary 4H visual agreement, with direct 15M history access limited. This is not explicit reference acceptance. The exact comparison, source policy and baseline freeze gates remain open. [Current status](../PROJECT_STATUS.md) · [Master tracker](../RESEARCH_TRACKER.md). Original checkpoint details below are preserved, including historical pending/expected statements.

## Controlling development instruction

User direction, 2026-12-06: finish the POC so the provided V12.1.3 behaves as it does in TradingView, with full-history support and necessary POC adaptations. The user will visually compare the POC against the original Pine before further algorithm development. Do not improve the original algorithm in this phase. Earlier plans to refine structural rules before parity are superseded.

The original Pine reference is immutable. Its recorded source SHA-256 is d08854131eaa14ba186f309480414178f487975e4dd856c86f15ec6a7c06f817. Do not publish the private source or research documents in this public repository. Candidate outputs are not certified equivalent. Retain previously generated immutable artifacts.

## Allowed and deferred changes

Allowed:
- Faithful Python port corrections supported by the exact original Pine, with source mapping and regression tests. A correction to Python that restores Pine behavior is not an improvement to Pine.
- Necessary local historical loading, replay, storage, API, inspection, engine registry/configuration, rendering, export, and performance changes that preserve reference semantics.
- Explicit initialization profiles, instrument metadata, and data handling adaptations with separately identified run configuration and clearly documented consequences.
- Additional observational diagnostics and provenance fields that do not alter state transitions or become retrospective model features.

Deferred until user finishes reference validation and explicitly authorizes improvements:
- New swing rules, thresholds, pullback qualification, invalidation, transition handling, restored protection policy, and impulse geometry corrections that would depart from Pine.
- Algorithm tuning based on event frequency, phase duration, candidate-wait statistics or downstream strategy outcomes.
- New extraction modules, Goal 2, strategy rules, trade simulation and ML.

Preserve unusual reference behavior, including Failed CHoCH restoration and close-only fallback geometry, if confirmed in the source. Document concerns separately; do not treat more events or fewer long pullbacks as evidence of a better port.

## Initialization and comparison

The POC must support the entire usable historical range. For a like-for-like parity test, use the original fixed May 1 2024 00:00 UTC Pine anchor (pine_reference profile) with the combined engine, not the full-history research initialization. The full-history candidate starts September 8 2019 20:00 UTC; path dependence can cause legitimate differences after May 2024. It is not a comparable fixed-anchor run simply because a chart displays May 2024.

Use the same Binance USD-M perpetual BTCUSDT instrument (TradingView BINANCE:BTCUSDT.P), ordinary candles, UTC boundaries, source history, initialization, parameters, tick size and pullback mode. Verify these against the reference and input feed. Binance archives/REST and TradingView feeds may differ; compare input OHLC and slot timing before attributing a structural mismatch to code. Do not claim feed identity. The current 0.10 USDT tick is provisional. Use both original pullback modes as separate configurations.

## POC readiness for user comparison

1. Review original source input defaults and implemented behavior; document all missing or approximate reference functionality. Do not silently infer rules from summaries when exact source is needed.
2. Expose necessary reference parameters, selected run identities, initialization and coverage; deterministic recomputation with immutable output versions. Preserve original defaults.
3. Make full-history and fixed-anchor comparison runs readily selectable; neither chart navigation nor replay resets the engine. Ensure replay cutoff, completed versus developing candle behavior and event availability remain causal.
4. Match original rendered structure: event type/direction, line origin and endpoint conventions, exact level price, qualification/confirmation, Weak/Strong roles and developing/active geometry, original label/style semantics. Keep data/provenance exact in inspector; clearly label any display projection limitations.
5. Support event/state inspection and reference comparison export with timestamps and prices; identify first divergence rather than comparing counts only. Compare actual reference Pine outputs to candidate outputs under matched inputs.
6. User performs visual validation in TradingView. Record matching and mismatching cases, distinguish feed, settings, initialization, renderer and port discrepancies. Correct only verified port discrepancies and repeat validation.

Do not declare parity based on internal tests, raw-vs-Parquet reproducibility, audit success, or mode comparison alone. Reference parity remains unverified until the matched-reference comparison is performed and reviewed. Research acceptance is a separate later gate; unresolved data-quality and gap policies remain explicit. After user approves reference validation, freeze the verified baseline and discuss separate experimental engine versions. No algorithm changes in the documentation checkpoint that established this policy.
