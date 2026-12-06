# Data policy

Instrument: Binance USD-M BTCUSDT perpetual, 1-minute trade-price klines, UTC.
- API recovery: 2019-09-08 17:57 UTC through 2019-12-31.
- Monthly archives: 2020-01 through 2026-09.
- Prior audit baseline (to be reproduced by ingestion): 3,714,122 candles, 196 source files, known missing open at 2019-09-08 19:00 UTC.
- Preserve raw bytes; verify Binance-published ZIP checksums and distinguish locally generated API SHA-256 hashes.
- Support headerless and headered CSV and API JSON. Validate schema, timestamps, OHLC, volumes, duplicates, source periods and gaps; never silently repair.
- Preserve zero-volume candles. Do not synthesize gaps.
- UTC milliseconds; inclusive exchange close_time; exclusive interval boundary available_at (historical availability convention, not measured network latency).
- Audit price precision before choosing exact storage representation. Historical tick size is a separate policy.
- All derived timeframes aggregate canonical 1m data, report expected/observed slots, completeness and observed OHLC; incomplete candles cannot be ordinary structural inputs.
- Weekly boundary proposal: Monday 00:00 UTC, verify against official samples.
- Record input hashes, schema and aggregation versions, quality report and stable logical fingerprint. No absolute user paths in public manifests.
- Local raw and generated data are outside Git. No private source or proposal is committed.


## Current verified baseline and remaining acceptance (2026-12-07)

The source/precision audits have been completed: 3,714,122 observed of 3,714,123 expected minutes, 115 recovery JSON and 81 ZIP archives, 196 supplied hashes verified. Canonical representation is exact integer price cents, base volume millibitcoin and quote volume 1e-5 USDT. Historical instrument tick is separate, provisional 0.10 USDT in the reference engine. 85 canonical and 680 derived partitions verified. V2 trade-aware geometry selected for inspection; retain zero-trade rows for slot counts and activity, use actual traded minute OHLC/wick source when trades exist; all-inactive bucket retains carried geometry. V1 remains reproducible. Monday UTC weekly alignment supported by sampled comparison, not universal feed certification.

Reference sample checks 42/42 and direct groups 41/41 passed (overlap). Five of 52 inactive runs differ between sources, 197 disputed minutes; known broader windows flagged. Do not silently replace source rows or equate not_flagged with verified. Current local selection is pending_source_review. Retrospective flags cannot become historical trading features. Source differences may propagate into later SMC state, so excluding only the directly disputed minutes is not sufficient. User-approved source precedence/exclusion or sensitivity strategy, gap/reset/inactive policy and initialization/tick review remain required for research acceptance.

Future strategy data must distinguish decision-time features from subsequent feasible execution and outcome labels, include explicit costs/funding and ambiguity policy, and prevent leakage across shared chronological periods. Funding not acquired for final simulation at this checkpoint. All approved releases immutable and fingerprinted; private data outside Git. See [checkpoint](STAGE1A_CHECKPOINT.md) and [master tracker](../RESEARCH_TRACKER.md).
