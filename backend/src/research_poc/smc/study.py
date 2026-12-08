"""Read-only swing comparison on the configured market history."""
import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import json
from pathlib import Path
import tempfile

from research_poc.engine.contracts import CompletedCandle, WIDTHS
from research_poc.smc.swings import METHODS, SwingStudy
from research_poc.smc.pullback import METHOD, PullbackStudy

from research_poc.smc.relative_pullback import METHODS as RELATIVE_METHODS, RelativePullbackStudy

from research_poc.smc.minute_pw import METHOD as MINUTE_METHOD, MinutePW, MinuteCursor
from research_poc.smc.swing_review import minute_history

STUDY_VERSION = 4


def collect(view, tf, start, end, *, minute_informed=False):
    width = WIDTHS[tf]
    if not 0 <= start < end <= view.store.cutoff or start % width or end % width:
        raise ValueError("require aligned UTC range inside dataset")
    if (end-start)//width > 1500:
        raise ValueError("visual range exceeds 1500 slots; choose a shorter range")
    detectors = [SwingStudy(tf, m) for m in METHODS]
    pullback = PullbackStudy(tf)
    alternating = [pullback, *(RelativePullbackStudy(tf, m) for m in RELATIVE_METHODS)]
    detectors.extend(alternating)
    events = {m: [] for m in (*METHODS, METHOD, *RELATIVE_METHODS)}
    candidate_states = {d.method: {} for d in alternating}
    minute_detector = minute_cursor = None
    if minute_informed:
        if view.store.aggregation_version != 2:
            raise ValueError("V2 trade-aware geometry required")
        minute_detector = MinutePW(tf)
        minute_cursor = MinuteCursor(minute_history(view, 0, end))
        events[MINUTE_METHOD] = []
        candidate_states[MINUTE_METHOD] = {}
    rows = []
    cursor = None
    while True:
        page = view.store.query(tf, start_ms=0, end_ms=end, as_of_ms=end,
                                direction="forward", limit=5000, cursor_ms=cursor,
                                include_incomplete=True)
        for row in page["rows"]:
            bar = CompletedCandle.from_row(tf, row)
            if bar.available_at_ms > end:
                raise ValueError("future candle")
            for detector in detectors:
                for event in detector.update(bar):
                    if start <= event.origin_ms < end:
                        events[event.method].append({**asdict(event), "label": event.label})
            if minute_detector is not None:
                for event in minute_detector.update(bar, minute_cursor.read):
                    if start <= event.origin_ms < end:
                        events[MINUTE_METHOD].append({**asdict(event), "label": event.label})
            if start <= bar.open_ms < end:
                if minute_detector is not None:
                    candidate_states[MINUTE_METHOD][str(bar.available_at_ms)] = {**minute_detector.snapshot(), "resolution": minute_detector.last_resolution}
                rows.append(asdict(bar))
                for detector in alternating:
                    candidate_states[detector.method][str(bar.available_at_ms)] = detector.snapshot()
        if not page["has_more"]:
            break
        nxt = page["next_cursor_ms"]
        if nxt is None or (cursor is not None and nxt <= cursor):
            raise ValueError("invalid page cursor")
        cursor = nxt
    return {"version": STUDY_VERSION, "timeframe": tf, "start": start, "end": end, "width": width,
            "canonical_fingerprint": view.store.canonical_key,
            "derived_fingerprint": view.store.derived_key, "status": view.status,
            "rows": rows, "events": events, "candidate_states": candidate_states, "research_accepted": False}


