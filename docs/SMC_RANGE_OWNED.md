# Range-owned SMC V1 — checkpoint 16

User rejects adaptive SMC V2 after observing bullish BOS at a lower high
and Weak moved to a later LH. Return to the existing fixed-boundary
Swing Structure PW and Minute PW engines. V12.1.3 remains an unchanged
standalone baseline; its artifact-backed pipeline is not a PW engine.
A V12-specific range adapter is deferred rather than misrepresenting a
PW child as a V12 child.

## Four layers and ownership

- Run one continuous unchanged ExternalStudy per timeframe, independently
  on 4H and 15M. Parent output (events, strong/weak, impulse, base swings)
  must be identical to its standalone candidate. Parent BOS promotes its
  eligible pullback extreme, never the old historical Strong.
- When both Strong and Weak are qualified, create stable range ID from
  segment, method, timeframe, levels and qualification clocks. The child
  starts no earlier than the next completed parent candle. No retrospective
  child events from the parent Weak origin to qualification.
- Internal engine uses the same ExternalStructure geometry and existing
  continuous PW / Minute PW observations. Restrict observations by origin
  to the child segment, remap only local segment ID. No new sensitivity,
  fabricated geometry or reset of the global detector. Child begins
  unresolved, first break is iInit; provisional invalidation is Initial
  Reset, no ordinary CHoCH until own BOS. Transition protection break is
  Failed CHoCH. Parent baseline classification is not changed.
- Evaluate parent first on every close. Parent break closes its child
  instance, no child event on the parent exit close. New child waits for
  new qualified range. Never update parent from child. Historical events
  retain parent cycle and range ID. Internal levels are separately scoped.
- Containment policy for this candidate: full child candle wick must be
  inside parent range (equality allowed). A wick excursion without parent
  close break suspends/resets the child segment only, leaves parent
  unchanged, and resumes on the next contained candle. No candle clipping.
  This conservative decision can increase reinitialization and must be
  measured. Gaps reset through original data policy.
- 15M Swing continues independently across 4H changes. Each 15M event
  is annotated with the 4H range available at its confirmation close
  (same-close 4H update included). 15M internal resets only on its own
  parent range/containment rules. Not a strict four-level price nesting;
  4H internal and 15M Swing can overlap.
- The child can still freeze in a large range; report internal/parent gaps,
  range activation, containment resets and count of ranges with child events.
  No arbitrary depth recursion or sensitivity tuning.

## POC

Only V12.1.3 full-history and fixed Pine baseline, Swing PW, Swing Minute PW,
Range-owned PW, Range-owned Minute PW and off are visible in the normal
selector. Rejected experiments are preserved in repository/API for
reproducibility, not deleted. In range-owned modes, solid Swing and dashed
internal overlays have four independent layer toggles (4H Swing/Internal, 15M Swing/Internal); the existing timeframe switches also gate each pair. Raw observations and developing extremes are hidden initially when entering the new mode.
No external research acceptance or Pine parity claim.

## Validate

From backend:
```sh
uv run --locked python -m unittest discover -s tests -v
PYTHONPATH=src uv run --locked python -m research_poc.smc.range_owned_workspace --method all
```
Frontend: npm test && npm run build. Start with 4H Range-owned PW on
previously frozen May–September 2021 and February–May 2026. Toggle child
off and compare parent against standalone Swing PW at identical cutoffs.
Then toggle child on; check actual parent pullback Strong, child activation
and resets, 15M independence and visual scale. Repeat Minute PW. Parent
baseline has known limitations and is not independently accepted.
New full suites and configured-history audit require local execution.
