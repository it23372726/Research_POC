# Project status

Stage 0 and Stage 1A inspection-data foundation verified on target macOS. Research-grade source acceptance remains open. Development branch feature/chart-workspace. Scope refocused on replay and SMC engine debugging; manual drawing work stopped.

## Verified inspection baseline
- 97/97 data foundation tests, 765/765 partitions, 42/42 original and 41/41 additional reference matches (one overlapping), reproducible v2. Canonical fingerprint 4d985c1c093ead39be100f0931196495ee2c1e33f426bceb086380c62ed0d265; derived v2 fingerprint 8c713e899e1308bb3b58c9e1bcd665f1bceebaf9c6264c75039a41e8b203a511.
- Local configuration pending_source_review, 197 disputed minutes across five runs; retain flags. No research-grade approval.
- Initial chart 103 backend and six frontend tests plus build/API smoke verified. Navigation increment 13 frontend tests and build verified; playback screenshot. Automatic cursor-loading interaction pending. Manual drawing creation screenshot confirms three primitives; full drawing milestone not required by revised scope.

## Current batch
- Stage 1B focused replay: optional causal developing candles from completed 1m only, independent clock steps, response-gated playback, prior completed page retained only on nondecreasing cutoff with visible old-cutoff label. Manual drawing tools removed from active UI, legacy code/data untouched.
- Stage 1C initial engine foundation: immutable domain contracts, 15m/4h chronological coordinator, two non-SMC diagnostic engines, bounded deterministic run artifacts, as-of transport, independent overlays and snapshot/event inspector. This is not actual SMC or final engine acceptance.
- Ten new backend tests and five new frontend tests passed in isolated execution, exact Git blobs checked; full target verification (113 backend, 24 frontend), artifact publication, browser and actual chart primitive pending.
- Original 2700-line V12.1.3 Pine source located and inspected; reference-specific processing and port boundaries recorded in docs/ENGINE_FOUNDATION.md.

## Next
Run scripts/verify-engine-workspace.sh, then scripts/dev.sh on Mac. Verify developing candle and diagnostic overlays at Reference start. Next core work is faithful V12.1.3 15m and 4h Goal 1 reference port with separate parity tests, final engine contracts, longer run storage/checkpoints and research data policy. No Goal 2, strategies, or ML yet.
