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
