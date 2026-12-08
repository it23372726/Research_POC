"""Read-only audit of external break and level lifecycle."""
import argparse
from collections import Counter
from dataclasses import asdict
import json

from research_poc.engine.contracts import WIDTHS
from research_poc.smc.internal import bars_until
from research_poc.smc.external_study import studies


def crosses(close, level):
    return close > level["price_units"] if level["side"] == "high" else close < level["price_units"]


def evaluate(bars, engines):
    previous = {m:e.machine.snapshot() for m,e in engines.items()}
    counts = {m:Counter() for m in engines}
    phases = {m:Counter() for m in engines}
    diagnostics = {m:Counter() for m in engines}
    seen = {}
    last = None
    for b in bars:
        width = WIDTHS[b.timeframe]
        if last is not None and b.open_ms <= last:
            raise ValueError("nonascending audit input")
        valid = b.complete and b.trade_count > 0 and (last is None or b.open_ms == last + width)
        last = b.open_ms
        seen[b.open_ms] = b
        for method, engine in engines.items():
            before = previous[method]
            _, events, after = engine.update(b)
            previous[method] = after
            phases[method][after["phase"]] += 1
            diagnostics[method].update(after["diagnostics"])
            expected = None
            if valid and before["strong"]:
                if crosses(b.close_units, before["strong"]):
                    expected = "CHoCH"
                elif before["weak"] and crosses(b.close_units, before["weak"]):
                    expected = "BOS"
                if len(events) != int(expected is not None):
                    raise ValueError("missing or invented external break")
            if not valid and events:
                raise ValueError("event on discontinuity")
            if events:
                e, = events
                if (e.confirmed_at_ms != b.available_at_ms or e.trigger_open_ms != b.open_ms
                        or e.close_units != b.close_units or e.level.qualified_at_ms >= e.confirmed_at_ms
                        or not crosses(b.close_units, asdict(e.level))
                        or e.protection is None or e.protection.established_by != e.event_id
                        or e.protection.qualified_at_ms != b.available_at_ms
                        or after["strong"] != asdict(e.protection) or after["direction"] != e.direction):
                    raise ValueError("invalid external break provenance")
                if e.kind != (expected or "initial_break"):
                    raise ValueError("incorrect break classification")
                if e.kind in ("BOS", "CHoCH"):
                    old = before["weak"] if e.kind == "BOS" else before["strong"]
                    if asdict(e.level) != old or (e.direction == before["direction"]) != (e.kind == "BOS"):
                        raise ValueError("invalid boundary or bias change")
                p = e.protection
                geometry = []
                for t in range(e.level.origin_ms,b.open_ms+width,width):
                    candle = seen[t]
                    source = getattr(candle,p.side+"_source_ms")
                    if source > e.level.source_minute_ms:
                        geometry.append((getattr(candle,p.side+"_units"),source,t))
                exact = min(geometry,key=lambda q:(q[0] if p.side=="low" else -q[0],q[1]))
                if (p.price_units,p.source_minute_ms,p.origin_ms) != exact:
                    raise ValueError("invalid protected extreme")
                counts[method][e.kind] += 1
            elif valid and (before["direction"] != after["direction"] or before["strong"] != after["strong"]):
                raise ValueError("hidden bias or protection change")
            if valid and not events and before["weak"] and before["weak"] != after["weak"]:
                raise ValueError("frozen weak boundary changed without break")
            if after["weak"] and not before["weak"]:
                ev = after["weak_evidence"]
                if (not ev or ev["reference"]["qualified_at_ms"] >= b.available_at_ms
                        or ev["available_at_ms"] != b.available_at_ms
                        or not crosses(b.close_units,ev["reference"])):
                    raise ValueError("invalid corrective evidence")
                counts[method]["weak_qualified"] += 1
    return {"rows":len(seen),"methods":{m:{"events":dict(counts[m]),"phase_rows":dict(phases[m]),
            "diagnostics":dict(diagnostics[m])} for m in engines},"invariants_pass":True}


def main():
    from research_poc.storage.configured import InspectionHistory
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--timeframe", choices=("15m","4h","both"), default="both")
    p.add_argument("--minute-informed",action="store_true")
    a = p.parse_args()
    view = InspectionHistory()
    end = view.store.cutoff
    reports = {tf:evaluate(bars_until(view,tf,end),studies(view,tf,end,a.minute_informed))
               for tf in (tuple(WIDTHS) if a.timeframe=="both" else (a.timeframe,))}
    print(json.dumps({"canonical_fingerprint":view.store.canonical_key,"derived_fingerprint":view.store.derived_key,
                      "status":view.status,"timeframes":reports,"research_accepted":False},indent=2))


if __name__ == "__main__":
    main()
