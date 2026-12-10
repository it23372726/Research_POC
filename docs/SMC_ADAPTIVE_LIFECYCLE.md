# Adaptive SMC lifecycle V2 — checkpoint 15

Fine selected path preferred by user; preserve all V1 and selection-only
modes. Screenshot shows bullish CHoCH followed by bearish rCHoCH before
a bullish BOS. V1 flipped primary direction and promoted protection even
on an ordinary active reference break. The screenshot alone cannot
establish the initial state outside the viewport.

V2 separates three directions: last confirmed (historical during transition),
phase direction (proposed or confirmed), and active progression (last
reference/primary close break). All use the identical adaptive PW path.

- Unresolved: first prior selected-reference close break initializes a
  provisional direction and Initial High/Low. No confirmed trend.
- Initial: own continuation target break is first BOS; break of Initial
  invalidation is Initial Reset (opposite provisional direction), not CHoCH.
- Confirmed: own continuation target break is BOS; only close through Strong
  creates CHoCH, enters opposite transition, retains last confirmed bias as
  history and creates fixed Transition High/Low (not Strong).
- Transition: own continuation target break confirms proposed direction
  (BOS); close through fixed Transition invalidation before BOS is Failed
  CHoCH, restores last confirmed direction with new ordered protection.
- Any other eligible selected-reference break is Reference Break (optional
  chart overlay, off initially). Updates only active progression; no
  primary phase/direction/protection mutation or promotion.
- Primary protection has priority, then independent continuation target,
  then active reference. Consume all crossed active references. No same
  close admission/consumption, no wick-only break, no historical replay.
- First eligible continuation selected turn from the phase's initiating
  candle or later becomes target. Initial/transition target is fixed until
  primary break; smaller subsequent references cannot confirm that phase.
  Confirmed phase uses responsive newest eligible continuation target and
  retains old intact targets as context; not a BOS of an old outer range.
  Selected-turn qualification is provisional and may miss actual absolute
  impulse extrema; no forced replacement or expiration. This is a deliberate
  compromise: primary transitions may remain unresolved for long periods,
  while reference progression continues. Audit both clocks separately.
- Protection is exact ordered opposite parent wick after broken reference
  through confirming candle; no invented tick ordering. Missing ordered
  geometry invalidates primary state, consumes crossing and reports a
  diagnostic, not fabricated normal BOS/CHoCH. Context retains only
  outermost intact retired level each side. No full multiscale hierarchy.
- New evidence is available only at selected turn confirmation; V1 admission
  rejects turns already close-broken since origin. Data gaps reset all.

Select Adaptive SMC V2 Fine (start here), Medium or Coarse. Initial/Transition
levels visibly distinct; Reference Breaks hidden by default, separate
toggle. V1 remains available unchanged. Compare same 15M/4H dates and
replay cutoffs, especially screenshot sequence and prior frozen windows.
Check no ordinary CHoCH prior to first BOS, no transition CHoCH duplication,
reference-only breaks leave protection intact, valid transition BOS or
Failed CHoCH. Audit primary vs any-reference intervals, initialization,
transition occupancy and missed qualification. Do not infer external/internal
hierarchy or research acceptance.

Run:
```sh
cd backend
uv run --locked python -m unittest discover -s tests -v
PYTHONPATH=src uv run --locked python -m research_poc.smc.adaptive_lifecycle_workspace --profile fine
# optional --profile all
cd ../frontend
npm test
npm run build
```
New tests and configured data need local execution; no acceptance claim.
