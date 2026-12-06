# Analysed market dataset: candidate export, version 1

> **Status update (2026-12-07):** The 15M-only export described here remains an immutable baseline. The later combined 15M + 4H Goal 1 exporter adds Primary state and a separate event ledger; both full-history and fixed-anchor combined runs are operational. See PRIMARY_GOAL1.md. No final feature projection or training-approved release yet. [Current status](../PROJECT_STATUS.md) · [Master tracker](../RESEARCH_TRACKER.md). Original checkpoint details below are preserved, including historical pending/expected statements.

## Research goal
The chart is an inspection/debugging consumer. The final workflow is immutable market data -> versioned SMC analysis -> causal strategy simulation -> trade outcomes -> strategy-performance prediction and selective-transfer experiments. No strategy implementation or model training in this increment. No approval of the current SMC output for research use.

## Initialization profiles
- pine_reference: May 1 2024 00:00 UTC, the original Pine anchor. Extending this profile to dataset end does not recreate pre-anchor state.
- research_full_candidate (default): September 8 2019 20:00 UTC, first complete UTC 4h bucket after launch and known gap. This skips the initial 123 calendar minutes (122 observed), not fabricated data. End October 1 2026 00:00 UTC, 247600 15m slots expected. Distinct run identities. The second profile is a candidate research initialization choice, not TradingView parity.
- Both fail on missing/incomplete 15m input. Warmup rows retained and marked ready=false. No final gap policy. Complete but inactive candles retain existing candidate behavior.

## Tables
Under the external dataset root reports/smc_history/<run fingerprint>/:
- states/YYYY-MM.parquet: one record at each 15m available boundary, including no-event periods. OHLCV/trade count exact int64 units; prior volatility scales, evidence, direction, phase, readiness, confirmed flag, nullable Weak/Strong high/low price and source/qualification fields. trace_json is forensic detail, not a model feature.
- events/YYYY-MM.parquet: one row for each candidate parser event with availability at_ms, type, direction, broken level geometry and provenance, source bar and source minute, qualification, trigger and promoted Strong fields; trace_json for debugging. No event at its origin time unless it is already confirmed then.
- pivots/YYYY-MM.parquet: raw pivot qualification ledger, source geometry and counter geometry, separate from structural BOS/CHoCH.
- manifest.json: profile, code/source hash, canonical/derived/quality fingerprints, settings, scope, table counts, warmup count, logical row hashes and physical partition hashes. The manifest explicitly says reference_parity_verified=false, research_accepted=false and context_structure=not_implemented.

Partitions use UTC month of availability, not wick occurrence. Null is unavailable, not zero. Direction/phase codes are candidate engine states, not trade actions. Retrospective quality review identity is manifest metadata, not a predictive feature. Source disagreements can affect later state; filtering only the disputed bars is not sufficient to certify downstream samples. State warmup, gap and source-review policy must be resolved before research acceptance. 4h volatility exists; no 4h structure fields invented.

## Runner and consumer
Chronological bounded source pages, continuous engine instance across months, monthly bounded buffers, Parquet schema and logical roundtrip verification, content-addressed publication and verified reuse. Independently rerun first up-to-seven-day prefix using a restricted source query; compare exact trace bytes. Pine profile additionally checks the prior verified May trace hash when applicable. No persisted resumable engine state in this increment. Whole run recomputed when building a new identity. Existing May artifact/selector preserved; its code hash changes with this increment, so the verify script regenerates it. The full-history selector defaults on the chart; reads only relevant event partitions and the as-of snapshot partition, no engine calculation on HTTP requests. Selection is local config/reference_history.local.json (ignored). Artifacts stay outside Git. No lock/dependency changes.

## Run on Mac
From repository root on engine/v12-reference:
```sh
bash scripts/verify-history-workspace.sh
bash scripts/dev.sh
```
Expected 133 backend tests, 26 frontend tests, May regression match, 247600 state records, 672 prefix rows, real-data full-history endpoint smoke check, frontend build. Event/pivot totals and actual run fingerprint are not known until executed. Use the default full-history candidate at dataset end; inspect earlier dates and replay. For a separate extended fixed-anchor profile (selects that run instead):
```sh
cd backend
PYTHONPATH=src uv run --locked python -m research_poc.engine.history_export --profile pine_reference --tick-units 10
```
Tick 0.10 USDT remains a provisional reference setting. Re-run full profile command to select it again. Both immutable outputs coexist.

## Before strategies and ML
Port and validate 4h Goal 1 structure, establish Pine reference parity and explicit corrected engine version, settle initialization/gap/quality policy, add parameter/configuration registry, finalize full feature/event/state contracts and dataset acceptance. Later strategies must use only information available at a decision, with explicit execution timing, costs, stop/target ambiguity and funding policy. Trade outcomes are separate future labels, never market-state inputs. No strategies or labels generated here.
