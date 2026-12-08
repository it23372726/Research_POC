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

## Checkpoint 5 — minute-informed PW candidate

User's Mac checkpoint 4 passed all 216 tests and reproduced the independent PW/PC overlap and first-crossing audit exactly on the configured dataset. Canonical 4d985c1c093ead39be100f0931196495ee2c1e33f426bceb086380c62ed0d265, derived V2 8c713e899e1308bb3b58c9e1bcd665f1bceebaf9c6264c75039a41e8b203a511. Source status remains pending_source_review.

New independent candidate in smc/minute_pw.py; baseline PW/PC untouched. Only active outside bars are eligible for an override. Require full 1M coverage, exact V2 trade-aware OHLC, wick-source and trade-count reconciliation, and strict separation of ALL traded-minute upper and lower crossings, not merely different first-crossing minutes. In an upward developing leg:
- All upper crossings before all lower crossings: finalize the newly extended high, then track the actual low of the outside candle.
- All lower crossings before all upper crossings: finalize the old high, select the actual lowest post-origin extreme up to the outside candle (including preceding suffix evidence), finalize that low against the old active high, then track the new high. Mirror for a downward leg.
- Interleaved crossings, same-minute first crossings, incomplete or mismatched minutes, missing evidence, unresolved startup: retain ordinary PW policy. No tick path is invented. Equal extremes retain earliest source. This is an experimental parent-candle interpretation, not a standard SMC rule or proof that every added swing is valid.

One parent candle can produce two finalized events, both available at its close. Order events by source minute and retain distinct side/price/origin/availability/crossing evidence. Never publish an intrabar decision. No modification of BOS/CHoCH, protection, data, reference engine or main workspace. No claim of exhaustive intrabar reconstruction. Ordinary bars retain baseline PW logic on the candidate's own state, so later differences can occur even outside override bars.

Full independent raw-history reconstruction (same 3,714,122 source minutes and supplied hashes as checkpoint 4) and candidate audit:

| TF | Rows | PW swings | Minute-PW swings | Shared exact geometry | PW-only | Minute-only |
|---|---:|---:|---:|---:|---:|---:|
| 15M | 247609 | 84839 | 105870 | 84471 | 368 | 21399 |
| 4H | 15476 | 5209 | 6653 | 5166 | 43 | 1487 |

| TF | Ordinary | Lower then upper | Upper then lower | Interleaved fallback | Same-minute fallback |
|---|---:|---:|---:|---:|---:|
| 15M | 227302 | 9070 | 8845 | 2223 | 169 |
| 4H | 14071 | 543 | 629 | 230 | 3 |

Counts are from the new candidate's own evolving state, not the baseline PW probe list. Ordinary includes startup/gap and all bars not requiring a minute override. No incomplete or mismatching active override probes in the independent run. Exact source minute/price provenance, parent-close availability, chronological source order, alternation and positive leg geometry passed across the reconstructed history. This does not establish SMC semantic correctness. Retained PW geometry 99.57%/99.17%; the minute candidate adds about 25%/28% swing count. Additional turns may be unwanted lower-timeframe detail.

12 isolated new tests passed, as did 12 existing swing_review tests, on Python 3.13 with equivalent contract excerpts and existing detector/review code. Tests cover both crossing orders, same-minute/interleaved/missing/no evidence fallbacks, ordinary matching, discontinuity, cursor, prefix invariance, mirror symmetry and completed 4H confirmation. Both tested new file Git blob hashes verified. Visual study v4 has optional --minute-informed; original PW still selected by default. Inline JavaScript syntax checked, but Python study integration and actual browser on configured Mac not executed here. Same-parent marker connections can be vertical; inspect exact source and crossing minute via label. Original raw methods remain. No new dependencies.

Reproduce from backend:

```sh
uv run --locked python -m unittest discover -s tests -v
PYTHONPATH=src uv run --locked python -m research_poc.smc.minute_pw --timeframe both
report=$(PYTHONPATH=src uv run --locked python -m research_poc.smc.study --timeframe 15m --start 2024-05-07 --end 2024-05-08 --minute-informed)
open "$report"
```

Expected full test total 228 if prior 216 baseline unchanged. For 4H report use --timeframe 4h --start 2021-07-16 --end 2021-08-27 --minute-informed. Minute scans are sequential through the requested endpoint, not arbitrary per-bar fetches. Reports may require substantially more local reads than previous reports. Generated HTML remains inspection only. No retrospective quality annotations are model inputs.

Next acceptance: compare ordinary and minute-informed PW on 15M and 4H, especially two finalized swings on one outside candle, missed baseline-only swings and replay boundaries. Choose base for continuous Internal Structure only after visual review. Preserve independent Swing context and do not equate detector sensitivity with structural significance. Then implement structural qualification and Internal BOS/CHoCH with genuine Strong/Weak lifecycle, keeping external Swing independent. No arbitrary magnitude threshold or elapsed-time reset introduced.

## Checkpoint 6 — first Internal Structure candidate
User approved moving beyond swing-only work after checkpoint 5 target tests and audit. See [Internal Structure candidate v1](SMC_INTERNAL_STRUCTURE_V1.md) for exact implemented rules, independent audit, comparison and provisional policies. External Swing qualification and multi-timeframe mapping remain future work.

## Revised order — checkpoint 8
User explicitly chooses external-first after rejecting both internal candidates. Continuous internal detection remains the eventual contextual goal, but first establish and visually accept 4H/15M Swing Structure. See [Swing Structure candidate v1](SMC_SWING_STRUCTURE_V1.md).
