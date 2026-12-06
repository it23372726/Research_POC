# Fixed-anchor reference comparison checkpoint

> **Status update (2026-12-07):** The fixed-anchor workspace passed target verification at 282fa0d (157 backend, 30 frontend). Both profiles coexist. User supplied a preliminary 4H screenshot comparison, but exact matched-input 15M/4H parity is still open. See REFERENCE_VISUAL_WORKSPACE.md. [Current status](../PROJECT_STATUS.md) · [Master tracker](../RESEARCH_TRACKER.md). Original checkpoint details below are preserved, including historical pending/expected statements.

Preserve V12.1.3 algorithm semantics under REFERENCE_PARITY_POLICY.md. No edits to reference15.py, primary4.py, primary_export.py or any of their existing hashed dependencies in this increment. Existing full-history run remains selected and retains identity. This is a first controlled visual comparison workflow, not final POC acceptance or TradingView certification.

## Exact source checked
Original mounted Pine SHA-256 d08854131eaa14ba186f309480414178f487975e4dd856c86f15ec6a7c06f817, lines 118–163 (inputs/display defaults), 514–528 (display and 4h origin), 556–653 (scale/evidence), 689–799 (active and event renderer), 2494–2580 (completed bar ordering), 2620–2700 (dashboard). Original source not added to public Git. Numeric settings currently implemented match the original defaults; tick is external instrument metadata, provisionally 0.10 USDT (10 stored cents).

New CLI accepts all original numeric calculation inputs, both pullback modes, initialization profile, and optional end boundary. It uses existing immutable export build; fixed-anchor runs use ignored config/primary_pine.local.json, separate from existing primary_history.local.json. New browser selector V12.1.3 fixed-anchor comparison uses only the fixed May 1 2024 anchor; the existing combined selection remains separate. Inspector exposes exact run settings, source hash, original source candle timestamp, visual line start, trigger open and confirmation. First actual candidate event of each visible type and timeframe is printed with exact prices and UTC timestamps. No comparison with TradingView is asserted.

Historical 4h event line starts at open of the 4h bucket containing the exact 15m source, not the 15m wick timestamp. 15m origin remains unchanged. Reference event colors and widths follow Pine; text centered on rendered segment. Coarse display projection, off-window clipping and latest-boundary endpoint fallback remain approximate; actual timestamps in inspector authoritative. Historical retired Weak/Strong lines, confirmed HH/HL/LH/LL labels, developing/candidate labels, all dashboard fields and display-only start controls are not yet matched to the original renderer. Full line-by-line parser parity review remains open. The original Pine displays 15m internal events off by default; turn on for comparison, or turn off in POC when comparing Primary only. No manual drawing work.

## Target verification
From root after fast-forward:
```sh
bash scripts/verify-parity-workspace.sh
bash scripts/dev.sh
```
157 backend tests and 30 frontend tests expected (three new backend and two new frontend tests). Script builds fixed-anchor through dataset end, checks old selection bytes unchanged, verifies fixed identity/parameters and the before/at availability of the reported first events. No new dependencies or raw dataset rebuild. Actual output counts/dates and target test/build status not yet known. Use matching tick after checking TradingView symbol info; supply integer cents as optional script argument.

To configure a new fixed-anchor run:
```sh
cd backend
PYTHONPATH=src uv run --locked python -m research_poc.engine.parity_workspace --help
PYTHONPATH=src uv run --locked python -m research_poc.engine.parity_workspace --tick-units 10 --mode choch_only
```
Default mode hybrid; use --mode hybrid to reselect original. All immutable artifact versions coexist. CLI --profile research_full_candidate explicitly selects/rebuilds the full-history profile instead; not used for matched-anchor comparison.

## Initial visual comparison (after target verification)
Use original Pine on TradingView BINANCE:BTCUSDT.P, regular candles, UTC, original display start May 1 2024, default settings or exact matching configured settings. Confirm first processed 15m bar and coverage in Pine dashboard; if history truncated, use a chart/time range or plan with complete anchor coverage. Verify candle OHLC at trigger bars before comparing events. In POC select V12.1.3 fixed-anchor comparison, not full-history run. Use printed comparison_cases jump_utc timestamps and inspect origin/price/type/direction/confirmation. Compare a 15m BOS and CHoCH, then a 4h BOS and CHoCH, plus failed transitions if available. In TradingView event confirmation time is the close boundary, not the trigger candle open. A first divergence, screenshots of both charts at same cutoff, settings and candle OHLC are more useful than aggregate counts. Do not treat missing original visual annotations as algorithm mismatch. Full visual acceptance follows remaining fidelity work, not this first comparison. No strategy/ML, source-quality acceptance or algorithm optimization.
