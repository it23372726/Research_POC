# Project status

Stage 0 and Stage 1A inspection foundation verified. Chart/replay/diagnostic baseline verified. Current branch engine/v12-reference.

## Verified target checkpoint
User-reported full reference workspace at 4bb17ed: 128 backend tests, 25 frontend tests, production build, independent May trace hash match, 247 qualified swings and 29 parser events. Reference output coverage May 1–June 1 2024. TradingView parity remains unverified. Dataset provisional, 197 disputed minutes. No research acceptance.

## Full-history candidate export
User clarified analysed market dataset -> strategy trade datasets -> model training is the primary goal; chart is verification. Implemented typed monthly Parquet state/event/pivot ledgers, run manifests and prefix check. Distinct full-history candidate initialization at 2019-09-08 20:00 UTC and original fixed Pine profile. Full usable range expected 247600 states through 2026-10-01 00:00 UTC. New default chart selector reads full-history artifact. Candidate only, 4h structure not implemented. No strategies, ML, raw data or dependency changes. New tests and full target execution pending (133 backend, 26 frontend expected); no actual new full-history totals or fingerprint yet.

## Next
Run scripts/verify-history-workspace.sh then scripts/dev.sh on Mac. Review manifest/summary and chart coverage. Next core algorithm work: 4H Goal 1 and reference parity, then corrected engine, data-quality/gap policy and final dataset acceptance. Persistent resumable checkpoints and full engine configuration still pending. Do not train on provisional output.
