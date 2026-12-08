# Internal Structure candidate v2 — checkpoint 7

2026-12-08. User visual review rejected candidate v1 as too sparse on 15M and 4H and identified apparently consecutive bullish CHoCH events. Preserve v1 as an unsuccessful comparison, not an accepted structural engine. Existing PW, minute-PW, PC, V12.1.3 and data remain unchanged.

## Reproduced defects

V1 freezes an eligible continuation target, and does not accept opposing references while a protected level exists. This suppresses internal break analysis inside an old range. Its transition policy also changes direction via initial_break, a hidden-by-default diagnostic, after initialization. On the reconstructed 4H minute-PW trace: bullish CHoCH 2021-08-09 12:00 UTC at 45874.20; bearish initial_break Aug 12 12:00 at 44907.42; bullish CHoCH Aug 14 00:00 at 46800; bearish initial_break Aug 15 08:00 at 46000; bullish CHoCH Aug 16 12:00 at 47419; bearish initial_break Aug 18 00:00 at 45240. These explain the user's screenshot sequence without assuming the chart is showing all events.

## New independent candidate

Practitioner basis: [LuxAlgo SMC](https://www.luxalgo.com/library/indicator/smart-money-concepts-smc/), which separates internal and swing events and uses directional break classification. Our implementation is a separate candidate using finalized PW or minute-PW swings rather than reproducing LuxAlgo's lookback parameters. No universal formal SMC algorithm claimed.

- Maintain latest eligible finalized high and low independently; a new same-side swing supersedes the active reference, not its recorded history.
- Evaluate only previously qualified references at each completed parent candle. A strict close beyond a reference consumes it once. Wick-only and equality do not qualify. At most one event per close.
- First eligible break in an uninterrupted data segment initializes direction. Afterward a break agreeing with last break direction is BOS; an opposing break is CHoCH. Every bias change has an event, except explicit discontinuity reset. Bias is not confirmation of external trend.
- New same-close swing arrivals may update references only for future closes. Already-close-broken arrivals retire their predecessor without backdated events. Raw swings remain separate. Validate exact price/source minute, segment, timeframe, method, arrival time and alternating sequence.
- No Strong/Weak promotion in v2. Active references are explicitly Internal High/Low, not protected boundaries. Do not constrain local internal event detection by the external Strong/Weak range. Future protection and external structure qualification must be designed separately, then coordinated causally.
- Inherited gap/incomplete/no-trade reset policy remains provisional. No magnitude, time or ATR threshold. No external Swing Structure, strategy or training release.

## Reconstructed history diagnostic

Independent reaggregation of all 3,714,122 uploaded raw source minutes; supplied checksums checked, exact cent geometry and traded-minute provenance reconstructed. Not a configured-store fingerprint comparison. V1 and v2 traces recomputed from continuous history. V2 audit independently checks reference consumption, arrival and bias changes, strict closes, no hidden direction changes, and reference lifecycle. Both detector inputs pass.

| Timeframe/input | v1 BOS | v1 CHoCH | v2 BOS | v2 CHoCH | v2 initial | v2 max inter-break hours |
|---|---:|---:|---:|---:|---:|---:|
| 15M PW | 5362 | 2793 | 12610 | 15203 | 7 | 12.5 |
| 15M minute-PW | 5807 | 2990 | 14132 | 16818 | 7 | 11.75 |
| 4H PW | 415 | 198 | 791 | 893 | 1 | 152 |
| 4H minute-PW | 451 | 218 | 853 | 995 | 1 | 160 |

| UTC display window | Input | v1 BOS+CHoCH | v2 BOS+CHoCH |
|---|---|---:|---:|
| 2024-05-01 to 2024-05-08 | 15M PW | 9 | 77 |
| same | 15M minute-PW | 8 | 86 |
| 2021-07-16 to 2021-08-27 | 4H PW | 10 | 36 |
| same | 4H minute-PW | 9 | 40 |

Counts use trigger candles within display window (end exclusive), including those confirmed at the end boundary. V1 initialization diagnostics not counted. Increased responsiveness does not establish semantic correctness. V2 may now overselect minor swings; latest-pivot supersession may hide older still-relevant boundaries and already-close-broken swings remain unclassified. V2 full-history events are not ground truth. Need visual evaluation before using this candidate for external qualification. Both inputs retain their distinct ledgers.

## Reproduce

From backend after updating branch:

```sh
uv run --locked python -m unittest discover -s tests -v
PYTHONPATH=src uv run --locked python -m research_poc.smc.responsive_audit --timeframe both --minute-informed
report=$(PYTHONPATH=src uv run --locked python -m research_poc.smc.internal_study --timeframe 15m --start 2024-05-01 --end 2024-05-08 --minute-informed --responsive)
open "$report"
```

Use --timeframe 4h --start 2021-07-16 --end 2021-08-27 for the second study. Omitting --responsive preserves v1 study. V2 reports neutral active internal reference lines, directional dashed iBOS/iCHoCH and visible initialization by default. No mislabeled Strong/Weak lines. Same causal cutoff and raw swing toggle. Local reports not to be committed.

Nine new isolated tests passed; all 45 tests available in the isolated review environment passed using equivalent domain contract excerpts and prior detector code. New/modified code and test blob hashes checked against tested versions. Browser JavaScript syntax passed; configured Mac suite (expected 249 if prior 240 baseline is unchanged), actual browser visual assessment and configured-store audit not executed here. Source acceptance remains pending. V1 implementation untouched; v2 report opt-in. Next: compare same screenshots, assess excessive local break frequency, choose structural qualification with user, then establish independent protected external boundaries and any justified internal protection roles. No arbitrary timeouts.

## Checkpoint 8 — user review
Mac 249 tests and audit exact reproduction passed, but user rejects semantic visual output. Preserve v2 as comparison only. External Swing Structure now precedes Internal Structure development; see [external candidate](SMC_SWING_STRUCTURE_V1.md).
