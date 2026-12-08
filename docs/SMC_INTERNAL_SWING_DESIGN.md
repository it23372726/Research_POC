# Internal and Swing Structure — proposed specification and edge-case checkpoint

2026-12-08. User prefers PW after visual review, PC retained for comparison. V12.1.3 and all existing candidate code/data unchanged. No BOS, CHoCH or protection implementation in this checkpoint.

## SMC basis and terminology

[LuxAlgo market structure](https://luxalgo.netlify.app/luxalgo-toolkits/price-action-concepts/market-structures/) and [SMC indicator](https://www.luxalgo.com/library/indicator/smart-money-concepts-smc/) distinguish Internal and Swing Structure tracked simultaneously. [ICT 2022 episode 12 lecture notes/transcript](https://edgeofict.com/learn/mentorship-2022/2022-ict-mentorship-episode-12) describe nested swing significance; ICT also uses imbalance rebalancing, deferred here. These are practitioner conventions, not a standardized formal SMC specification. No mandatory algorithm or mapping of 4H Internal to 15M Swing established by these sources.

## Proposed architecture, not yet implemented

Continuously detect detailed price-action legs from the entire available chronological history. Maintain Internal Structure and Swing Structure as distinct causal roles. Do not restart the internal detector at every change of external range. Annotate its current relationship to the external leg/range using only the Swing Structure context available at that decision. Never backfill historical feature rows with a range that qualifies later. Preserve exact origins and availability; a later promotion or range membership change is a new record. External boundaries can remain valid while multiple internal cycles occur; neither internal CHoCH nor local BOS alone must erase external protection. When external BOS/CHoCH occurs, change external context without deleting internal history. Before both external levels exist, internal analysis may proceed with external context unresolved. During developing impulse, do not invent a Weak boundary simply to contain internal moves. Range membership (price and time) is context, not sufficient structural qualification. Separate timeframe from significance: 15M Swing may serve as lower-timeframe evidence for 4H Internal, but does not automatically equal it; evaluate same-timeframe PW-based hierarchy and cross-timeframe evidence separately. Use completed 4H close for 4H break confirmation, completed 15M close for 15M; lower-TF observations may support geometry and order, not premature higher-TF confirmation. Established terminology, green/red directional events, solid Swing and dashed Internal drawing convention. No arbitrary minimum depth, ATR, percentage or timeout. Candidate rules for pullback qualification, promotion, break eligibility and Strong/Weak lifecycle need explicit specification and visual regression cases before adoption.

## Read-only edge-case audit

New swing_review CLI compares PW and PC by exact side, origin candle, wick-source minute and price (availability compared separately). It records actual PW deferral thresholds before processing the candle, then uses a chronological scan of canonical 1M data for first strict upper/lower crossings. Only traded minutes participate; require full slot coverage and reconcile V2 OHLC, earliest wick source and total trades. Distinct-minute first crossings give their order, not complete intrabar path. Same-minute crossings conservatively unresolved; no inference from final wick-source order. Classify extension-first, reversal-first, startup outside and missing/mismatch. No changes to PW, no event inserted retrospectively. Any eventual minute-informed variant must specify same-bar multiple reversals, finalization availability and how to retain alternation; separate version and causal tests required.

Independent raw reconstruction of uploaded 3,714,122 minutes, all supplied source hashes checked, exact cents recovered with integer-distance check; 247609 15M and 15476 4H buckets. Existing PW event totals reproduced. Not an installed-store fingerprint comparison.

| TF | PW | PC | Exact shared | PW only | PC only | Shared same availability | PW earlier | PC earlier |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 15M | 84839 | 46541 | 46064 | 38775 | 477 | 32055 | 14007 | 2 |
| 4H | 5209 | 2533 | 2470 | 2739 | 63 | 1555 | 915 | 0 |

PC not subset; exact geometry coverage 98.98% and 97.51%. Synthetic counterexample retained. No assertion PC-only swings are wrong or that more labels are better.

| TF | Extension first | Reversal first | Same minute | Startup upper first | Incomplete/mismatch |
|---|---:|---:|---:|---:|---:|
| 15M | 10985 | 8966 | 165 | 1 | 0 |
| 4H | 713 | 677 | 3 | 0 | 0 |

All 21510 PW deferrals accounted for, 21342 have distinct-minute first crossings, 168 unresolved by this conservative definition. Does not prove each reversal-first candle contains a valid finalized swing; results are evidence for a future policy. Source quality remains provisional.

## Reproduce and inspect

From backend:
```sh
uv run --locked python -m unittest discover -s tests -v
PYTHONPATH=src uv run --locked python -m research_poc.smc.swing_review --timeframe both
```
Option --comparison-only skips the 1M scan. The full CLI reads bounded pages from configured V2 and canonical store; may perform many reads. Read-only JSON stdout, no dataset modification. 12 new isolated tests passed using exact existing relative detector and equivalent domain excerpts; two new file blob hashes verified before commit. Full Mac suite expected 216 tests, configured-store CLI not run here. Prior plateau/inside, startup and outside tests are complemented, not exhaustive. Next: inspect unmatched cases and design minute-informed alternative and hierarchy. Do not freeze the final detector prematurely or implement a custom timeout. No retrospective quality flags as model features, no FVG/liquidity/OB or strategies yet.
