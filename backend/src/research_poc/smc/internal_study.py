"""Local, read-only Internal Structure comparison with replay cutoff."""
import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import json
from pathlib import Path
import tempfile

from research_poc.engine.contracts import WIDTHS
from research_poc.smc.internal import VERSION, bars_until, studies


def collect(view, tf, start, end, minute_informed=False, *, responsive=False):
    width = WIDTHS[tf]
    if not 0 <= start < end <= view.store.cutoff or start % width or end % width or (end-start)//width > 1500:
        raise ValueError('require aligned UTC range of at most 1500 slots')
    if responsive:
        from research_poc.smc.internal_responsive import studies as responsive_studies
        engines = responsive_studies(view, tf, end, minute_informed)
    else:
        engines = studies(view, tf, end, minute_informed)
    methods = {m: {'swings':[], 'events':[], 'states':{}} for m in engines}
    rows = []
    for bar in bars_until(view, tf, end):
        if bar.open_ms >= start:
            rows.append(asdict(bar))
        for method, engine in engines.items():
            swings, events, state = engine.update(bar)
            data = methods[method]
            data['swings'].extend(asdict(s) for s in swings if start <= s.origin_ms < end)
            data['events'].extend(asdict(e) for e in events if start < e.confirmed_at_ms <= end)
            if bar.available_at_ms >= start:
                data['states'][str(bar.available_at_ms)] = state
    return {'version':2 if responsive else VERSION,'timeframe':tf,'width':width,'start':start,'end':end,'status':view.status,
            'canonical_fingerprint':view.store.canonical_key,'derived_fingerprint':view.store.derived_key,
            'rows':rows,'methods':methods,'research_accepted':False}


