# TradingView-inspired workspace chrome

> **Status update (2026-12-07):** User confirmed latest layout works and provided screenshot on 2026-12-07. Core POC UI scope considered complete; full latest raw test transcript not separately inspected. No new algorithm validation implied. [Current status](../PROJECT_STATUS.md) · [Master tracker](../RESEARCH_TRACKER.md). Original checkpoint details below are preserved, including historical pending/expected statements.

User confirmed smooth replay checkpoint 0a68ad2 worked on target. This increment reorganizes controls outside the chart without changing data, engine, rendering geometry, or frame/replay implementation.

Design references (official TradingView help, accessed 2026-12-07):
- https://www.tradingview.com/support/solutions/43000746464-getting-started-with-supercharts/
- https://www.tradingview.com/support/solutions/43000748166-how-to-configure-your-supercharts/
- https://www.tradingview.com/support/solutions/43000474024-how-do-i-turn-bar-replay-on/

## Layout
- Single grouped top toolbar: instrument, favorite intervals and grouped full timeframe selector, grouped SMC engine selector, engine settings, replay toggle, structure visibility, chart settings, inspector and focus. Original selector IDs unchanged. Native select menus use optgroups and consistent styling; platform-native keyboard handling retained.
- Compact indicator status row inside chart panel. 15M/4H toggles remain quick-access; data-quality warning and parity status remain visible. Earlier/later, reset, follow and latest moved to chart navigation strip.
- Replay dock opens from top toolbar; closing pauses playback and cancels bar selection without resetting cutoff. Reopening retains step, speed and time. Existing play/step, click-to-select, date jump, and retry handlers reused. Jump shortcuts grouped in a menu. Keyboard space reopens dock when starting playback. Display cutoff remains available when dock closed. No changes to replay-frame functions, chart series updates, viewport logic, or cutoff validators.
- Separate Chart settings (Canvas, SMC visibility) and original Engine settings / runs dialog. Native modal focus management; Escape closes unless a run operation is active. Display preferences apply immediately, not through a new engine build. Opening settings pauses replay. Original settings input limits, run-build/select payloads, default restoration, validation, and busy guard preserved. Engine fields remain mounted in one scrollable form with navigable sections so native validation can reach every input. No auto-build on changing values.
- No manual drawing, trading panels or unrelated TradingView functions. Existing dataset/SMC semantics and run identities remain unchanged. No pixel-identical TradingView claim.

## Verification
Three new isolated Node 22.16.0 tests passed, covering all interval values, all engine selectors and original replay step labels. Helper/test Git blob identity verified. Full frontend build and actual browser dialogs, keyboard handling, theme, dropdowns and responsive appearance require target verification. Expected 51 frontend tests; prior 167 backend tests unaffected. No new dependencies.

From root:
```sh
git fetch origin
git merge --ff-only origin/engine/v12-reference
(cd frontend && npm test && npm run build)
bash scripts/dev.sh
```
Check dark/light, all grouped interval/engine choices, collapse/reopen replay (cutoff unchanged), select bar and pan while playing, settings Escape, canvas and SMC visibility controls, saved-run selection, form parameter input validity and close guard, narrow browser width. Verify original full-history and fixed-anchor run fingerprints remain unchanged unless deliberately selecting a different saved run or building. No need to regenerate datasets for this change.
