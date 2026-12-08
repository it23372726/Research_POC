# Swing Structure in the main POC — checkpoint 9

User requests full historical website navigation instead of limited local reports. Add two new experimental selectors to the existing engine menu: Swing Structure · PW and Swing Structure · Minute-informed PW. Both independently compute 15M and 4H using external candidate v1 exactly as committed in checkpoint 8. No changes to external detector semantics, original reference engine, raw/derived datasets or dependencies. Both reports remain available.

## Operation

From repository root on experiment/smc-structure, update the branch and run the normal local dev script:
```sh
git fetch origin
git merge --ff-only origin/experiment/smc-structure
bash scripts/dev.sh
```
Open http://localhost:5173. Select either experimental Swing Structure engine. The first request for each method builds a chronological index from the configured dataset's full available history. It is cached in memory in the local backend session, not persisted or rebuilt at each replay step. First selection can be noticeably slower than subsequent navigation, especially minute-PW. Switching between methods reuses their separate caches. Restarting the backend clears the caches. There is no new file output or dataset change. If construction fails, the API returns an explicit unavailable/error state; inspect backend logs and run external_audit to diagnose the underlying candidate.

Use 15M and 4H indicator toggles independently (both can be enabled). On initial entry to the experimental group the overlay defaults to the display timeframe if it is 4H, otherwise 15M. Changing display timeframe does not automatically change the structural timeframe toggles. Chart Layers settings expose active Strong/Weak, developing extreme and optional raw HH/HL/LH/LL labels (raw hidden on initial entry). Existing chart zoom, pan, historical pagination, replay jump/date, stepping, play and inspector are reused. The chart still holds a bounded candle window for performance but the backend index covers the full history, rather than the 1500-slot total range of a standalone report. PW and minute-PW are selectable alternative engines, not merged or simultaneously overlaid on one chart. Both timeframes from the selected detector can be shown together. Reference run settings are disabled for experimental selectors; use the original selector for V12.1.3 operations.

Solid green/red external BOS/CHoCH; neutral Init diagnostic; solid active directional Strong/Weak and dotted neutral developing reference. Origin and raw pivot projection use exact source minute bucketed into current display interval; event endpoint uses the completed trigger candle's final instant, not a future next candle. Higher timeframe events are still confirmed only on their parent close. Inspector preserves event origin, source, qualification, confirmation and promotion provenance, and selected-cutoff 15M/4H states. Only active levels at the cutoff are projected; historical level lifetime lines are not implemented in this checkpoint. Raw swing overlays are optional; no Internal Structure.

## Contract

New engine IDs external-pw/external-minute-pw on existing /api/engine. Independent immutable-in-use per-method cache inside the app, serialized initial build and maximum two entries. Each series uses sorted close-time and raw source-minute indices with compact shared state records. Full chronological prefix drives external candidate; response projects only events and swings available by requested as_of_ms and window, and state at or before cutoff. Trigger candle intersection includes 4H confirmations even when displayed lower-timeframe window starts within that parent. Exact price quantities serialized as strings. Dataset/quality fingerprints and versioned deterministic input identity are checked in a separate frontend validator; never imply parity or research acceptance. Reference validators and original API branches retained. Current run fingerprint identifies input/version/method, not a content audit hash. Full index is private backend memory, not returned to frontend. No retrospective quality labels are used for structural decisions.

## Verification

Six new projection tests and eight existing external-engine synthetic tests (14 total) passed in isolated Python 3.13 using actual external engine and equivalent prior domain excerpts. Projection and test blobs match staged hashes. Tests cover prefix equivalence on rewind, exact levels, parent-window intersection, raw wick availability, distinct method identity and outside coverage. Added a FastAPI cache/selection integration test and three frontend contract tests, plus updated existing engine menu expectation. Those API/frontend tests, full configured Mac build and real-market browser integration have not been executed here; expected totals based on prior 249 backend + 8 external + 7 workspace/API = 264 backend, and prior expected 51 frontend + 3 = 54 frontend. Full external audit from checkpoint 8 still pending. No measured actual cache build time or memory claim. In-memory indices retain full-history events/swings and compact states; profiling and persisted cache may be useful later. Any source/algorithm failure is not hidden by the integration.

Verify on Mac:
```sh
cd backend
uv run --locked python -m unittest discover -s tests -v
PYTHONPATH=src uv run --locked python -m research_poc.smc.external_audit --timeframe both --minute-informed
cd ../frontend
npm ci
npm test
npm run build
```
Then run normal dev script from root, inspect July–August 2021 and May 2024, switch methods, rewind before/after confirmed break, pan through history, inspect both overlays. Preserve external-first order; no internal/extraction/strategy or training release until accepted.
