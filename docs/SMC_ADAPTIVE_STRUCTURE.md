# Adaptive SMC progression V1 — checkpoint 14

The user reviewed the selection-only paths: fine and medium look plausible,
coarse may be too large, but SMC events are needed for comparison. Checkpoint
13 passed 302 backend / 62 frontend tests, production build and all three
full-history selection audits on the configured data. Preserve the existing
paths, profiles, prior candidates and dataset identities.

## Semantics (experimental)

All three new modes use exactly the existing adaptive PW selection path.
The event engine is downstream; it never changes selected swings or scale.
Each timeframe is independent, with completed parent-close confirmation.

- A selected high/low becomes an active reference at selection availability,
  provided no completed close since its origin already crossed it. Late
  crossed turns remain visible in the path and counted, not backdated.
- Evaluate old eligible references and proven protection before admitting
  the current close's selected evidence. Strict close through an eligible
  level, not touch or wick, consumes it. At most one event per timeframe
  and close; actual protected-level breach takes priority over a nearer
  selected reference breached at the same close.
- First break is initialization, same-direction break is active BOS;
  opposite-direction break is active CHoCH. CHoCH through a selected
  reference rather than Strong is explicitly labeled rCHoCH; it does not
  assert breach of old Strong. A reversal before continuation BOS is
  transition; opposite break of transition protection is Failed CHoCH.
- Promote the actual most extreme ordered opposing parent wick after the
  broken reference through the confirmation candle, exact source minute.
  Strong changes only at a break. Protection on initialization/CHoCH is
  provisional; continuation confirms direction. Intraparent ordering is
  limited to observed wick source minutes, no inferred tick order. If a
  genuine crossing has no ordered opposing wick, count it, consume crossed
  references and reset directional state without fabricating protection or
  emitting a normal structural event.
- Active same-side reference may be superseded by a newer eligible selected
  turn. Active continuation target is displayed as Weak; the other selected
  reference is Reference High/Low, not automatically Strong. A superseded
  intact level or prior protection is retained as context (outermost per
  side); actual close breach clears it. The envelope is not a separate
  external BOS state or complete historical level ledger. Its levels are
  explicitly labelled Context, never silently relabelled as broken.
- Retire unconsumed active references originating no later than the broken
  reference into context. Gaps reset path and structure under existing policy.
- No arbitrary time expiry, no additional filter, no changes to selection
  parameters, no retroactive event, no claims of universal SMC correctness.
  Active BOS inside context is not an external BOS of that older range.
  Full nested external/internal and primary-context promotion remain open.

## Validate

Select Adaptive SMC Fine / Medium / Coarse on the chart. Path, raw PW,
Strong/Weak/Reference, retained Context and events are independently
inspectable. Compare on identical cutoffs with selection-only and V12.1.3.
Start with 4H fine and medium. Inspect original screenshot period and
previous frozen windows 2021-05 through 2021-09, 2026-02 through 2026-05,
2026-06 through 2026-09, and 15M 2023-08 through 2023-10.
Audit counts, late crossed references, protection vs reference CHoCH,
supersession, context breaches, selected path equality and event gaps.

```sh
cd backend
uv run --locked python -m unittest discover -s tests -v
PYTHONPATH=src uv run --locked python -m research_poc.smc.adaptive_structure_workspace --profile all
cd ../frontend
npm test
npm run build
```

No configured-history or frontend build verification in the implementation
environment. Research acceptance remains false.