HTML = r'''<!doctype html><html lang="en"><meta charset="utf-8"><title>SMC swing study</title>
<style>
:root{color-scheme:dark}body{font:14px system-ui;background:#131722;color:#d1d4dc;margin:18px}h1{font-size:20px}button,select,input{font:inherit;background:#222735;color:inherit;border:1px solid #414858;border-radius:4px;padding:6px}label{display:inline-flex;align-items:center;gap:5px;margin:4px 8px 4px 0}header,section{padding:10px;border:1px solid #303746;border-radius:6px;margin-bottom:10px}svg{width:100%;height:70vh;min-height:300px}small,p{color:#a7afbf}#detail{min-height:1.5em;overflow-wrap:anywhere}input[type=range]{width:min(55vw,600px)}
</style><h1>SMC swing study · alternating and geometric candidates</h1><p id="identity"></p><header>
<label>Method <select id="method"><option value="previous_wick" selected>Alternating · previous wick</option><option value="minute_pw" id="minute-option">Alternating · minute-informed PW (experimental)</option><option value="previous_close">Alternating · previous close</option><option value="pullback">Alternating · extreme candle (v2)</option><option value="three_bar">Three-candle hierarchy (raw)</option><option value="close_confirmed">Close-confirmed hierarchy (raw)</option></select></label>
<label>Label <select id="rank"><option value="0">Highest available rank</option><option value="1">STH / STL</option><option value="2">ITH / ITL</option><option value="3">LTH / LTL</option></select></label>
<label>Visible slots <select id="density"><option>100</option><option selected>250</option><option>500</option><option>1500</option></select></label>
<label><input id="geometry" type="checkbox" checked>HH / HL / LH / LL classification</label><label><input id="connect" type="checkbox" checked>Connect selected swings</label><label><input id="developing" type="checkbox" checked>Developing swing</label><br><small id="summary"></small><br>
<button id="prev">◀ Step</button> <button id="next">Step ▶</button> <label>Cutoff <input id="cutoff" type="range" min="0" step="1"></label> <strong id="time"></strong>
</header><section><svg id="chart" viewBox="0 0 1200 640" role="img" aria-label="Historical candle and confirmed swing chart"></svg><p id="detail">Click a swing label to inspect origin and confirmation.</p></section>
<p>Red high / green low labels identify swing geometry, not trend direction. Final labels use actual availability. Dashed developing swing may move; confirmed swings never change. New candidates separate the extreme from the previous candle reversal reference (wick or close). The v2 extreme-candle method is retained for comparison. No price-distance threshold. Raw hierarchy methods do not enforce alternation. Minute-informed PW is optional: only separated traded-minute crossings resolve active outside bars; other cases follow PW. Two ordered swings can become available at the same parent close. No BOS/CHoCH or protected levels yet. Source quality provisional; retrospective flags are not feature inputs.</p>
<script id="data" type="application/json">__DATA__</script><script>
const d=JSON.parse(document.getElementById('data').textContent),$=id=>document.getElementById(id),svg=$('chart'),ns='http://www.w3.org/2000/svg';
const utc=t=>new Date(t).toISOString().replace('T',' ').replace('.000Z',' UTC');
$('identity').textContent=d.timeframe.toUpperCase()+' · '+d.status+' · dataset '+d.derived_fingerprint+' · inspection only';
if(!Object.hasOwn(d.events,'minute_pw'))$('minute-option').remove();
const n=(d.end-d.start)/d.width;$('cutoff').max=n;$('cutoff').value=n;
function add(tag,attrs,txt){const e=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(attrs))e.setAttribute(k,v);if(txt!==undefined)e.textContent=txt;svg.append(e);return e}
function draw(){svg.replaceChildren();const method=$('method').value,alternate=Object.hasOwn(d.candidate_states,method);$('rank').disabled=alternate;$('connect').disabled=!alternate;$('developing').disabled=!alternate;$('summary').textContent=alternate?'Alternating swings · one structural scale per timeframe':'Raw fractal ranks · same-side pivots possible';const cutoff=d.start+Number($('cutoff').value)*d.width,begin=Math.max(d.start,cutoff-Number($('density').value)*d.width);$('time').textContent=utc(cutoff);$('detail').textContent='Click a swing label to inspect origin and confirmation.';
const rows=d.rows.filter(r=>r.open_ms>=begin&&r.available_at_ms<=cutoff);if(!rows.length){add('text',{x:20,y:30,fill:'#a7afbf'},'No completed candles');return}
const lo=Math.min(...rows.map(r=>r.low_units)),hi=Math.max(...rows.map(r=>r.high_units)),pad=Math.max(1,(hi-lo)*.12),low=lo-pad,high=hi+pad;
const span=Math.max(d.width,cutoff-begin),x=t=>24+(t-begin+d.width/2)/span*1080,y=p=>25+(high-p)/(high-low)*550,w=Math.max(.5,Math.min(12,1080*d.width/span*.72));
for(let i=0;i<=5;i++){const p=low+(high-low)*i/5,Y=y(p);add('line',{x1:24,x2:1104,y1:Y,y2:Y,stroke:'#303746'});add('text',{x:1110,y:Y+4,fill:'#a7afbf','font-size':12},(p/100).toFixed(2))}
for(let i=0;i<6;i++){const t=begin+span*i/6;add('text',{x:24+1080*i/6,y:608,fill:'#a7afbf','font-size':11},utc(t).slice(0,16))}
for(const r of rows){const X=x(r.open_ms),color=!r.complete||r.trade_count===0?'#8894a6':r.close_units>=r.open_units?'#089981':'#f23645';add('line',{x1:X,x2:X,y1:y(r.high_units),y2:y(r.low_units),stroke:color});add('rect',{x:X-w/2,y:Math.min(y(r.open_units),y(r.close_units)),width:w,height:Math.max(1,Math.abs(y(r.close_units)-y(r.open_units))),fill:color})}
const rank=alternate?0:Number($('rank').value),selected=new Map();for(const e of d.events[$('method').value]){if(e.available_at_ms>cutoff||e.origin_ms<begin||e.origin_ms>=cutoff||(rank&&e.rank!==rank))continue;const key=e.side+':'+e.origin_ms,old=selected.get(key);if(!old||old.rank<e.rank)selected.set(key,e)}
const ordered=[...selected.values()].sort((a,b)=>a.origin_ms-b.origin_ms||a.source_minute_ms-b.source_minute_ms);
if(alternate){
 const state=d.candidate_states[method][String(cutoff)];
 $('summary').textContent=ordered.length+' confirmed swings in view · '+(state?.deferred?'Outside-bar reversal deferred':state?.side?'Developing '+state.side:'Unresolved / unavailable')+(state?.resolution&&state.resolution!=='ordinary'?' · '+state.resolution.replaceAll('_',' '):'');
 if($('connect').checked)for(let i=1;i<ordered.length;i++){
   const a=ordered[i-1],b=ordered[i];if(a.segment===b.segment)add('line',{x1:x(a.origin_ms),y1:y(a.price_units),x2:x(b.origin_ms),y2:y(b.price_units),stroke:'#8492a6','stroke-width':1.4,opacity:.65});
 }
 if($('developing').checked&&state?.side&&state.origin_ms>=begin&&state.origin_ms<cutoff){
   const color=state.side==='high'?'#f23645':'#089981',X=x(state.origin_ms),Y=y(state.price_units),last=ordered.at(-1);
   if(last&&last.segment===state.segment&&$('connect').checked)add('line',{x1:x(last.origin_ms),y1:y(last.price_units),x2:X,y2:Y,stroke:'#8492a6','stroke-dasharray':'4 4'});
   add('circle',{cx:X,cy:Y,r:4,fill:'none',stroke:color});
   add('text',{x:X,y:Y+(state.side==='high'?-10:15),fill:color,'font-size':11,'text-anchor':'middle'},'Developing '+(state.side==='high'?'H':'L'));
 }
}
for(const e of ordered){const X=x(e.origin_ms),Y=y(e.price_units),color=e.side==='high'?'#f23645':'#089981',dy=e.side==='high'?-10:15;add('circle',{cx:X,cy:Y,r:2.5,fill:color});const node=add('text',{x:X,y:Y+dy,fill:color,'font-size':e.rank===3?13:11,'font-weight':e.rank>1?650:400,'text-anchor':'middle',cursor:'pointer'},$('geometry').checked?e.classification:e.label);node.addEventListener('click',()=>{$('detail').textContent=e.label+' / '+e.classification+' · '+(e.price_units/100).toFixed(2)+' · bar '+utc(e.origin_ms)+' · source minute '+utc(e.source_minute_ms)+' · known '+utc(e.available_at_ms)+' · segment '+e.segment+(e.pullback_price_units!==undefined?' · breached wick '+(e.pullback_price_units/100).toFixed(2)+' · trigger '+utc(e.trigger_open_ms)+(e.reference_open_ms!==undefined?' · reference '+utc(e.reference_open_ms):''):'')+(e.evidence?' · '+e.evidence.replaceAll('_',' '):'')+(e.crossing_minute_ms!=null?' · crossing minute '+utc(e.crossing_minute_ms):'')})}
}
for(const id of ['method','rank','density','geometry','cutoff','connect','developing'])$(id).addEventListener('input',draw);$('prev').onclick=()=>{$('cutoff').value=Math.max(0,Number($('cutoff').value)-1);draw()};$('next').onclick=()=>{$('cutoff').value=Math.min(n,Number($('cutoff').value)+1);draw()};draw();</script></html>'''


def render(data):
    return HTML.replace("__DATA__", json.dumps(data, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c"))


def utc_ms(value):
    t = datetime.fromisoformat(value)
    if t.tzinfo is None:
        t = t.replace(tzinfo=timezone.utc)
    if t.utcoffset().total_seconds() != 0:
        raise ValueError("UTC timestamps only")
    return int(t.timestamp()*1000)


def main():
    from research_poc.storage.configured import InspectionHistory
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--timeframe", choices=tuple(WIDTHS), default="15m")
    p.add_argument("--start", required=True, help="UTC ISO date/time")
    p.add_argument("--end", required=True, help="exclusive UTC endpoint")
    p.add_argument("--minute-informed", action="store_true", help="include experimental ordered outside-bar turns")
    a = p.parse_args()
    data = collect(InspectionHistory(), a.timeframe, utc_ms(a.start), utc_ms(a.end), minute_informed=a.minute_informed)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", suffix=".html", prefix="smc-study-", delete=False) as f:
        f.write(render(data))
        path = Path(f.name)
    print(path)


if __name__ == "__main__":
    main()
