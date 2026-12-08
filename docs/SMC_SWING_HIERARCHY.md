# Swing hierarchy qualification experiment — checkpoint 10

2026-12-08. User confirms main website integration visually and reports oversized/frozen 4H ranges in both external v1 inputs. A 4H event can legitimately be significant on a weekly chart, but observed long intervals without smaller cycles require scale qualification. External v1 remains unaccepted; preserve both existing external selectors, prior Internal candidates, swing detectors, V12.1.3, datasets and dependency locks. External-first development order unchanged.

## Rule basis and scope

ICT-style same-side geometric hierarchy: a strict middle short-term high above its two neighboring short-term highs qualifies as ITH; mirror for ITL. Repeat on intermediate observations to qualify long-term highs/lows. See [ICT market structure terminology](https://justwolvestrading.com/learn/ict-trading/ict-market-structure) and [Pure Price Action Structures](https://www.tradingview.com/script/EuXueiJN-Pure-Price-Action-Structures-LuxAlgo/). These sources support the geometric hierarchy, not a universal mapping of IT or LT onto a specific timeframe or the implemented alternating path policy. The geometric base uses existing three-bar swing observations. Applying the same strict rank recursion to PW or minute-PW is an explicitly experimental adaptation, not exact ICT replication. Equality is not promotion. Neither rank is declared external ground truth.

The new stage deliberately evaluates **selection only**: no BOS, CHoCH, Strong/Weak, bias, external range or Internal labels. Do not reapply frozen v1 gates before validating the selected scale.

## Alternating selection

Keep raw ranked high/low observations as independent immutable records with their own availability. High and low promotions may arrive out of source order. For the selected rank, wait until the most recent lower-rank high and low source minutes are both strictly beyond an anchor's source (watermark = minimum of the two latest lower-rank sources). This ensures a later promotion cannot insert an earlier anchor into a finalized path. Process safe anchors in chronological source order. For successive opposite-side anchors require positive price-leg geometry. For two same-side anchors select the most extreme already observed opposite **base swing** strictly between their source minutes, with earliest equal tie, provided both legs have positive geometry. This intervening turn retains rank 1 and is not promoted to ITH/ITL or LTH/LTL. Record both anchor source minutes, base evidence availability and actual selection availability. If no valid intervening observation exists, retain the raw ranked anchor but omit it from the selected path; no synthetic wick or invented turn. Opposite ranked anchors in the same source minute remain ambiguous and are not ordered. No chronological gap is bridged. Selected points classify HH/HL/LH/LL against prior selected same-side price within the segment. Finalized selections are never rewritten.

The watermark adds causal delay and can stall if one lower-rank stream stops promoting. Rank promotion itself requires right-side evidence. An anchor may already have been broken when selection becomes available; do not backdate a structural break. The intervening-swing rule is a hypothesis, and may select an undesired lower-rank pullback or omit a legitimate movement whose base observation is missing. No time/magnitude/ATR threshold, forced expiration or unqualified boundary replacement. No claim of exact full intrabar geometry, exhaustive structure, or profit.

## Targeted independent diagnostic

Read Jan–Mar 2026 monthly archives (129,600 minutes, three supplied checksums matched) and reconstructed trade-aware candle geometry with exact integer cents recovered from parsed prices. January is local warm-up; count origins in [2026-02-01, 2026-03-26) UTC with selection/qualification available by March 26. Isolated equivalent geometric/PW base-detector logic, actual new hierarchy source. Not the full dataset prefix, not installed Parquet fingerprint parity. MIPW not independently scanned in this run. Selected sequence alternation, positive leg geometry and parent-close availability checked.

| TF | Input/rank | Ranked | Selected | Intervening base turns | Median origin-to-selection hours | Maximum hours |
|---|---|---:|---:|---:|---:|---:|
| 15M | geometric IT | 618 | 751 | 135 | 1.75 | 8.75 |
| 15M | geometric LT | 158 | 198 | 40 | 6.25 | 23.5 |
| 15M | PW IT | 457 | 555 | 98 | 2.25 | 10.5 |
| 15M | PW LT | 108 | 140 | 32 | 9.5 | 37.5 |
| 4H | geometric IT | 33 | 42 | 9 | 32 | 88 |
| 4H | geometric LT | 9 | 11 | 2 | 140 | 336 |
| 4H | PW IT | 22 | 30 | 8 | 46 | 136 |
| 4H | PW LT | 7 | 10 | 3 | 188 | 340 |

Ranked and selected counts are distinct (selected can include intervening base turns). Delays measured from origin candle open, not exact wick occurrence. These statistics suggest starting visual comparison with IT but do not demonstrate correctness or justify selecting by frequency. Full causal history may differ from local warm-up.

## Main website

Six experimental selections in the Swing hierarchy group: geometric/PW/minute-PW × Intermediate/Long-term. Each independently processes 15M and 4H full history, caches its index in the existing two-entry local backend cache and projects only data available at the requested replay cutoff. Switching among more than two engines can evict and rebuild previous indices. Selected path is default (neutral connected lines, red highs, green lows). Chart Layers has ranked-observation and selected-path toggles; shared markers show combined selected/rank label without duplicate labels. A lower-rank intervening turn displays only HH/HL/LH/LL. Only points inside the requested source-minute window are returned; connections may start/end at that window, and never cross discontinuities. The frontend checks hierarchy identity, distinct evidence/selection availability, rank, segment, bridge provenance and prohibits any new break/protection output. Prior external and reference contracts retained. Existing inspector shows cutoff state and counts, no per-marker click inspection added.

Run from root:
```sh
git fetch origin
git merge --ff-only origin/experiment/smc-structure
bash scripts/dev.sh
```

Full configured audit for one variant from backend:
```sh
PYTHONPATH=src uv run --locked python -m research_poc.smc.hierarchy_workspace --method pw --rank it
```
Choices geometric/pw/minute-pw and it/lt. Outputs full-history counts, unresolved tail, median/max selection delay and longest between-selection interval; no new dataset output. Compare identical replay ranges on website (start 4H alone, Jan–Mar 2026, replay cutoff March 26; then 15M). Audit other variants before accepting the scale.

Nine new isolated core tests pass using equivalent existing domain excerpts; exact core and test Git blob hashes verified. Includes strict promotion, bridge geometry, missing bridge, safe chronological order, same-minute ambiguity, mirror symmetry, prefix invariance and 4H boundaries. Three additional projection and two frontend tests added, not executed here. Expected full suite if previous checkpoint totals unchanged: 276 backend, 56 frontend. Full configured-store audit, full Mac tests/production build and browser review remain unverified. No new source acceptance or research release. Some previous attachments expired; three required monthly archives were accessible.

Next: visually accept or reject rank and selected-path interpretation; audit delay/stalling across full history, examine rank selection omissions. Only then implement causal BOS/CHoCH and protection from qualified swings, with separate scale selection. Internal Structure remains deferred. No liquidity/FVG/OB, strategy or model changes.

## Checkpoint 11
User visually approves qualification candidates for further testing except geometric IT tail. Fixed real-geometry bridge omission and invalid test fixture; separate hierarchy-based external candidates now available. See [repair and external specification](SMC_HIERARCHY_EXTERNAL.md).
