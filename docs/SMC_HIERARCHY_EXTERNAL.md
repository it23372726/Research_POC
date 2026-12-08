# Hierarchy repair and external structure — checkpoint 11

User visually considers all six hierarchy selections promising but reports missing Geometric IT 4H tail. Mac checkpoint 10: 275/276 backend tests passed; one gap fixture incorrectly shifted candle boundaries without shifting wick timestamps (real CompletedCandle contract rejects it). 56/56 frontend tests and production build passed. Configured PW IT audit: 15M 27,673 selected, 4H 1,730 selected, median origin-open to selection 2h/36h, max 16h/252h; no pending tail. No research acceptance.

## Reproduced and repaired selection lock

Independent reconstructed Jan–Sep 2026 archives (393,120 minutes, 9 supplied checksums matched). Old geometric IT 4H selected high 70,450 at 2026-08-19 15:27 UTC, available Aug 21 20:00. Next ranked high 79,555.50 Aug 21 08:59 was rejected because no classified opposite base low existed between anchors; subsequent ranked low 75,588 was above old high and rejected. Repeated same-side bridge failures/nonpositive legs suppressed the remaining September sequence. Actual intervening low 67,803.60 Aug 19 17:32 exists. Repair: retain existing valid base bridge preference, then if absent search actual parent-candle opposite wick extrema strictly between anchor source minutes; require positive geometry to both anchors. Record original candle close as evidence time and actual later selection time. Rank 0 is an internal sentinel for unranked observed geometry, never an ICT pivot label. No made-up price, no forced expiration, no future data. If neither valid base swing nor actual ordered extreme exists, retain ranked observation but omit that path connection. No guarantee of recovery for truly disconnected or ambiguous geometry. Same-minute ordering remains conservative. Corrected gap fixture; 9 core hierarchy tests pass with actual timing/geometry validation included. Selection-only modes updated with distinct deterministic version identity; previous commit available as historical comparator.

## New hierarchy external candidate

Six separate website selectors (Geometric/PW/MIPW × IT/LT) with existing hierarchy selection modes retained. 15M and 4H independent. Start unresolved, bootstrap using prior selected ranked references; first close break is Init, never a continuation BOS. In established structure use selected ranked continuation-side swings originating after the break/protection floor. Require actual ordered opposite geometry and reference not already exceeded by its qualification close. Rank-0 and rank-1 intervening bridge points cannot themselves qualify Weak. New eligible same-side ranked reference may supersede the old Weak even inside its range; preserve selected evidence/history. This may count a smaller continuation as BOS before the former large boundary breaks, an experimental scale-relative interpretation rather than universal SMC. Do not silently move Strong based on pivot arrivals. Strict close beyond previously qualified Weak gives BOS; strict close beyond current Strong gives CHoCH, with explicit opposite direction and transition until BOS. Both establish protection at most extreme ordered opposite wick after broken reference source through current parent close. This can include confirming candle geometry and can change protection beyond old price after wick-only penetration. No same-close replay, at most one event per close, no hidden flips, no numeric depth/time filters. New swings that arrive already close-broken are not backdated; old reference may remain until superseded by another eligible swing. A previously crossed but reclaimed reference can qualify prospectively when selection arrives; retrospective qualification is not claimed. The remaining protected boundary can still constrain reversals; this is intentionally not a claim that all scale problems are solved. Inherited source discontinuity reset policy remains provisional.

## Independent targeted verification

Reconstructed Jan–Sep 2026 with January warm-up, counts for February 1 through Oct 1 exclusive. Checked exact available parent closes, strict boundary crossing, prior qualification, BOS/CHoCH direction and no Strong mutation without event (except discontinuity). Base detector excerpts equivalent to existing code, not configured-store full prefix/fingerprint comparison. MIPW not run in targeted scan.

| TF / input | selected | BOS | CHoCH |
|---|---:|---:|---:|
| 15M geometric IT | 3449 | 506 | 291 |
| 15M geometric LT | 921 | 133 | 101 |
| 15M PW IT | 2541 | 398 | 241 |
| 15M PW LT | 661 | 114 | 89 |
| 4H geometric IT | 229 | 28 | 17 |
| 4H geometric LT | 58 | 8 | 5 |
| 4H PW IT | 151 | 23 | 11 |
| 4H PW LT | 38 | 6 | 5 |

4H geometric IT previously selected 183 in same window; repaired tail through September. Counts not semantic ground truth. 5 new external core tests pass alongside 9 repaired hierarchy tests in isolated Python 3.13 with real candle validation and equivalent domain/base excerpts. Verified core/test Git blobs. One new projection regression and two frontend tests added; target integration, complete tests and full history MIPW remain pending. Expected 282 backend / 58 frontend if previous count unchanged. No final dataset acceptance.

## Use

From root update experiment branch and start normal dev script. Select **Hierarchy Swing Structure · experimental**, e.g. PW Intermediate · Swing Structure or Geometric Intermediate · Swing Structure. Solid directional BOS/CHoCH, active Strong/Weak, optional selected path and ranked labels in Chart Layers. Default breaks/levels only. Separate timeframe toggles. Selection-only group retained. Two-entry in-memory cache remains; additional selections may evict prior index. Existing v1 and V12.1.3 engines unchanged. No historical level lifetime lines yet.

Configured full prefix audit:
```sh
PYTHONPATH=src uv run --locked python -m research_poc.smc.hierarchy_workspace --method geometric --rank it --external
```
Other method/rank choices unchanged. Without --external inspect selection only. Audit is summary and basic provenance checks, not independent semantic validation. Run full Mac tests and build, inspect 2026 Aug–Sep tail, Feb–Mar previously missing cycles, July–Aug 2021 and May 2024, and replay before/after qualification. Validate external semantics before Internal Structure. Older attachments expired; required 2026 archives and current logs accessible.
