# Internal Structure candidate v1 — checkpoint 6

2026-12-08. User visually reviewed PW and minute-informed PW and authorized moving to structural qualification, using ordinary PW first and comparing both inputs with identical rules. The preceding Mac checkpoint passed 228 tests and reproduced the minute-informed audit. V12.1.3 and all existing swing detectors, datasets, dependencies and workspace are unchanged. This is a research candidate, not an accepted SMC specification.

## Scope and rule choices

Separate per-timeframe state machine consuming finalized alternating PW or minute-PW swings; 15M and 4H run independently for now. No external Swing Structure or multi-timeframe coordination. No arbitrary ATR, percentage, depth, duration, or break buffers. Strict price comparisons. The geometric swing remains an observation, not an automatically protected point.

* Initialization: retain eligible high/low targets from finalized swings and wait for the first subsequent completed close strictly beyond one, with an opposite extreme already observed before that close. No initial trend from a pivot alone. Establish actual protection and record an initial_break diagnostic, not a continuation BOS.
* In confirmed bullish/bearish structure, freeze one qualified continuation target (Weak High/Low). The target must be opposite the protected side, beyond the protected price in the trend direction and causally available. Track the most extreme observed opposite wick after the target source minute. Include later wick observations through the breakout candle, provided pullback evidence was already present before this close. For the origin candle itself only count its opposite wick if its source minute is strictly later than the target source minute. This uses observed extrema; it is not complete tick-order reconstruction. Exact ties retain earliest observation.
* BOS: first eligible completed close strictly beyond a prior target, with prior pullback evidence. Promote the exact tracked opposite extreme to Strong Low/High at that close. Protection provenance includes event ID. A wick penetration or equal close alone does not consume the target. Subsequent target eligibility requires a source later than both the consumed target and new protection. An unbroken previously finalized swing may be activated after the break only if it satisfies this floor; no retroactive eligibility.
* CHoCH: strict close through existing protection, retire it and previous continuation target. Enter transition in the opposite direction without fabricating new protection. While unprotected, either side can qualify a new cycle; a continuation in transition direction is BOS, while opposite re-establishment is an initial_break diagnostic, not a second CHoCH against nonexistent protection. This policy is provisional and should be reviewed visually.
* New swing observations cannot trigger a structural break on the same close that qualifies them. If already close-broken at availability, retain the raw swing but do not activate it; report diagnostic. One structural event per parent close even if minute-informed PW emits two swings. If prior target is crossed with no previous pullback evidence, retire it without BOS and report diagnostic.
* Missing/incomplete/no-trade observations clear segment state under inherited conservative policy. No future data or retrospective source quality as input. Both methods use precisely the same qualification logic and completed-parent-candle close.

The choice of frozen targets, initial/re-establishment diagnostic, transition, protection origin on confirmation candle, and parent-close eligibility are explicit experimental formalizations of common SMC concepts, not universal standards. A frozen internal target may still leave smaller movements unclassified. The machine retains contiguous segment candles for provenance/suffix scans; memory is not bounded independently of history length. Optimize after semantics are accepted. Do not imply exact old Pine parity or profitability.

## Full-history independent audit

Reconstructed the 3,714,122 uploaded source minutes, checked supplied checksums, derived V2-style 247,609 15M and 15,476 4H buckets with traded-price geometry and earliest wick provenance. Used existing exact relative/minute-PW detectors with equivalent CompletedCandle and Swing contract excerpts. Not the installed-store run or a fingerprint-equivalence proof. Evaluated both inputs at each boundary. Separate audit reconstructs expected prior eligible break and exact opposing extreme for every event, verifies no protection updates without a break, no same-close level eligibility and no fabricated transition protection. All checks passed.

| TF | Input | BOS | CHoCH | initial/re-establish | Confirmed rows | Transition rows | Unresolved rows |
|---|---|---:|---:|---:|---:|---:|---:|
| 15M | PW | 5362 | 2793 | 1468 | 201195 | 46305 | 109 |
| 15M | Minute PW | 5807 | 2990 | 1602 | 202082 | 45425 | 102 |
| 4H | PW | 415 | 198 | 104 | 12405 | 3059 | 12 |
| 4H | Minute PW | 451 | 218 | 116 | 12448 | 3016 | 12 |

Exact shared break identities (including initialization diagnostics): 8,527 on 15M and 590 on 4H; all shared events agree in promoted protection geometry or both have no promotion. PW-only 1,096/127 and minute-only 1,872/195 respectively. Minute input yields 4,474/327 already-close-broken swing diagnostics. Discontinuity observations 33/1 for both. High re-establishment counts warrant visual review; do not optimize event frequency or claim labels are semantically correct merely because invariants pass. Source acceptance still pending.

## Reproduce

From backend after pulling experiment/smc-structure:
```sh
uv run --locked python -m unittest discover -s tests -v
PYTHONPATH=src uv run --locked python -m research_poc.smc.internal_audit --timeframe both --minute-informed
report=$(PYTHONPATH=src uv run --locked python -m research_poc.smc.internal_study --timeframe 15m --start 2024-05-01 --end 2024-05-08 --minute-informed)
open "$report"
```
For 4H use --timeframe 4h --start 2021-07-16 --end 2021-08-27. The flag includes both inputs; without it only PW runs and no minute scan. Full prefix processed, display window up to 1500 aligned UTC slots. Standalone inspection HTML, not main POC integration or training dataset. Default PW, optional raw swing overlay, dashed green/red iBOS/iCHoCH, active Strong/Weak, cutoff step, clickable price/provenance and optional neutral initialization diagnostics. Offscreen levels remain in state summary. Entire display period embedded in local report; no blind-trial claim. No historical Strong/Weak lifetime lines yet; active levels reflect selected cutoff. Do not commit generated HTML.

12 new isolated tests passed, plus 24 existing minute-PW and swing-review tests (36 total isolated tests). New code/test Git blob hashes verified. Browser JS syntax checked, paginated synthetic report and prefix equality verified; actual Mac full suite (expected 240), configured-store audit and browser visual inspection still pending. Tests validate internal rules, not correctness of the rules themselves.

Next: inspect visual BOS/CHoCH placement, exact protection origins, strong/weak lifecycle, long internal ranges and transitions/re-establishment; select detector using structural outputs. Then define and implement independent Swing Structure with continuous Internal context. No FVG/liquidity/OB, strategy, model, or final dataset release until accepted.

## Superseding review — checkpoint 7
User rejected v1 visual coverage. Frozen targets suppress internal breaks, and opposite re-establishment labeled initial_break hides direction changes. Preserve v1 as comparison only. See [candidate v2](SMC_INTERNAL_STRUCTURE_V2.md).
