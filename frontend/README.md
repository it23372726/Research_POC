# Research chart workspace

Current user-checked UI baseline: bbffd49 (2026-12-07). React/TypeScript/Vite/Lightweight Charts; local FastAPI backend. No authoritative SMC calculation in browser. [Master tracker](../RESEARCH_TRACKER.md) and [status](../PROJECT_STATUS.md) supersede historical implementation notes.

## Run and verify

From repository root on engine/v12-reference, with existing selected dataset and combined artifacts:
```sh
(cd backend && uv sync --locked --python 3.12.16)
(cd frontend && npm ci && npm test && npm run build)
bash scripts/dev.sh
```
Open http://127.0.0.1:5173; Ctrl-C stops. Latest expected 51 frontend tests; user reports latest UI works, exact full transcript not captured. No regeneration needed for UI changes. For fresh setup see [root README](../README.md).

## Navigation

Top toolbar: favorite and grouped full timeframe dropdown, engine selector, engine settings/run manager, Replay toggle, structure visibility, chart settings, inspector and focus. Chart navigation strip: earlier/later, reset, Follow replay and Latest at cutoff. Pan/zoom and bounded history loading retain up to 4500 closed rows. Exact crosshair OHLC and selected candle details; chart price numbers are for display only.

## Replay and inspection

Select a completed bar as first hidden bar, jump by UTC or shortcuts, use 1M/15M/4H steps and 1x/2x/4x playback. Space play/pause, brackets step, Escape cancels selection/focus. Closing dock pauses, retains cutoff. Drag/zoom during playback detaches from follow; return with Follow replay. Coherent frames, incremental series update, stale request cancellation and strict cutoff validators. Developing higher-TF prefix is reconstructed from completed minutes, not structural input. No future candles/state on rewind. Inspector tabs Structure/Candle/Events/Data, resizable and hideable. Event jump uses confirmation time.

## Settings

Chart settings Canvas and SMC visibility apply immediately without engine rebuild. Original engine numeric inputs/modes and separate full-history/fixed-anchor profiles in Engine settings / runs. Select a compatible saved run or explicitly build; prior immutable artifacts preserved. Display start is a visual filter only. Retrospective data-quality flags and parity warning remain visible. Diagnostic outputs explicitly not SMC. No manual drawing tools, trading or account functions. Chart attribution retained.

## Known boundaries

Core UI accepted for current scope; later optional polish/browser automation only. Exact Pine rendering at coarse intervals and dense label placement may differ; forensic inspector is authoritative for candidate prices/times. Working chart not reference equivalence or training acceptance. See [layout](../docs/WORKSPACE_LAYOUT.md), [replay](../docs/REPLAY_UX.md), [chart UX](../docs/CHART_UX.md), [visuals](../docs/REFERENCE_VISUAL_WORKSPACE.md).
