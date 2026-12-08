# Concurrent structural cycles — checkpoint 12 (experimental)

The user rejects the latest hierarchy-based external Weak selection: the
correct post-BOS impulse top was replaced by a lower high inside the same
range. Preserve all prior engines, including V12.1.3.

## Operational decisions

Two concurrent state machines per completed 15M and 4H candle stream:
external Swing and internal progression. PW is the initial input; minute-PW
is a comparison. Rank-2 evidence is strict same-side base-swing promotion,
not an alternating ranked path or direct assignment of Weak.

- Bootstrap unresolved using prior available rank-2 references (external)
  or base swings (internal). A strict close beyond a reference with ordered
  opposing wick geometry initializes, not BOS.
- After every break, track the actual continuation wick extreme from the
  break candle. Weak remains unqualified until correction evidence.
- Internal Weak: exact developing extreme confirmed as a base swing, or
  a strict close through a prior available opposite base reference from
  the cycle. External Weak: analogous rank-2 evidence or an opposite child
  CHoCH against protection created by a child BOS in the same parent cycle
  and direction; broken child protection must originate inside the parent
  cycle no later than its impulse extreme. Require ordered opposite wick
  after the actual impulse extreme. These are provisional qualification rules.
- Once qualified, Weak cannot be superseded by another swing; Strong cannot
  move without its own structural break. Wick-only penetration or equality
  does not consume a level. BOS promotes exact ordered opposite extreme
  after Weak through confirmation. CHoCH may occur without qualified Weak.
  Transition until own BOS; Failed CHoCH explicitly restores direction
  provisionally on close through transition protection.
- Newly qualified levels cannot break at the same close. Each scope may emit
  one event on the same completed close. Child events retain parent active
  before the close; current state associates child with current parent.
  Parent breaks do not reset child state or rewrite its events.
- Temporal ownership does not guarantee strict price containment. No silent
  child-to-parent promotion: primary external changes only on its own break.
  Large internal progression remains separately visible. Additional persistent
  scale or promotion policy remains unresolved, not silently invented.
- Gaps/incomplete/zero-trade reset both under provisional existing policy.
  If a close invalidates protection but no ordered opposing wick exists,
  reset with explicit diagnostic rather than fabricate a reversal origin.
  Parent extrema do not resolve all within-parent or same-minute ordering.
  No ATR/time/magnitude thresholds, forced expiry, strategy or ML changes.

## Verification and use

Run from backend:
```sh
uv run --locked python -m unittest discover -s tests -v
PYTHONPATH=src uv run --locked python -m research_poc.smc.cycle_workspace --method pw
PYTHONPATH=src uv run --locked python -m research_poc.smc.cycle_workspace --method minute-pw
```
Full configured data, browser inspection and semantic acceptance pending.
Inspect screenshot period, July–August 2021, February–March 2026,
August–September 2026 and May 2024 on 15M. Compare actual reference
ownership, qualification latency, exact extrema, and ages of both cycles.
No source, research or Pine parity acceptance. This is an experiment, not
a finalized definition of SMC.

### Chart integration
Fetch and fast-forward experiment/smc-structure, then run the existing dev script. Select Nested Cycles · PW or Minute PW; solid external, dashed internal. Chart Layers has independent cycle and timeframe toggles; raw swings and developing levels optional. The inspector records consumed/new cycle IDs and parent before close. Historical level lifetimes are not plotted.

### Diagnostic additions
The audit counts Weak qualification reasons once per cycle, maximum origin-open to qualification delay, internal breaks without simultaneous external breaks, maximum child break count per parent, and longest cycle/event intervals. These are structural diagnostics, not a semantic score. Eleven backend regressions and two new frontend tests are included; isolated synthetic checks are not a substitute for the configured-store audit.

### Checkpoint 12 feedback: rejected structural scale
User's configured full history passed 293 backend and 60 frontend tests and production build; both PW/MIPW audits completed. Yet the longest 4H external and internal inter-break gaps are 2692h and 1976h; 15M gaps 1875.75h and 1337.75h respectively. The user rejects the oversized structural scale. Do not tune for increased event count or blindly add more layers. A read-only gap attribution command `PYTHONPATH=src uv run --locked python -m research_poc.smc.cycle_gap_audit --timeframe both --top 3` reports actual UTC windows, initial unqualified duration, time with fixed boundaries, base leg geometry and other-scope activity. Counts exclude the cycle creation and termination candles; legs use only base swings originating after cycle confirmation and available during it. The reported longest cycles include right-censored cutoff and reset cases, so distinguish these from completed inter-break gaps. The diagnostic does not change any structural labels or acceptance state. New diagnostic tests are included but not executed in this environment.
