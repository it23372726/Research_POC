"""External-only visual review, with optional minute-informed swing input."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import tempfile

from research_poc.engine.contracts import WIDTHS
from research_poc.smc.external import ExternalStructure
from research_poc.smc.internal import InternalStudy, bars_until
from research_poc.smc.internal_study import HTML, utc_ms
from research_poc.smc.minute_pw import MinuteCursor


class ExternalStudy(InternalStudy):
    def __init__(self, tf, method="previous_wick", read_minutes=None):
        super().__init__(tf, method, read_minutes)
        self.machine = ExternalStructure(tf, method)


def studies(view, tf, end, minute_informed=False):
    result = {"previous_wick": ExternalStudy(tf)}
    if minute_informed:
        from research_poc.smc.swing_review import minute_history
        if view.store.aggregation_version != 2:
            raise ValueError("V2 trade-aware geometry required")
        cursor = MinuteCursor(minute_history(view, 0, end))
        result["minute_pw"] = ExternalStudy(tf, "minute_pw", cursor.read)
    return result


def collect(view, tf, start, end, minute_informed=False):
    width = WIDTHS[tf]
    if not 0 <= start < end <= view.store.cutoff or start % width or end % width or (end-start)//width > 1500:
        raise ValueError("require aligned UTC range of at most 1500 slots")
    engines = studies(view, tf, end, minute_informed)
    methods = {m: {"swings": [], "events": [], "states": {}} for m in engines}
    rows = []
    for bar in bars_until(view, tf, end):
        if bar.open_ms >= start:
            rows.append(asdict(bar))
        for method, engine in engines.items():
            swings, events, state = engine.update(bar)
            data = methods[method]
            data["swings"].extend(asdict(s) for s in swings if start <= s.origin_ms < end)
            data["events"].extend(asdict(e) for e in events if start < e.confirmed_at_ms <= end)
            if bar.available_at_ms >= start:
                data["states"][str(bar.available_at_ms)] = state
    return {"version": 1, "timeframe": tf, "width": width, "start": start, "end": end, "status": view.status,
            "canonical_fingerprint": view.store.canonical_key, "derived_fingerprint": view.store.derived_key,
            "rows": rows, "methods": methods, "research_accepted": False}


def external_html():
    s = HTML
    for old, new in (
        ("Internal Structure study", "Swing Structure study"),
        ("SMC Internal Structure · candidate v1", "SMC Swing Structure · candidate v1"),
        ("Internal BOS / CHoCH", "Swing BOS / CHoCH"),
        ('id="initial">', 'id="initial" checked>'),
        ("Dashed green/red lines are direction-colored internal events", "Solid green/red lines are direction-colored Swing events"),
        ("active levels are dashed and explicitly named", "active levels are solid and explicitly named; developing extrema are dotted"),
        ("No Swing Structure, liquidity, FVG or order blocks.", "No Internal Structure, liquidity, FVG or order blocks."),
        ("'i'+e.kind", "e.kind"),
        ("'stroke-dasharray':'5 3'", "'stroke-dasharray':'none'"),
        ("'stroke-dasharray':role==='Strong'?'8 3':'3 4'", "'stroke-dasharray':'none'"),
    ):
        if old not in s:
            raise ValueError("shared renderer changed: " + old)
        s = s.replace(old, new)
    # Show provisional geometry without presenting it as a qualified Weak level.
    marker = "if($('levels').checked&&state){"
    extra = """if($('levels').checked&&state?.impulse&&!state.weak&&visible(state.impulse.price_units)){
const p=state.impulse,Y=y(p.price_units),color='#8799ad';
add('line',{x1:x(Math.max(begin,p.origin_ms)),x2:1084,y1:Y,y2:Y,stroke:color,'stroke-dasharray':'2 4'});
add('text',{x:1080,y:Y+(p.side==='high'?-7:14),fill:color,'text-anchor':'end','font-size':11},'Developing '+p.side);
}
if(state?.weak_evidence)$('state').textContent+=' · Weak qualified by close '+fmt(state.weak_evidence.close_units)+' through '+fmt(state.weak_evidence.reference.price_units);
"""
    if marker not in s:
        raise ValueError("shared renderer changed: active level marker")
    return s.replace(marker, extra + marker)


def render(data):
    return external_html().replace("__DATA__", json.dumps(data, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c"))


def main():
    from research_poc.storage.configured import InspectionHistory
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--timeframe", choices=tuple(WIDTHS), default="15m")
    p.add_argument("--start", required=True)
    p.add_argument("--end", required=True)
    p.add_argument("--minute-informed", action="store_true")
    a = p.parse_args()
    data = collect(InspectionHistory(), a.timeframe, utc_ms(a.start), utc_ms(a.end), a.minute_informed)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", suffix=".html", prefix="smc-external-", delete=False) as f:
        f.write(render(data))
        path = Path(f.name)
    print(path)


if __name__ == "__main__":
    main()