HTML = r'''<!doctype html><html lang="en"><meta charset="utf-8"><title>Internal Structure study</title>
<style>:root{color-scheme:dark}body{font:14px system-ui;background:#131722;color:#d1d4dc;margin:16px}h1{font-size:20px}header,section{border:1px solid #303746;border-radius:6px;padding:12px;margin-bottom:10px}button,select{font:inherit;color:inherit;background:#222735;border:1px solid #414858;border-radius:4px;padding:6px}label{display:inline-flex;align-items:center;gap:5px;margin:5px 8px}input[type=range]{width:min(55vw,600px)}svg{width:100%;height:69vh;min-height:300px}small,p{color:#a7afbf;overflow-wrap:anywhere}#detail{min-height:2em}</style>
<h1 id="heading">SMC Internal Structure · candidate v1</h1><p id="identity"></p><header>
<label>Detector <select id="method"></select></label><label>Visible slots <select id="density"><option>50</option><option selected>150</option><option>300</option><option>750</option><option>1500</option></select></label>
<label><input type="checkbox" id="raw">Raw HH/HL/LH/LL</label><label><input type="checkbox" id="breaks" checked>Internal BOS / CHoCH</label><label><input type="checkbox" id="levels" checked><span id="levels-label">Strong / Weak</span></label><label><input type="checkbox" id="initial">Initialization diagnostics</label><br>
<button id="prev">◀ Step</button> <button id="next">Step ▶</button><label>Cutoff <input type="range" id="cutoff" min="0" step="1"></label><strong id="time"></strong><p id="state"></p></header>
<section><svg id="chart" viewBox="0 0 1200 640" aria-label="Internal Structure chart"></svg><p id="detail">Click an event or swing to inspect its evidence.</p></section>
<p id="policy">Inspection only. Dashed green/red lines are direction-colored internal events, active levels are dashed and explicitly named. Initial breaks establish direction but are not labeled BOS. All overlays respect parent-close availability. Offscreen price levels remain in the state summary. No Swing Structure, liquidity, FVG or order blocks. Source quality provisional.</p>
<script id="data" type="application/json">__DATA__</script><script>
const d=JSON.parse(document.getElementById('data').textContent),$=id=>document.getElementById(id),svg=$('chart'),ns='http://www.w3.org/2000/svg',fmt=p=>(p/100).toFixed(2),utc=t=>new Date(t).toISOString().replace('T',' ').replace('.000Z',' UTC');
const responsive=d.version===2;
if(responsive){$('heading').textContent='SMC Internal Structure · candidate v2';$('levels-label').textContent='Active internal high / low';$('initial').checked=true;$('policy').textContent='Inspection only. Dashed green/red lines show close-confirmed breaks of the latest eligible internal pivots. Active internal references are not protected Strong/Weak levels. Initial break is neutral; every subsequent bias change is CHoCH. All overlays respect parent-close availability. No external structure or extraction modules yet.';}
$('identity').textContent=d.timeframe.toUpperCase()+' · '+d.status+' · '+d.derived_fingerprint;
for(const m of Object.keys(d.methods)){const opt=document.createElement('option');opt.value=m;opt.textContent=m==='previous_wick'?'Previous Wick':'Minute-informed PW';$('method').append(opt)}
const n=(d.end-d.start)/d.width;$('cutoff').max=n;$('cutoff').value=n;
function add(tag,attrs,txt){const e=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(attrs))e.setAttribute(k,v);if(txt!==undefined)e.textContent=txt;svg.append(e);return e}
function draw(){svg.replaceChildren();const cutoff=d.start+Number($('cutoff').value)*d.width,begin=Math.max(d.start,cutoff-Number($('density').value)*d.width),m=d.methods[$('method').value],state=m.states[String(cutoff)];$('time').textContent=utc(cutoff);$('detail').textContent='Click an event or swing to inspect its evidence.';
const desc=(role,p)=>p?role+' '+p.side+' '+fmt(p.price_units):role+' —';$('state').textContent=state?`${state.direction||'Unresolved'} · ${state.phase} · ${responsive?desc('Internal',state.targets.high)+' · '+desc('Internal',state.targets.low):desc('Strong',state.strong)+' · '+desc('Weak',state.weak)}${state.diagnostics.length?' · '+state.diagnostics.join(', '):''}`:'No state at this boundary';
const rows=d.rows.filter(r=>r.open_ms>=begin&&r.available_at_ms<=cutoff);if(!rows.length){add('text',{x:20,y:40,fill:'#a7afbf'},'No completed candles');return}
const lo=Math.min(...rows.map(r=>r.low_units)),hi=Math.max(...rows.map(r=>r.high_units)),pad=Math.max(1,(hi-lo)*.12),low=lo-pad,high=hi+pad,span=Math.max(d.width,cutoff-begin),x=t=>24+(t-begin+d.width/2)/span*1060,y=p=>25+(high-p)/(high-low)*550,w=Math.max(.5,Math.min(14,1060*d.width/span*.72)),visible=p=>p>=low&&p<=high;
for(let i=0;i<=5;i++){const p=low+(high-low)*i/5,Y=y(p);add('line',{x1:24,x2:1084,y1:Y,y2:Y,stroke:'#303746'});add('text',{x:1090,y:Y+4,fill:'#a7afbf','font-size':12},fmt(p))}
for(let i=0;i<6;i++)add('text',{x:24+1060*i/6,y:608,fill:'#a7afbf','font-size':11},utc(begin+span*i/6).slice(0,16));
for(const r of rows){const X=x(r.open_ms),color=!r.complete||r.trade_count===0?'#8894a6':r.close_units>=r.open_units?'#089981':'#f23645';add('line',{x1:X,x2:X,y1:y(r.high_units),y2:y(r.low_units),stroke:color});add('rect',{x:X-w/2,y:Math.min(y(r.open_units),y(r.close_units)),width:w,height:Math.max(1,Math.abs(y(r.close_units)-y(r.open_units))),fill:color})}
function inspect(node,text){node.addEventListener('click',()=>{$('detail').textContent=text});node.setAttribute('cursor','pointer')}
if($('raw').checked)for(const s of m.swings){if(s.available_at_ms>cutoff||s.origin_ms<begin||s.origin_ms>=cutoff||!visible(s.price_units))continue;const X=x(s.origin_ms),Y=y(s.price_units),color=s.side==='high'?'#f23645':'#089981';add('circle',{cx:X,cy:Y,r:2,fill:color});const l=add('text',{x:X,y:Y+(s.side==='high'?-8:13),fill:color,'font-size':10,'text-anchor':'middle'},s.classification);inspect(l,`${s.classification} ${fmt(s.price_units)} · wick ${utc(s.source_minute_ms)} · available ${utc(s.available_at_ms)}`)}
if($('breaks').checked)for(const e of m.events){if((e.kind==='initial_break'&&!$('initial').checked)||e.confirmed_at_ms>cutoff||e.trigger_open_ms<begin||!visible(e.level.price_units))continue;const X1=x(Math.max(begin,e.level.origin_ms)),X2=x(e.trigger_open_ms),Y=y(e.level.price_units),color=e.kind==='initial_break'?'#8799ad':e.direction==='bullish'?'#089981':'#f23645';const line=add('line',{x1:X1,x2:X2,y1:Y,y2:Y,stroke:color,'stroke-width':1.6,'stroke-dasharray':'5 3'});const label=add('text',{x:(X1+X2)/2,y:Y-6,fill:color,'text-anchor':'middle','font-size':11},e.kind==='initial_break'?'Init (diagnostic)':'i'+e.kind);const detail=`${e.kind} ${e.direction} · level ${fmt(e.level.price_units)} · wick ${utc(e.level.source_minute_ms)} · qualified ${utc(e.level.qualified_at_ms)} · confirmed ${utc(e.confirmed_at_ms)} · close ${fmt(e.close_units)}${e.protection?' · promoted '+fmt(e.protection.price_units)+' at '+utc(e.protection.source_minute_ms):responsive?' · internal reference consumed':' · protection broken'}`;inspect(line,detail);inspect(label,detail)}
if($('levels').checked&&state){const color=state.direction==='bullish'?'#089981':'#f23645';for(const [role,p] of (responsive?[['Internal',state.targets.high],['Internal',state.targets.low]]:[['Strong',state.strong],['Weak',state.weak]])){if(!p||!visible(p.price_units))continue;const Y=y(p.price_units);const levelColor=responsive?'#8799ad':color;const line=add('line',{x1:x(Math.max(begin,p.origin_ms)),x2:1084,y1:Y,y2:Y,stroke:levelColor,'stroke-width':role==='Strong'?2:1.5,'stroke-dasharray':role==='Strong'?'8 3':'3 4'});const label=add('text',{x:1080,y:Y+(p.side==='high'?-7:14),fill:levelColor,'text-anchor':'end','font-size':12},role+' '+(p.side==='high'?'High':'Low'));const info=`${role} ${p.side} ${fmt(p.price_units)} · wick ${utc(p.source_minute_ms)} · qualified ${utc(p.qualified_at_ms)}${p.established_by?' · '+p.established_by:''}`;inspect(line,info);inspect(label,info)}}
}
for(const id of ['method','density','cutoff','raw','breaks','levels','initial'])$(id).addEventListener('input',draw);$('prev').onclick=()=>{$('cutoff').value=Math.max(0,Number($('cutoff').value)-1);draw()};$('next').onclick=()=>{$('cutoff').value=Math.min(n,Number($('cutoff').value)+1);draw()};draw();</script></html>'''


def render(data):
    return HTML.replace('__DATA__',json.dumps(data,separators=(',',':'),allow_nan=False).replace('<','\\u003c'))


def utc_ms(value):
    t=datetime.fromisoformat(value)
    if t.tzinfo is None:
        t=t.replace(tzinfo=timezone.utc)
    if t.utcoffset().total_seconds()!=0:
        raise ValueError('UTC timestamps only')
    return int(t.timestamp()*1000)


def main():
    from research_poc.storage.configured import InspectionHistory
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--timeframe',choices=tuple(WIDTHS),default='15m')
    p.add_argument('--start',required=True)
    p.add_argument('--end',required=True)
    p.add_argument('--minute-informed',action='store_true')
    p.add_argument('--responsive',action='store_true',help='use v2 continuously updated internal references')
    a=p.parse_args()
    data=collect(InspectionHistory(),a.timeframe,utc_ms(a.start),utc_ms(a.end),a.minute_informed,responsive=a.responsive)
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',suffix='.html',prefix='smc-internal-',delete=False) as f:
        f.write(render(data)); path=Path(f.name)
    print(path)


if __name__=='__main__':
    main()
