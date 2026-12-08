# Experimental SMC swing study — checkpoint 1

The user now authorizes separate Python structure development while retaining V12.1.3 as an immutable comparison candidate. Exact old Pine parity and source-quality acceptance remain unresolved. Do not use this experiment for training yet. No BOS, CHoCH, Strong/Weak promotion, liquidity, FVG, order blocks or strategies implemented here.

## Method and sources

- [ICT 2022 Mentorship Episode 12](https://www.youtube.com/watch?v=8GkQfdAXZP0), [lecture transcript](https://pickscribe.com/v/8GkQfdAXZP0), [lecture notes](https://edgeofict.com/learn/mentorship-2022/2022-ict-mentorship-episode-12): classical geometric nested swings. ICT also uses imbalance rebalancing in defining intermediate-term swings; that part is explicitly deferred. The experiment implements the geometric subset, not complete ICT methodology.
- [CMC Funded market structure](https://cmcmarketsfunded.com/academy/smart-money-concepts/market-structure/): three-bar geometry plus a later close through the originating candle's opposite extreme is one practitioner interpretation. Search extracts were accessible; full article/lecture notes pages could not be reopened during this implementation. No universal SMC standard or profitability claim.
- [Trading Hub valid pullback](https://tradinghubsmc.com/smc/identifying-a-valid-pullback): separate previous-candle wick violation convention. Not yet implemented as a complete swing detector. Compare separately before adopting.

Two candidate methods in smc/swings.py:
1. three_bar: a central candle with strictly higher high than both neighbors is STH; strictly lower low is STL. Apply the same geometry to consecutive same-side qualified swings for ITH/ITL, then LTH/LTL. Right-hand swing must be known before hierarchy promotion. Opposite-side alternation is not imposed; these are geometric observations, not protected structural points.
2. close_confirmed: same initial geometry, additionally require a later completed close below origin candle low for high or above origin candle high for low. New same-side raw candidate replaces pending candidate; strict extension beyond candidate extreme cancels it before evaluating close. These are explicit conservative experiment choices, not a sourced universal SMC rule. Simultaneous extension and close is not resolved by guessing intrabar order.

Both use exact price units, actual wick source minute, separate origin/availability and rank-specific previous same-side HH/LH/HL/LL/EQH/EQL. Initial H/L has no predecessor. Equal adjacent highs/lows do not qualify under strict fractal rule; nonadjacent equal confirmed swings classify EQH/EQL. Plateau handling is open; exact equality is not a volatility tolerance. Outside bars may be both high and low; ordering of output does not imply intrabar path. Missing, incomplete or entirely inactive timeframe bars reset geometric evidence and segment; provisional conservative policy pending research source review. No retrospective flags used in decisions. No ATR, percentage, duration/depth or price buffer threshold. Three-candle geometry and rank count are documented methodological choices, not claims of parameter-free market truth.

## Visual study

From backend with existing local dataset configuration:
```sh
PYTHONPATH=src uv run --locked python -m unittest discover -s tests -p test_smc_swings.py -v
report=$(PYTHONPATH=src uv run --locked python -m research_poc.smc.study --timeframe 15m --start 2024-05-01 --end 2024-05-08)
open "$report"
```
For 4H use --timeframe 4h --start 2021-05-01 --end 2021-09-01. Dates UTC, aligned to timeframe, end exclusive. Display at most 1500 slots; process full available prefix from first stored candle through endpoint in bounded pages, so changing display start does not reset detection. Both methods evaluated on identical inputs. HTML generated in local temporary directory; never commit generated reports. Report controls: method, rank, density, HH/HL/LH/LL/EQH/EQL, cutoff slider and step, clickable label exact provenance. Green/red candle colors; high red/low green labels distinguish geometry only, not bias or protection. Highest-rank display is a projection at current cutoff, not a rewrite of earlier emitted events. This is separate lightweight browser study, not integration into the existing TradingView-style main workspace. Entire selected display period is embedded in HTML; future observations are hidden by the cutoff display, not secured from inspection; not for blind trials or feature export. Provisional source status shown but detailed per-candle source flags not drawn.

## Verification and remaining work

13 isolated Python tests passed on Python 3.13.5 against exact CompletedCandle contract excerpt. Three tested files match staged Git blob hashes. Inline browser JS syntax check passed (Node); actual browser and full Mac suite/real market run not executed. No new dependencies or existing engine/API/frontend code changed. Existing 167 backend tests + 13 new expected if original baseline remains unchanged.

Visual review: compare both methods on quiet, volatile, trending, ranging and nested markets, identify missing plateau swings, excessively noisy pivots, delayed qualification, and cases where hierarchy fails to capture actual meaningful pullbacks. Record timeframe, UTC bar/source, observed vs expected swing, and cutoff before/after. Next increment: source-grounded candle-based pullback candidate and visual integration into main POC once geometric semantics reviewed. Only after swing validation, formalize internal/external Swing Structure, BOS/CHoCH and protected Strong/Weak with standard SMC terminology. No custom Failed CHoCH default, no invented Major/Local labels. No fixed magnitude thresholds without evidence and approval.

## Checkpoint 2 — alternating pullback swings (2026-12-08)

User observed consecutive same-side highs/lows in both geometric hierarchy displays. Raw fractal observations can legitimately do this; a selected swing-leg sequence cannot within one uninterrupted segment. Preserve both old methods unchanged as raw comparison studies. New default visual candidate is Alternating pullback swings.

The new Python PullbackStudy uses one active leg, no ATR or minimum price/depth/duration threshold. Initialization: wait for a completed candle that strictly extends only one side of the preceding candle; no synthetic first pivot. Anchor is the active leg's most extreme candle. For an upward leg, a strictly higher high updates that anchor; absent an extension, a subsequent wick strictly below the anchor candle's low finalizes its high and starts a developing low on the triggering candle. Mirror for a downward leg. Equal extreme retains the earliest anchor; touching the opposite wick does not qualify. If a candle both extends the active extreme and violates the old opposite wick, update the anchor but defer reversal and flag that observation; no assumed intrabar path. This anchor-wick policy is an explicitly selected experimental interpretation of candle-based valid pullback, not an assertion of a universal SMC standard. It can miss turns on outside bars or small pullbacks inside the anchor range. Future review can use available 1M ordering where it actually resolves the ambiguity.

Emit only immutable alternating finalized swings, with exact price, origin/source minute, trigger candle, breached wick and availability. HH/HL/LH/LL/EQH/EQL compare finalized same-side points within each segment. Missing/incomplete/inactive candle resets the segment (provisional inherited policy); no artificial connecting leg across gaps. Only the developing endpoint may move. No rank promotions or independent Internal/Swing mapping in this candidate yet. Rank filter disabled when selecting it. Do not call these points LTH/STH or protected Weak/Strong. BOS/CHoCH remains deferred.

Visual report v2 defaults to Alternating pullback swings, shows HH/HL/LH/LL, optional connected finalized legs and hollow developing endpoint, plus outside-bar deferral status at exact replay cutoff. Click confirmed label to inspect breached wick and trigger. Candidate snapshots are recorded per visible completed bar; gap cutoffs have no current state. Old reports must be regenerated. Read-only HTML study remains separate from main workspace, no stored dataset or reference engine changes.

10 new isolated tests passed on Python 3.13.5 (minimal equivalent candle/swing contract excerpts); exact tested detector and test Git blobs verified. Tests include extension, retained lower high, genuine intervening pullback, equality, outside/inside candles, discontinuities, 4H clock, classification, mirror and prefix invariance over seeded random sequences, order checks. Expected full suite 190 based on prior baseline; actual configured-market and browser regression still requires Mac validation. No new dependencies.

Repeat the original 15M/4H report commands and compare same windows. Review real pullbacks, excessive noise, long anchor-range suppression and outside-bar deferrals. Alternation alone does not establish correct SMC structure. No research acceptance or training release.

## Checkpoint 3 — separating extreme and pullback reference (2026-12-08)

User identified long empty structure after a large wick on the 4H July–August 2021 chart, and noisy small swings on 15M. Root cause: the v2 extreme candle's opposite wick is frozen until extension/reversal, so a very wide candle may block otherwise meaningful corrective moves. Retain v2 as a separate candidate. Add previous_wick and previous_close experiments: test against the immediately preceding completed candle's opposite wick, while preserving the actual active-leg extreme. Wick variant uses strict penetration; close variant requires strict close beyond the reference. No ATR, depth, duration or percentage threshold. Equality is not penetration; earliest equal extreme retained. Extending active extreme takes priority over opposing penetration (outside ambiguity flagged); no inferred same-bar path. Startup waits for one-sided extension. Gap/incomplete/zero-trade reset policy unchanged and provisional. Monotone queues retain true opposite extreme in all completed observations after the active origin, including ones preceding reversal qualification. When reversal qualifies, select the extreme of that suffix as the next developing endpoint and retain observations after it. Final event includes actual origin/source, reference candle, breached price, trigger and availability. One finalization per observation; prefix-safe. These are experimental candle-relationship rules, not complete SMC methodology. The previous candle rule can overselect inside-bar fluctuations; outside bars can still defer a valid turn, and the first orientation may omit early extrema. Neither variant alone establishes swing versus internal significance or resolves all market cases. Do not promote them to protected levels yet.

### Independent raw-history diagnostic

Reconstructed all 3,714,122 uploaded source minutes (all supplied source hashes matched) into 247,609 15M and 15,476 4H buckets, exact cents, UTC buckets, trade-aware geometry and earliest tied wick minute, independently using pandas. This was not a run against the installed Mac Parquet store or a verified fingerprint equality test; no raw/derived bytes changed. 247,576 and 15,475 usable rows respectively. Full scan evaluated all three alternating candidates and independent audit checks passed provenance, chronological ordering, strict break evidence, alternation, price geometry and classifications. Results:

| Interval | Method | Events | Longest gap between confirmations | Max origin-to-availability | Outside deferrals |
| --- | --- | ---: | ---: | ---: | ---: |
| 15M | extreme anchor | 64551 | 284.25 h | 282.75 h | 13849 |
| 15M | previous wick | 84839 | 7.25 h | 3.25 h | 20117 |
| 15M | previous close | 46541 | 10 h | 8 h | 15347 |
| 4H | extreme anchor | 3503 | 912 h | 396 h | 841 |
| 4H | previous wick | 5209 | 80 h | 64 h | 1393 |
| 4H | previous close | 2533 | 196 h | 104 h | 990 |

Earlier exploratory metric counted only boundaries before the next confirmation, giving gaps shorter by one bar; table uses actual inter-confirmation intervals. In [2021-07-26, 2021-08-13) UTC 4H origin range, counts 0 / 40 / 18. Both new methods retain 48168.60 high at 2021-07-26 00:00, known 12:00 that day (wick) / 00:00 next day (close). Longest v2 gaps: 15M 2023-08-17 20:00 to 2023-08-29 16:15; 4H 2021-12-03 20:00 to 2022-01-10 20:00. These diagnostics are not labels of invalid structure or proof that more events are better.

### Review and reproduce

Visual study v3 compares five methods. Previous wick default; previous close and v2 extreme-candle alternatives; two original raw hierarchy methods preserved. Candidate state and confirmation reference inspected at cutoff. Same CLI as before; regenerate HTML. From backend:
```sh
PYTHONPATH=src uv run --locked python -m research_poc.smc.swing_audit --timeframe both
report=$(PYTHONPATH=src uv run --locked python -m research_poc.smc.study --timeframe 4h --start 2021-07-16 --end 2021-08-27)
open "$report"
```
Audit validates all finalized events and emits histograms, counts, outside deferrals, max confirmation delay, longest ten intervals with prices and UTC boundaries, explicit startup/tail/gap segments. No automatic detector selection. 14 new isolated tests (11 detector + 3 audit), 10 prior pullback tests also passed on Python 3.13.5 against existing exact detector and equivalent contract excerpts. New files matched staged Git blobs; inline JS parsed successfully. Full Mac suite expected 204 tests, real configured-store audit/browser verification pending. Source acceptance still open. V12.1.3, prior candidates, datasets, dependencies and main workspace unchanged.

Next: visual review on known sparse/dense periods, decide which rule provides appropriate base price-action legs, resolve inside/outside/plateau behavior and startup; develop explicit Internal vs Swing structural qualification so extra minor turns do not become external. No custom timeout/reset for long ranges, no BOS/CHoCH until this is accepted.

## Checkpoint 4 — PW edge-case review
PW preferred by user; PC retained. See [Internal/Swing design and audit](SMC_INTERNAL_SWING_DESIGN.md) for full-history comparison, 1M crossing diagnostics, new CLI and outstanding decisions. Both detectors remain unchanged pending resolution policy.

## Checkpoint 5 — optional minute-informed PW
Checkpoint 4 Mac verification passed (216 tests, exact audit match). Add separate conservative minute-informed outside-bar candidate and report flag --minute-informed. Original PW stays default. See [design and results](SMC_INTERNAL_SWING_DESIGN.md#checkpoint-5--minute-informed-pw-candidate). 12 new isolated tests passed, full reconstructed-history audit passed, configured-store and visual acceptance pending.
