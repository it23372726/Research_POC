# Adaptive structural legs V1 — checkpoint 13, selection only

Nested Cycles V1 remains available but was rejected visually for oversized
structural scale. Full history gap audit established that both scopes can
retain identical boundaries and suppress progression for weeks/months.
This experiment extracts legs continuously with no dependency on BOS,
CHoCH, Strong/Weak, parent cycles, direction or existing ranges.

## Operational definition

- Input: ordinary Previous Wick (PW) base swings, confirmed on completed
  15M or 4H candles independently. Retain the exact observed parent wick
  price/source minute. No minute-PW comparison in this first experiment.
- Scale: median of the last 31 strictly positive geometrically ordered
  adjacent raw leg absolute log-price changes, with 15 valid legs required
  for warmup. Current incoming leg is excluded from its own scale.
- Compare three predeclared profiles: fine 1.5, medium 2.5, coarse 4.0 times
  the prior median. These are hypotheses, not accepted definitions or
  tuned parameters; normalized log scale permits comparison across prices.
- After warmup, maintain a developing raw extreme. Same-side extension
  replaces the candidate and clears its counter extreme. On a geometrically
  valid opposite raw observation, track the most extreme intervening
  counter. If the current reversal reaches the current prior scale
  threshold, emit the developing extreme once, at current availability,
  then seed the opposite candidate with the retained counter extreme.
  Do not emit simply because a threshold falls between observations.
- Nonpositive raw legs are not scale samples. Strict origin ordering,
  alternating selected sides, positive selected geometry and immutable
  confirmation. Exact raw origin availability is preserved separately from
  final selection availability. No synthetic bridge pivots, backdating,
  lookahead, forced timeouts, or forced final pivot.
- Reset on incomplete, no-trade or discontinuous data as in PW; no joining
  paths across segments. Warmup is excluded from selected path.
- Limitations: extrema are exact PW observations, not guaranteed absolute
  intra-leg wick extrema when PW misses a turn; scale adapts only as raw
  observations arrive and may lag a regime shift. No directional efficiency
  or overlap criterion in V1: isolate local magnitude first. Profiles need
  manual evaluation; not guaranteed monotonic counts or nested paths.
  This is an adaptive directional-change-like filter over raw swing
  observations, not a new accepted SMC definition.

## Use and validate

Select Adaptive Legs · Fine/Medium/Coarse in the existing workspace.
Chart Layers: selected path and raw PW labels independently, 15M/4H
independently. No BOS/CHoCH/Strong/Weak emitted by these modes.

Run from backend:
```sh
uv run --locked python -m unittest discover -s tests -v
PYTHONPATH=src uv run --locked python -m research_poc.smc.adaptive_workspace --profile all
```
Frontend: npm test && npm run build.

Audit: normalized selected leg magnitudes and prior scales, source-minute
and raw-availability selection delays, counts/fraction, inter-selection
gaps with UTC windows and separate startup/tail gaps. These are selection
diagnostics, not comparable one-for-one with previous BOS counts.
Use 4H May–September 2021, February–May 2026, June–September 2026, and
15M June–July 2020, August–October 2023 and May 2024. Mark expected
medium-scale legs manually on identical chart windows before choosing
a profile. Review missing/extra turns, origin errors and live confirmation
delay; do not optimize for count or maximum gap alone. No structural
event implementation until the path passes visual/causal review.
Research acceptance remains false.
