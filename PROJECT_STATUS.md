# Project status

Stage 0 and Stage 1A inspection-data foundation verified on target macOS. Research-grade source acceptance remains open. Development branch feature/chart-workspace.

## Verified inspection baseline
- 97/97 tests passed on target Mac at 1cff88b. Canonical fingerprint 4d985c1c093ead39be100f0931196495ee2c1e33f426bceb086380c62ed0d265; derived v2 fingerprint 8c713e899e1308bb3b58c9e1bcd665f1bceebaf9c6264c75039a41e8b203a511.
- 765/765 partitions, 42/42 original and 41/41 additional reference matches (one overlapping), reproducible V2. Local configuration pending_source_review; 197 disputed minutes across five runs. Preserve flags; no model training approval.
- Data foundation checkpoint c513469. No raw/canonical changes.

## Stage 1B
- [x] 1B.1 Basic chart/API: target log confirms 103/103 backend tests, 6/6 frontend tests, production build (338ms), all nine real API pages, exact 15m and 4h replay boundaries, disputed candle annotation, real-data browser render. Logs show date jumps, replay and manual forward/backward navigation with successful API responses. Locks committed at a7a476d.
- [x] 1B.2 Navigation and presentation implementation: target e5d12b7 update clean, 13/13 frontend tests and production build (324ms) passed. Screenshot confirms replay controls, playback at 4x, volume/inspector hidden, density 250. User confirms playback; pasted log has 165 successful HTTP responses and two unrelated 404s; no cursor_ms requests, so continuous edge-loading interaction still pending.
- [ ] 1B.3 Manual drawing tools: horizontal levels, trendlines, rectangles and local annotation list implemented. Dataset-keyed browser storage, timeframe scope, creation-cutoff visibility, exact price units. Six new pure drawing-model tests and strict helper TypeScript check passed in isolated Node 22.16.0/TS 5.8.3; tested Git blobs match. Target production build, primitive rendering and interaction pending.
- [ ] Advanced overlays, developing-candle reconstruction, remaining workspace refinements and browser E2E acceptance.

## Next
Run frontend npm test (19 expected) and npm run build on target. Verify manual drawing creation, reload persistence, hide/delete, earlier replay cutoff visibility, automatic scrolling with cursor requests and bounded viewport. No dependency or data rebuild in this increment. Manual drawing records are presentation annotations, not engine input; two-point shapes render only when both anchors are loaded. No market engine, strategy or ML implementation.
