# External Swing Structure candidate v1 — checkpoint 8

2026-12-08. User rejects Internal Structure v2 semantics after visual review despite 249/249 Mac tests and exact configured-store responsive audit reproduction. User explicitly changes development order to external Swing Structure first, then Internal Structure relative to accepted external context. Preserve Internal v1/v2 as unaccepted experiments, V12.1.3 reference, PW/PC/minute-PW and all datasets unchanged.

## Basis and candidate rule choices

[CMC Funded market structure](https://cmcmarketsfunded.com/academy/smart-money-concepts/market-structure/), [JustWolves Internal vs External](https://justwolvestrading.com/learn/smart-money-concepts/internal-vs-external-structure), and [ICT Trading Concepts BOS](https://ictradingconcepts.com/smc/break-of-structure/) describe external swings, smaller internal movements, and close-confirmed meaningful breaks. [Trading Hub valid pullback](https://tradinghubsmc.com/smc/identifying-a-valid-pullback) describes previous-candle corrective evidence. These are practitioner interpretations, not a single universal specification. This implementation formalizes a new experimental selection rule using our existing PW detector; no claim of exact ICT or other vendor replication.

Run independent 4H and 15M external state machines. Ordinary PW default, minute-PW optional comparison. No dependence on Internal v1/v2 event labels or bias. Reuse their generic typed point/level/event records, detector wrapper, pagination and chart layout only.

- Start unresolved. Use previously available finalized PW high/low references, and a strict completed close through a reference with a prior opposing observed extreme after its origin. This establishes direction and actual protection; initial_break is a neutral initialization record, not BOS. No invented initial trend.
- After any confirmed break, track the actual continuation-side impulse extreme beginning with the breakout candle. A developing extreme is not automatically Weak. Maintain a recent finalized opposite-side PW pivot, originating no earlier than the current cycle's break candle, as corrective evidence. A strict subsequent close through that previously known pivot plus an ordered opposite wick after the impulse extreme qualifies the impulse as a Weak level. Same-parent ambiguous ordering without a later observed opposite extreme does not qualify the weak level. Correction reference and qualification close are recorded in snapshot.
- Freeze the qualified Weak target. A wick penetration, equal close, or movement inside the range does not consume it. A later strict close beyond Weak is BOS; promote the most extreme opposing wick after the Weak source minute through that close to Strong. Exact ties retain earliest observation. The qualifying correction need not carry any internal BOS/CHoCH label. This specific correction rule is a candidate, not a universal standard.
- A strict close beyond Strong is CHoCH. Flip external bias explicitly, retire old range and promote reversal protection from the actual opposing extreme after the broken Strong's source through the trigger close. Mark state transition until continuation BOS. This is a deliberate alternative to Internal v1's unprotected transition and hidden re-establishment. The newly promoted Strong level represents provisional reversal protection; transition is not confirmed trend continuation. A subsequent break through that protection is an explicit opposite CHoCH, not a hidden reset.
- At most one structural break per parent candle; swings newly available on the current close can supply references only for later closes. All break/level records carry origin and availability; no retrospective mutation. All extreme selection uses actual parent-candle source minutes; opposite geometry in the same source minute is conservatively excluded. Opposite wick of the confirming candle may be included if strictly after target source, because confirmation occurs at parent close, without claiming tick-level first-crossing order.
- Missing/incomplete/zero-trade observations clear the affected segment under the inherited provisional policy. No fixed magnitude, ATR, elapsed time or numerical pullback-depth thresholds. No invented Local/Major or Failed CHoCH labels. No liquidity/FVG/OB, strategy, or training release.

Known concerns: the corrective pivot selection may be too sensitive or too strict depending on the market; external range freezing is intentional but target choice and long-range stability need manual review. A wick sweep of old protection may lead to a newly promoted Strong level beyond that old price, depending on later close-confirmed BOS. Need visual review of such cases, large wick events, startup, same-parent ambiguity, V reversals, range expansions and reversal protection. The candidate retains contiguous segment history for provenance/selection and is not optimized for bounded memory. External boundaries may remain unchanged for extended periods; internal movements will be classified later, not suppressed from the raw evidence.

## Run and validate

From backend:
```sh
uv run --locked python -m unittest discover -s tests -v
PYTHONPATH=src uv run --locked python -m research_poc.smc.external_audit --timeframe both --minute-informed
report=$(PYTHONPATH=src uv run --locked python -m research_poc.smc.external_study --timeframe 4h --start 2021-07-16 --end 2021-08-27 --minute-informed)
open "$report"
```
For 15M use --timeframe 15m --start 2024-05-01 --end 2024-05-08. Omit --minute-informed for PW only. Full chronological prefix, maximum 1500 displayed slots. External-only report: solid directional BOS/CHoCH, active Strong/Weak, dotted developing extreme, neutral initialization shown by default, raw swing overlay optional, cutoff replay and clickable provenance. Existing internal reports retained. External report reuses shared chart layout by checked substitutions; renderer changes require revalidation. Read-only local HTML; do not commit generated market reports.

Eight new isolated synthetic tests pass against equivalent existing domain excerpts and fixture swing arrivals. Exact engine and test Git blob hashes match locally tested files; shared chart substitutions and resulting browser JavaScript syntax checked. Full configured-store engine/audit/report and Mac tests not yet run; expected 257 tests based on confirmed previous 249. No independently measured new full-history statistics at this checkpoint. The audit checks close evidence, boundary consumption, protection extrema and no hidden bias changes; it has not been executed on full history yet. Source status remains pending_source_review. No research acceptance.

Next: start with external-only 4H visual validation, then 15M. Compare PW and minute-PW on identical ranges. After an accepted external policy, classify Internal Structure continuously relative to causally available external context; do not restart or erase internal history just because external context changes. No downstream extraction until accepted.

## Main POC integration — checkpoint 9
Both candidates are available as separate experimental main-workspace engine selections. Standalone reports retained. See [Swing workspace](SMC_SWING_WORKSPACE.md) for use and limitations. External candidate semantics unchanged.

## Checkpoint 10 — scale selection review
User identifies oversized 4H ranges and missed cycles. Preserve both v1 variants as unaccepted comparisons. See [Swing hierarchy qualification](SMC_SWING_HIERARCHY.md) for selection-only alternatives and measured latency before implementing new break/protection rules.
