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
