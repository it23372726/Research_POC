# Project status

Stage 0 and Stage 1A inspection-data foundation verified on target macOS. Research-grade data acceptance remains open. Stage 1B first chart vertical slice implemented on feature/chart-workspace, target integration pending.

## Verified inspection baseline
- 97/97 tests passed on target Mac at 1cff88b.
- Canonical fingerprint: 4d985c1c093ead39be100f0931196495ee2c1e33f426bceb086380c62ed0d265.
- Derived v2 fingerprint: 8c713e899e1308bb3b58c9e1bcd665f1bceebaf9c6264c75039a41e8b203a511.
- 765/765 canonical and derived partitions, 42/42 original and 41/41 additional reference matches, reproducible v2 build.
- Local configuration created with pending_source_review; 47/52 zero-trade runs identical, 5 differing, 197 disputed minutes. No failed requests. Two disputed candidate windows remote-only consistent, three neither consistent. Keep flagged; no research-grade approval.
- Data foundation checkpoint recorded on feature/data-pipeline at c513469. No canonical/raw changes.

## Stage 1B
- [ ] First chart vertical slice: API, React/TS/Vite/Lightweight Charts, 9 intervals, volume, manual bounded paging, cutoff stepping, inspector, separate data quality annotations (implemented; target build/browser pending).
- [ ] Chart interaction refinements, persistent manual drawings/settings and browser regression tests.
- [ ] Chart acceptance.

Six new API tests passed in isolated Python 3.13.5 using the pinned FastAPI version and synthetic store; six frontend data contract tests passed in Node 22.16.0, strict TypeScript model check passed. Tested source hashes match committed files. Full target suite (103 tests), real configured API smoke check, npm dependency resolution/build and browser checks pending. New Python and npm locks need target generation/review.

## Next
Run scripts/verify-workspace.sh and scripts/dev.sh on target Mac. Review both lock files, integration output and chart screenshot. No market engine, strategy or ML implementation in this slice. See docs/CHART_WORKSPACE.md and docs/STAGE1A_CHECKPOINT.md.
