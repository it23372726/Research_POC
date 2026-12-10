import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { extendWindow, startWindow, readPreferences, windowLimit } from './window';
import {eligibleFrame,frameReady,advanceWindow,inspectorWidth} from './replayFrame';
import type {Frame} from './replayFrame';
import type { CandleWindow, Direction } from './window';
import { checkedDeveloping, checkedEngine, enginePath, eventLineOrigin, isExternalEngine, isHierarchyEngine, isHierarchyBreakEngine, isCycleEngine, isAdaptiveEngine, isAdaptiveStructureEngine, isAdaptiveLifecycleEngine, isRangeEngine } from './replay';
import type { Developing, EngineId, EngineResult } from './replay';
import {visibleDrawings} from './referenceVisuals';
import {ReferenceRuns} from './ReferenceRuns';
import {TimeframePicker,EnginePicker,ToolButton,WorkspaceDialog,UiIcon} from './WorkspaceControls';
import {engineLabel,formatReplayStep} from './workspaceLayout';
import {readAppearance,replayStart,priceChange} from './workspaceUi';
import type {InspectorTab} from './workspaceUi';
import type { FormEvent, PointerEvent as ReactPointerEvent, KeyboardEvent as ReactKeyboardEvent, CSSProperties } from 'react';
import { Chart } from './Chart';
import { checkedPage, formatUnits, inputUtc, latest, parseUtc, queryPath, stepReplay, utc } from './model';
import type { Annotation, Candle, Interval, Metadata, Page, Position } from './model';

async function getJson(path: string, signal: AbortSignal): Promise<unknown> {
  const response = await fetch(path, {signal, cache: 'no-store'});
  if (!response.ok) throw Error('Local API request failed (' + response.status + '). Check the backend terminal.');
  return response.json();
}

function Inspector({row, annotation, meta, partial, engine, engineError, showDashboard, tab, onTab, onClose, onJump}: {row?: Candle; annotation?: Annotation; meta: Metadata; partial: Developing | null; engine?: EngineResult; engineError?: string; showDashboard:boolean; tab:InspectorTab; onTab:(tab:InspectorTab)=>void; onClose:()=>void; onJump:(ms:number)=>void}) {
  const price = (v: string) => formatUnits(v, meta.price_scale);
  const fields = row ? [
    ['Open time', utc(row.open_time_ms)], [row.is_closed ? 'Available at' : 'Nominal close boundary', utc(row.available_at_ms)],
    ['Open', price(row.open_price_units)], ['High', price(row.high_price_units)],
    ['Low', price(row.low_price_units)], ['Close', price(row.close_price_units)],
    ['Base volume (BTC)', formatUnits(row.base_volume_units, meta.base_volume_scale)],
    ['Quote volume (USDT)', formatUnits(row.quote_volume_units, meta.quote_volume_scale)],
    ['Trade count', row.trade_count], ['First observed minute', utc(row.first_input_ms)],
    ['Last observed minute', utc(row.last_input_ms)], ['High-source minute', utc(row.high_source_ms)],
    ['Low-source minute', utc(row.low_source_ms)], ['Observed / expected', row.observed_count + ' / ' + row.expected_count],
    ['Completeness', !row.is_closed ? 'Developing (not an engine input)' : row.is_complete ? 'Complete' : 'Incomplete'],
    ['Actual trades', annotation?.has_trades ? 'Present' : 'None'],
    ['Source quality', annotation?.source_quality.replaceAll('_', ' ') ?? 'Unknown'],
  ] : [];
  const dashboard=engine?.available?engine.reference_visuals?.dashboard:null;
  const labels:Record<string,string>={ready:'4H readiness',ready_since_ms:'Ready since (availability)',direction:'4H confirmed direction',phase:'4H phase',priming_direction:'4H priming direction',cycle:'4H current cycle',priming_price_units:'Priming invalidation',last_priming_reset_ms:'Last priming reset (availability)',weak_price_units:'Weak target',candidate_strong_price_units:'Candidate Strong',protected_price_units:'Protected Strong',protected_provenance:'Protection provenance',evidence_bull:'Sequential evidence bull',evidence_bear:'Sequential evidence bear',prior_structure_scale:'15M prior structural scale',prior_vol4:'Prior 4H volatility',last_internal_failed_ms:'Last internal Failed CHoCH (availability)',anchor_ms:'Pullback anchor',structural_seen:'Opposite structure seen',progress:'Counter progress',revision:'Pullback revision',processed:'15M processed',first_open_ms:'First processed open',last_open_ms:'Last processed open'};
  return <aside className="inspector">
    <div className="inspector-head"><strong>Research inspector</strong><button title="Close inspector" aria-label="Close inspector" onClick={onClose}>×</button></div>
    <nav className="inspector-tabs" aria-label="Inspector sections">{(["state","candle","events","data"] as const).map(t=><button key={t} aria-pressed={tab===t} onClick={()=>onTab(t)}>{t==="state"?"Structure":t==="candle"?"Candle":t==="events"?"Events":"Data"}</button>)}</nav>
    <div className="inspector-scroll">
    <section hidden={tab!=="state"}>
    {engine?.available&&engine.in_range&&<div className="state-summary"><span>15M</span><strong>{engine.snapshot?.decision_state??"Uninitialized"}</strong><span>4H</span><strong>{engine.snapshot?.context_state??"Uninitialized"}</strong><small>{engine.snapshot?"State at "+utc(engine.snapshot.at_ms):"No completed decision yet"}</small></div>}
    {showDashboard&&dashboard&&<><div className="panel-title">V12.1.3 state dashboard</div><dl>{Object.entries(dashboard).map(([k,v])=><div key={k}><dt>{labels[k]??k}</dt><dd>{v===null?'—':k.endsWith('_price_units')?price(String(v)):k.endsWith('_ms')?utc(Number(v)):typeof v==='number'&&!Number.isInteger(v)?v.toFixed(3):String(v)}</dd></div>)}</dl><p className="small muted">Persisted candidate state. Prior scales and availability times are explicit; exact Pine outcome-text fields are not exported.</p></>}

    </section>
    <section hidden={tab!=="candle"}>
    <div className="panel-title">Candle inspector <span className="tag">UTC</span></div>
    <p className="muted small">Click a candle to inspect its exact values and source minutes.</p>
    {row ? <dl>{fields.map(([key, value]) => <div key={key}><dt>{key}</dt><dd>{value}</dd></div>)}</dl>
      : <p className="muted">No eligible candle selected.</p>}
    {row && !row.is_closed && partial && <p className="small">Observed through {utc(partial.observed_through_ms)} · {row.observed_count}/{partial.elapsed_expected_count} elapsed minutes · {partial.prefix_complete ? 'prefix complete' : 'prefix missing slots'}</p>}
    </section>
    <section hidden={tab!=="data"}>
    <div className="section-title">Dataset provenance</div>
    <p className="small">Aggregation V{meta.aggregation_version} · {meta.status.replaceAll('_', ' ')}</p>
    <p className="muted small">Canonical</p><code title={meta.canonical_fingerprint}>{meta.canonical_fingerprint}</code>
    <p className="muted small">Derived</p><code title={meta.derived_fingerprint}>{meta.derived_fingerprint}</code>
    <p className="muted small">Quality evidence</p><code>{meta.quality_fingerprint ?? 'Not available'}</code>
    </section>
    <section hidden={tab!=="state"&&tab!=="events"&&tab!=="data"}>
    <div className="section-title">Market engine</div>
    {engineError ? <p className="error">{engineError}</p> : !engine ? <p className="muted small">No engine selected.</p> :
      !engine.available ? <p className="muted small">{engine.reason}</p> :
      <><p className="warning small">{engine.diagnostic_only ? "Diagnostic only · NOT SMC" : isAdaptiveLifecycleEngine(engine.engine_id)?"Adaptive SMC V2 · lifecycle · not accepted":isAdaptiveStructureEngine(engine.engine_id)?"Adaptive SMC · active progression · not accepted":isAdaptiveEngine(engine.engine_id)?"Adaptive Legs · selection only · not accepted":isRangeEngine(engine.engine_id)?"Range-owned Swing + Internal · not accepted":isCycleEngine(engine.engine_id)?"Nested Cycles · experimental · not accepted":isHierarchyBreakEngine(engine.engine_id)?"Hierarchy Swing Structure · experimental · not accepted":isHierarchyEngine(engine.engine_id)?"Swing hierarchy · selection only · not accepted":isExternalEngine(engine.engine_id)?"Experimental Swing Structure · not accepted":((engine.engine_id==="reference15-primary4"||engine.engine_id==="reference15-pine")?"V12.1.3 15M + 4H Goal 1 candidate · parity not verified":"V12.1.3 15M candidate · parity not verified")}</p>
      <p className="small">{engine.engine_id}{engine.primary_mode ? " · "+engine.primary_mode : ""}{engine.initialization_profile ? " · "+engine.initialization_profile.replaceAll("_"," ") : ""}{engine.tick_units ? " · tick "+formatUnits(String(engine.tick_units),meta.price_scale) : ""}</p><code>{engine.run_fingerprint}</code>
      <p className="small muted">Coverage: {utc(engine.start_ms)} to {utc(engine.end_ms)}</p>
      {tab==="data"&&engine.settings&&<details><summary>Run settings (immutable)</summary><dl>{Object.entries({...engine.settings,...Object.fromEntries(Object.entries(engine.primary_settings??{}).map(([k,v])=>["4H "+k,v]))}).map(([k,v])=><div key={k}><dt>{k.replaceAll("_"," ")}</dt><dd>{String(v)}</dd></div>)}</dl>{engine.reference_source_sha256&&<><p className="small muted">Pine source hash</p><code>{engine.reference_source_sha256}</code></>}</details>}
      {!engine.in_range ? <p>Cutoff outside selected engine run.</p> : <>
        {tab==="state"&&<>
        {engine.snapshot?.diagnostics.map((note,i)=><p key={i} className="small">{note}</p>)}
        <details><summary>Active levels ({engine.snapshot?.levels.length ?? 0})</summary>
          {engine.snapshot?.levels.map(l=><div key={l.level_id} className="engine-detail"><b>{l.timeframe} · {l.cycle_scope?l.cycle_scope+' · ':''}{l.role}</b>{l.cycle_id&&<div>Cycle: {l.cycle_id}</div>}{l.parent_cycle_id&&<div>Parent: {l.parent_cycle_id}</div>}{l.range_id&&<div>Range: {l.range_id}</div>}<div>{formatUnits(l.price_units,meta.price_scale)}</div><div>Origin: {utc(l.origin_ms)}</div>{l.source_minute_ms!=null&&<div>Source minute: {utc(l.source_minute_ms)}</div>}{l.provenance&&<div>Provenance: {l.provenance}</div>}<div>Qualified: {utc(l.qualified_at_ms)}</div></div>)}
        </details></>}
        {tab==="events"&&<details open><summary>Events in window ({engine.events.length})</summary>
          {engine.events.slice(-100).reverse().map(e=><div key={e.event_id} className="engine-detail"><b>{e.timeframe} · {e.cycle_scope?e.cycle_scope+' · ':''}{e.kind}</b>{e.next_cycle_id&&<div>New cycle: {e.next_cycle_id}</div>}{e.closed_cycle_id&&<div>Consumed cycle: {e.closed_cycle_id}</div>}{e.cycle_scope==='internal'&&<div>Parent: {e.parent_cycle_id??'unresolved'}</div>}{e.range_id&&<div>Range: {e.range_id}</div>}{e.context4h_range_id&&<div>4H context: {e.context4h_range_id}</div>}<div>{formatUnits(e.level_price_units,meta.price_scale)}</div><div>Origin: {utc(e.origin_ms)}</div>{e.source_minute_ms!=null&&<div>Source minute: {utc(e.source_minute_ms)}</div>}{e.provenance&&<div>Provenance: {e.provenance}</div>}<div>Qualified: {utc(e.qualified_at_ms)}</div><div>Line start: {utc(eventLineOrigin(e))}</div><div>Trigger open: {utc(e.trigger_open_ms)}</div><div>Confirmed: {utc(e.confirmed_at_ms)}</div>{e.promoted&&<div>Promoted {e.promoted.role}: {formatUnits(e.promoted.price_units,meta.price_scale)} · {utc(e.promoted.origin_ms)}</div>}{e.transition_anchor_ms!=null&&<div>Transition trigger: {utc(e.transition_anchor_ms)}</div>}<div>{e.reason}{e.adaptive_break_basis&&' · '+e.adaptive_break_basis}</div>{e.lifecycle_before&&<div>Phase: {e.lifecycle_before} → {e.lifecycle_after} · confirmed {e.confirmed_before??'none'} → {e.confirmed_after??'none'}</div>}<button className="event-jump" onClick={()=>onJump(e.confirmed_at_ms)}>Go to confirmation</button></div>)}
          {engine.events.length>100 && <p className="small muted">Latest 100 listed; chart receives all eligible events.</p>}
        </details>}
      </>}</>}
    </section></div>
  </aside>;
}

function Workspace({meta}: {meta: Metadata}) {
  const [tf, setTf] = useState<Interval>('15m');
  const [cutoff, setCutoff] = useState(meta.cutoff_ms);
  const [date, setDate] = useState(inputUtc(meta.cutoff_ms));
  const [pos, setPos] = useState<Position>(latest);
  const [selected, setSelected] = useState<number | null>(null);
  const [retry, setRetry] = useState(0);
  const [frame,setFrame]=useState<Frame>();
  const committed=useRef<Frame|undefined>(undefined);
  const [frameError,setFrameError]=useState<{key:string;message:string}>();
  const [dateError, setDateError] = useState('');
  const [prefs, setPrefs] = useState(() => {
    try { return readPreferences(localStorage.getItem('research-poc-display-v1')); }
    catch { return readPreferences(null); }
  });
  const [appearance,setAppearance]=useState(()=>{try{return readAppearance(localStorage.getItem('research-poc-appearance-v1'));}catch{return readAppearance(null);}});
  const [inspectorTab,setInspectorTab]=useState<InspectorTab>('state');
  const [hovered,setHovered]=useState<number|null>(null);
  const [choosingReplay,setChoosingReplay]=useState(false);
  const [showLayers,setShowLayers]=useState(false);
  const [settingsTab,setSettingsTab]=useState<'canvas'|'layers'>('canvas');
  const [replayOpen,setReplayOpen]=useState(true);
  const [focusChart,setFocusChart]=useState(false);
  const [viewReset,setViewReset]=useState(0);
  const [playing, setPlaying] = useState(false);
  const [stepMinutes, setStepMinutes] = useState<1 | 15 | 240>(15);
  const [showDeveloping, setShowDeveloping] = useState(true);
  const [engineId, setEngineId] = useState<EngineId | 'off'>('reference15-primary4');
  const [overlay15, setOverlay15] = useState(false);
  const [overlay4h, setOverlay4h] = useState(true);
  const [showRuns,setShowRuns]=useState(false);
  const [runRevision,setRunRevision]=useState(0);
  const [displayStartOverride,setDisplayStartOverride]=useState<number|null>(null);
  const [weakStrong,setWeakStrong]=useState(true);
  const [adaptiveContext,setAdaptiveContext]=useState(true);
  const [adaptiveEvents,setAdaptiveEvents]=useState(true);
  const [referenceBreaks,setReferenceBreaks]=useState(false);
  const [cycleOuter,setCycleOuter]=useState(true);
  const [cycleInner,setCycleInner]=useState(true);
  const [rangeLayers,setRangeLayers]=useState({swing4:true,internal4:true,swing15:true,internal15:true});
  const [swings,setSwings]=useState(true);
  const [candidates,setCandidates]=useState(true);
  const [showDashboard,setShowDashboard]=useState(true);
  const [follow,setFollow]=useState(true);
  const viewportAnchor=useRef<number|null>(null);
  const [panelWidth,setPanelWidth]=useState(()=>{try{return inspectorWidth(Number(localStorage.getItem('research-poc-panel-width')??320));}catch{return 320;}});
  const bodyRef=useRef<HTMLDivElement>(null);
  const resize=useRef<{x:number;width:number}|null>(null);
  const [edgeError, setEdgeError] = useState('');
  const [edgeLoading, setEdgeLoading] = useState(false);
  const edgeRequest = useRef<AbortController | null>(null);
  useEffect(() => {
    try { localStorage.setItem('research-poc-display-v1', JSON.stringify(prefs)); }
    catch { /* Storage disabled: preferences are session-only. */ }
  }, [prefs]);
  useEffect(()=>{try{localStorage.setItem('research-poc-appearance-v1',JSON.stringify(appearance));}catch{/* optional */}},[appearance]);
  useEffect(()=>{try{localStorage.setItem('research-poc-panel-width',String(panelWidth));}catch{/* optional */}},[panelWidth]);
  const path=queryPath(tf,cutoff,pos);
  const external=isExternalEngine(engineId);
  const cycles=isCycleEngine(engineId);
  const owned=isRangeEngine(engineId);
  const adaptive=isAdaptiveEngine(engineId);
  const adaptiveSMC=isAdaptiveStructureEngine(engineId);
  const lifecycle=isAdaptiveLifecycleEngine(engineId);
  const hierarchy=isHierarchyEngine(engineId);
  const hierarchyBreaks=isHierarchyBreakEngine(engineId);
  const combined=engineId==='reference15-primary4'||engineId==='reference15-pine';
  const scope=[tf,pos.direction,pos.cursor,showDeveloping,engineId,runRevision].join('|');
  const key=scope+'|'+cutoff+'|'+retry;
  const displayed=eligibleFrame(frame,scope,cutoff);
  const ready=frameReady(displayed,key);
  const error=frameError?.key===key?frameError.message:undefined;
  const pending=!ready&&!error;
  const window=displayed?.window;
  const page=window?.page;
  const partial=displayed?.partial??null;
  const engine=displayed?.engine??undefined;
  const displayedCutoff=displayed?.cutoff??cutoff;

  const fetchEngine=useCallback(async (w:CandleWindow,d:Developing|null,t:number,signal:AbortSignal)=>{
    if(engineId==='off')return null;
    const first=w.page.rows[0],last=w.page.rows.at(-1);
    const start=first?.open_time_ms??d?.row.open_time_ms??Math.max(0,t-1);
    const end=Math.max(start+1,d?t:last?.available_at_ms??t);
    const url=enginePath(engineId,start,end,t)+(combined?'&visuals=true&refresh='+runRevision:'');
    return checkedEngine(await getJson(url,signal),engineId,t,meta);
  },[engineId,combined,runRevision,meta]);
  const commitFrame=useCallback((value:Frame)=>{
    committed.current=value;setFrame(value);
  },[]);
  useEffect(()=>{
    const controller=new AbortController();
    setFrameError(undefined);
    setEdgeError('');
    setEdgeLoading(false);
    const previous=committed.current;
    const isLatest=pos.cursor===null&&pos.direction==='backward';
    async function fetchFrame(){
      const [fresh,developing]=await Promise.all([
        getJson(path,controller.signal).then(v=>checkedPage(v,tf,cutoff,meta)),
        showDeveloping&&isLatest?getJson('/api/developing?'+new URLSearchParams({interval:tf,as_of_ms:String(cutoff)}),controller.signal)
          .then(v=>checkedDeveloping(v,tf,cutoff,meta)):Promise.resolve(null)
      ]);
      const next=previous?.scope===scope&&previous.generation===retry&&previous.cutoff<cutoff
        ?advanceWindow(previous.window,fresh,pos,windowLimit,viewportAnchor.current)
        :startWindow(fresh,pos);
      const d=next.later?null:developing;
      const e=await fetchEngine(next,d,cutoff,controller.signal);
      if(!controller.signal.aborted)commitFrame({key,scope,cutoff,generation:retry,window:next,partial:d,engine:e});
    }
    fetchFrame().catch(e=>{if(!controller.signal.aborted)setFrameError({key,message:String(e.message??e)});});
    return ()=>{controller.abort();edgeRequest.current?.abort();edgeRequest.current=null;};
  },[key,path,scope,tf,cutoff,retry,meta,pos,showDeveloping,fetchEngine,commitFrame]);

  const loadEdge=useCallback(async(direction:Direction)=>{
    if(!ready||!displayed||!window||!page?.rows.length||edgeRequest.current||edgeError||
       !(direction==='backward'?window.earlier:window.later))return;
    const cursor=direction==='backward'?page.rows[0].open_time_ms:page.rows.at(-1)!.open_time_ms;
    const controller=new AbortController();
    edgeRequest.current=controller;
    setEdgeLoading(true);
    try{
      const fresh=checkedPage(await getJson(queryPath(tf,cutoff,{direction,cursor}),controller.signal),tf,cutoff,meta);
      const next=extendWindow(window,fresh,direction);
      const d=showDeveloping&&!next.later
        ?checkedDeveloping(await getJson('/api/developing?'+new URLSearchParams({interval:tf,as_of_ms:String(cutoff)}),controller.signal),tf,cutoff,meta):null;
      const e=await fetchEngine(next,d,cutoff,controller.signal);
      if(!controller.signal.aborted)commitFrame({key,scope,cutoff,generation:retry,window:next,partial:d,engine:e});
    }catch(e){
      if(!controller.signal.aborted)setEdgeError(e instanceof Error?e.message:String(e));
    }finally{
      if(edgeRequest.current===controller){edgeRequest.current=null;setEdgeLoading(false);}
    }
  },[ready,displayed,window,page,edgeError,tf,cutoff,retry,meta,key,scope,showDeveloping,fetchEngine,commitFrame]);

  const first=page?.rows[0],last=page?.rows.at(-1);
  const selectedPartial=partial&&selected===partial.row.open_time_ms;
  const index=page?.rows.findIndex(r=>r.open_time_ms===selected)??-1;
  const selectedIndex=index>=0?index:(page?.rows.length??0)-1;
  const row=selectedPartial?partial.row:page?.rows[selectedIndex]??partial?.row;
  const hoveredRow=partial&&hovered===partial.row.open_time_ms?partial.row:page?.rows.find(r=>r.open_time_ms===hovered);
  const headerRow=hoveredRow??row;
  const change=headerRow?priceChange(headerRow.open_price_units,headerRow.close_price_units):null;
  const annotation=row&&!row.is_closed?partial?.annotation:page?.inspection_metadata.annotations[selectedIndex];
  const enabled = useCallback((tf:string)=>tf==='15m'?overlay15:overlay4h,[overlay15,overlay4h]);
  const displayStart=combined?(displayStartOverride??(engine?.available?engine.start_ms:0)):0;
  const visual=engine?.available?engine.reference_visuals:null;
  const cycleEnabled=(scope?:string,timeframe?:string)=>owned?(timeframe==='4h'?(scope==='internal'?rangeLayers.internal4:rangeLayers.swing4):(scope==='internal'?rangeLayers.internal15:rangeLayers.swing15)):!cycles||(scope==='external'?cycleOuter:scope==='internal'?cycleInner:true);
  const events=useMemo(()=>engine?.available&&engine.in_range?engine.events.filter(e=>enabled(e.timeframe)&&cycleEnabled(e.cycle_scope,e.timeframe)&&(!adaptiveSMC||adaptiveEvents)&&(!lifecycle||e.kind!=='Reference Break'||referenceBreaks)&&e.confirmed_at_ms>=displayStart):[],[engine,enabled,displayStart,cycles,cycleOuter,cycleInner,adaptiveSMC,adaptiveEvents,lifecycle,referenceBreaks,owned,rangeLayers]);
  const levels=useMemo(()=>engine?.available&&engine.in_range&&!visual?(engine.snapshot?.levels??[]).filter(l=>enabled(l.timeframe)&&cycleEnabled(l.cycle_scope,l.timeframe)&&(!external||(adaptiveSMC&&l.role.startsWith('Context')?adaptiveContext:l.role.startsWith('Developing')?candidates:weakStrong))):[],[engine,visual,enabled,external,candidates,weakStrong,cycles,cycleOuter,cycleInner,adaptiveSMC,adaptiveContext,owned,rangeLayers]);
  const drawings=useMemo(()=>{
    if(adaptive){
      if(!engine?.available||!engine.in_range)return [];
      const all=(engine.external_swings??[]).filter(s=>enabled(s.timeframe));
      const selected=candidates?all.filter(s=>s.adaptive_role==='selected'):[];
      const used=new Set(selected.map(s=>s.timeframe+':'+s.source_minute_ms+':'+s.side));
      return [...selected,...(swings?all.filter(s=>s.adaptive_role==='raw'&&!used.has(s.timeframe+':'+s.source_minute_ms+':'+s.side)):[])];
    }
    if(hierarchy){
      if(!engine?.available||!engine.in_range)return [];
      const all=(engine.external_swings??[]).filter(s=>enabled(s.timeframe));
      const selected=candidates?all.filter(s=>s.hierarchy_role==='selected'):[];
      const used=new Set(selected.map(s=>s.timeframe+':'+s.source_minute_ms+':'+s.side));
      return [...selected,...(swings?all.filter(s=>s.hierarchy_role==='ranked'&&!used.has(s.timeframe+':'+s.source_minute_ms+':'+s.side)):[])];
    }
    return external?(engine?.available&&swings?(engine.external_swings??[]).filter(s=>enabled(s.timeframe)):[]):visual?visibleDrawings(visual,{start:displayStart,weakStrong,swings,candidates}):[];
  },[adaptive,hierarchy,external,engine,enabled,visual,displayStart,weakStrong,swings,candidates]);
  const goTo = useCallback((value: number) => {
    setCutoff(Math.max(meta.first_ms, Math.min(meta.cutoff_ms, value)));
    setDate(inputUtc(Math.max(meta.first_ms, Math.min(meta.cutoff_ms, value))));
    setDateError('');
  }, [meta]);
  const manualGoTo=useCallback((value:number)=>{setPlaying(false);setChoosingReplay(false);setHovered(null);setPos(latest);setFollow(true);viewportAnchor.current=null;setSelected(null);setRetry(n=>n+1);goTo(value);},[goTo]);
  const stepTo=useCallback((value:number)=>{setPlaying(false);setChoosingReplay(false);goTo(value);},[goTo]);
  const onViewport=useCallback((anchor:number|null,near:boolean)=>{viewportAnchor.current=anchor;if(!near)setFollow(false);},[]);
  function followReplay(){setFollow(true);viewportAnchor.current=null;setPos(latest);setRetry(n=>n+1);}
  function resizeStart(e:ReactPointerEvent<HTMLDivElement>){if(e.button!==0)return;resize.current={x:e.clientX,width:panelWidth};e.currentTarget.setPointerCapture(e.pointerId);}
  function resizeMove(e:ReactPointerEvent<HTMLDivElement>){if(resize.current)setPanelWidth(inspectorWidth(resize.current.width+resize.current.x-e.clientX,bodyRef.current?.clientWidth));}
  function resizeKey(e:ReactKeyboardEvent<HTMLDivElement>){if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();setPanelWidth(w=>inspectorWidth(w+(e.key==='ArrowLeft'?16:-16),bodyRef.current?.clientWidth));}}
  function selectBar(ms:number){
    if(choosingReplay){
      const start=ready?replayStart(page?.rows??[],ms,meta.first_ms,displayedCutoff):null;
      if(start!==null)manualGoTo(start);
      else setDateError('Choose a completed candle in the current chart window.');
      return;
    }
    setSelected(ms);
    setInspectorTab('candle');
  }
  useEffect(() => {
    if(!playing||choosingReplay||showRuns)return;
    if(error||cutoff>=meta.cutoff_ms){setPlaying(false);return;}
    if(!ready||edgeLoading)return;
    if(engineId!=='off'&&(!engine?.available||!engine.in_range)){setPlaying(false);return;}
    const timer=setTimeout(()=>{if(!edgeRequest.current)goTo(stepReplay(cutoff,1,meta,stepMinutes));},1000/prefs.speed);
    return ()=>clearTimeout(timer);
  },[playing,ready,error,edgeLoading,cutoff,meta,prefs.speed,goTo,stepMinutes,engineId,engine,choosingReplay,showRuns]);
  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if(event.key==='Escape'&&!showRuns&&!showLayers){setChoosingReplay(false);setDateError('');setShowLayers(false);setFocusChart(false);return;}
      if (showRuns||showLayers||choosingReplay||event.defaultPrevented || event.ctrlKey || event.metaKey || event.altKey ||
          (event.target instanceof HTMLElement && (event.target.isContentEditable ||
           ['INPUT','SELECT','TEXTAREA','BUTTON','A'].includes(event.target.tagName)))) return;
      if (event.code === 'Space' && !event.repeat) {
        event.preventDefault();
        if(playing||ready&&cutoff<meta.cutoff_ms){setReplayOpen(true);setPlaying(v=>!v);}
      } else if (event.key === '[' || event.key === ']') {
        event.preventDefault();
        if(ready&&!edgeLoading)stepTo(stepReplay(cutoff, event.key === '[' ? -1 : 1, meta, stepMinutes));
      }
    }
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [cutoff,meta,stepTo,stepMinutes,showRuns,showLayers,choosingReplay,ready,edgeLoading,playing]);
  function jump(event: FormEvent) {
    event.preventDefault();
    try {
      const t = parseUtc(date);
      if (t < meta.first_ms || t > meta.cutoff_ms) throw Error('Choose a UTC time within dataset coverage.');
      manualGoTo(t);
    } catch (error) { setDateError(error instanceof Error ? error.message : 'Invalid date'); }
  }
  function move(direction: 'forward' | 'backward', cursor: number) {
    setPos({direction, cursor});setFollow(false);viewportAnchor.current=null;
    setSelected(null);setHovered(null);
  }

  function openSettings(tab:'canvas'|'layers'){
    setPlaying(false);setChoosingReplay(false);setSettingsTab(tab);setShowLayers(true);
  }
  function toggleInspector(){
    if(focusChart){setFocusChart(false);setPrefs(p=>({...p,inspector:true}));}
    else setPrefs(p=>({...p,inspector:!p.inspector}));
  }
  function toggleReplay(){
    if(replayOpen){setPlaying(false);setChoosingReplay(false);}
    setReplayOpen(v=>!v);
  }
  return <main className={"workspace theme-"+appearance.theme+(focusChart?" chart-focus":"")}>
    <header className="workspace-toolbar" aria-label="Chart toolbar">
      <div className="toolbar-group identity-group"><span className="brand-mark" title="Research POC · Market Structure Lab">R</span><div className="symbol-lockup"><strong>{meta.symbol}</strong><span>PERPETUAL · BINANCE</span></div></div>
      <div className="toolbar-group"><TimeframePicker value={tf} onChange={t=>{setPlaying(false);setTf(t);setPos(latest);setFollow(true);viewportAnchor.current=null;setSelected(null);setHovered(null);setChoosingReplay(false);}}/></div>
      <div className="toolbar-group engine-group"><EnginePicker value={engineId} onChange={id=>{setPlaying(false);setDisplayStartOverride(null);if(isExternalEngine(id)&&!external){setOverlay15(tf!=='4h');setOverlay4h(tf==='4h');setSwings(false);}if(isAdaptiveLifecycleEngine(id)!==lifecycle){setReferenceBreaks(false);setWeakStrong(true);setAdaptiveEvents(true);}if(isAdaptiveStructureEngine(id)!==adaptiveSMC){setWeakStrong(true);setAdaptiveContext(true);setAdaptiveEvents(true);}if(isAdaptiveEngine(id)!==adaptive){setSwings(false);setCandidates(true);}if(isHierarchyEngine(id)!==hierarchy||isHierarchyBreakEngine(id)!==hierarchyBreaks){setSwings(false);setCandidates(!isHierarchyBreakEngine(id));setWeakStrong(true);}if(isRangeEngine(id)&&!owned){setRangeLayers({swing4:true,internal4:true,swing15:true,internal15:true});setSwings(false);setCandidates(false);setWeakStrong(true);}setEngineId(id);}}/><ToolButton disabled={external} icon="settings" label="Reference engine settings / runs" onClick={()=>{setPlaying(false);setChoosingReplay(false);setShowRuns(true);}}/></div>
      <div className="toolbar-group replay-group"><ToolButton icon="replay" label="Replay" text pressed={replayOpen} onClick={toggleReplay}/></div>
      <div className="toolbar-spacer"/>
      <div className="toolbar-group toolbar-end">
        <ToolButton icon="layers" label="Structure visibility" onClick={()=>openSettings('layers')}/>
        <ToolButton icon="settings" label="Chart settings" onClick={()=>openSettings('canvas')}/>
        <ToolButton icon="panel" label="Research inspector" pressed={prefs.inspector&&!focusChart} onClick={toggleInspector}/>
        <ToolButton icon={focusChart?'minimize':'maximize'} label={focusChart?'Exit chart focus':'Chart focus'} pressed={focusChart} onClick={()=>{setFocusChart(v=>!v);setShowLayers(false);}}/>
      </div>
    </header>
    <div className="quality-strip" title="Quality annotations are retrospective, not trading features."><span className="quality-dot"/> Provisional historical data <span className="muted">· Archive/API disagreements flagged · Retrospective annotations · Not training-approved</span><span className="quality-tail">Parity pending · UTC</span></div>
    <div ref={bodyRef} style={{"--inspector-width":panelWidth+"px"} as CSSProperties} className={prefs.inspector&&!focusChart ? "body resizable" : "body without-inspector"}>
      <section className="chart-panel">
        <div className="chart-heading"><div className="chart-symbol"><strong>{meta.symbol} perpetual · {tf.toUpperCase()}</strong> <span className="muted">BINANCE</span></div>
          {headerRow && <div className="ohlc" title={"Candle "+utc(headerRow.open_time_ms)}>{(['open','high','low','close'] as const).map(k =>
            <span key={k}>{k[0].toUpperCase()} <b>{formatUnits(headerRow[k === 'open' ? 'open_price_units' : k === 'high' ? 'high_price_units' : k === 'low' ? 'low_price_units' : 'close_price_units'], meta.price_scale)}</b></span>)}{change&&<span className={change.positive?"price-up":"price-down"}>{change.positive?"+":"−"}{formatUnits(change.units,meta.price_scale)} ({change.positive?"+":"−"}{change.percent}%)</span>}</div>}</div>
        <div className="legend small"><span><i className="dot amber-dot"/> Source disagreement</span><span><i className="dot purple-dot"/> Unverified window</span><span><i className="dot yellow-dot"/> Incomplete</span><span><i className="dot gray-dot"/> No trades</span></div>
        <div className="indicator-status">
          <span className="indicator-name" title={engineLabel(engineId)}>{engineLabel(engineId)}</span>
          <button className="indicator-toggle" aria-pressed={overlay15} onClick={()=>setOverlay15(v=>!v)}>15M</button>
          <button className="indicator-toggle" disabled={engineId==='reference15-history'||engineId==='reference15-candidate'} aria-pressed={overlay4h&&engineId!=='reference15-history'&&engineId!=='reference15-candidate'} onClick={()=>setOverlay4h(v=>!v)}>4H</button>
          {engine?.available&&engine.initialization_profile&&<span className="indicator-mode">{engine.primary_mode==='choch_only'?'CHoCH-only':engine.primary_mode??'Reference'}</span>}
          {engineId!=='off'&&<span className="indicator-message" title={error??(!engine?'Loading engine output':!engine.available?engine.reason:!engine.in_range?'Outside selected engine run coverage':engine.diagnostic_only?'Diagnostic output only — NOT SMC':lifecycle?'Adaptive SMC V2 · lifecycle':adaptiveSMC?'Adaptive SMC · active progression':adaptive?'Adaptive Legs · selection only':hierarchyBreaks?'Hierarchy Swing Structure · validation pending':hierarchy?'Swing hierarchy · scale selection only':owned?'Range-owned Swing + Internal · validation pending':external?'Experimental Swing Structure · visual validation pending':'Reference candidate · parity pending')}>{error?'Engine request failed':!engine?'Loading engine…':!engine.available?engine.reason:!engine.in_range?'Outside run coverage':engine.diagnostic_only?'Diagnostic only · NOT SMC':lifecycle?'Adaptive SMC V2 · lifecycle':adaptiveSMC?'Adaptive SMC · active progression':adaptive?'Adaptive Legs · selection only':hierarchyBreaks?'Hierarchy Swing Structure':hierarchy?'Swing hierarchy · no BOS/CHoCH yet':owned?'Range-owned Swing + Internal':external?'Experimental Swing Structure':'Reference candidate · parity pending'}</span>}
        </div>
        {choosingReplay&&<div className="replay-pick-banner">Choose a completed candle. Replay starts at its opening time, with that candle hidden. <button onClick={()=>{setChoosingReplay(false);setDateError('');}}>Cancel (Esc)</button></div>}


        {page && (page.rows.length || partial) ? <Chart key={tf} page={page} meta={meta} onSelect={selectBar} onHover={setHovered} onViewport={onViewport} appearance={appearance} viewReset={viewReset+':'+displayed?.generation} choosingReplay={choosingReplay} onEdge={loadEdge} showVolume={prefs.volume} visible={prefs.visible} canEarlier={ready&&!!window?.earlier} canLater={ready&&!!window?.later} developing={partial} events={events} levels={levels} drawings={drawings} displayStart={displayStart} followLatest={follow&&!window?.later&&pos.cursor===null}/>
          : <div className="empty">{error ? <><p>{error}</p><button onClick={() => setRetry(n => n+1)}>Retry</button></>
            : page ? <p>No completed observed candle in this page. Return to latest or change cutoff.</p> : <p>Loading historical window…</p>}</div>}
        {edgeError && <div className="edge-notice" role="alert">{edgeError} <button onClick={()=>setEdgeError("")}>Clear error / scroll to retry</button></div>}
        <div className="chart-navigation" aria-label="Chart navigation">
          <button disabled={!ready||!first||!window?.earlier||edgeLoading} onClick={()=>first&&move('backward',first.open_time_ms)} title="Load earlier history">‹ Earlier</button>
          <button disabled={!ready||!last||!window?.later||last.available_at_ms>=cutoff||edgeLoading} onClick={()=>last&&move('forward',last.open_time_ms)} title="Load later history">Later ›</button>
          <span className="toolbar-separator"/>
          <ToolButton icon="reset" label="Reset chart view" onClick={()=>setViewReset(n=>n+1)}/>
          <button aria-pressed={follow&&!window?.later} onClick={()=>follow&&!window?.later?setFollow(false):followReplay()} title="Follow new bars; dragging away detaches the view">{follow&&!window?.later?'Following':'Follow replay'}</button>
          <button onClick={()=>{setChoosingReplay(false);setHovered(null);setSelected(null);followReplay();}}>Latest at cutoff</button>
          <span className="toolbar-spacer"/><span className="navigation-clock" title={"Displayed cutoff: "+utc(displayedCutoff)}>{replayOpen?"UTC":utc(displayedCutoff)}</span>
        </div>
        <div className="chart-footer small"><span title={partial?'Developing candle · observed through '+utc(partial.observed_through_ms)+' · '+partial.row.observed_count+'/'+partial.elapsed_expected_count+' elapsed minutes · not engine input':undefined}>{page ? page.rows.length + ' loaded candles' + (edgeLoading ? ' · Loading history…' : '') : 'No active page'}{pending?' · Loading next frame…':''}{partial?' · Developing '+tf.toUpperCase()+' (not engine input)':''}</span>
          <span>{first && last ? utc(first.open_time_ms) + ' → ' + utc(last.open_time_ms) : ''}</span>
          <a href="https://www.tradingview.com/" target="_blank" rel="noreferrer">Charts by TradingView</a></div>
      </section>
      {prefs.inspector&&!focusChart&&<div className="panel-resizer" role="separator" aria-label="Resize research inspector" aria-orientation="vertical" aria-valuemin={240} aria-valuemax={560} aria-valuenow={panelWidth} tabIndex={0} onPointerDown={resizeStart} onPointerMove={resizeMove} onPointerUp={()=>resize.current=null} onLostPointerCapture={()=>resize.current=null} onPointerCancel={()=>resize.current=null} onKeyDown={resizeKey}/>}
      {prefs.inspector && !focusChart && <Inspector row={row} annotation={annotation} meta={meta} partial={partial} engine={engine} engineError={error} showDashboard={showDashboard} tab={inspectorTab} onTab={setInspectorTab} onClose={()=>setPrefs(p=>({...p,inspector:false}))} onJump={manualGoTo}/>}
    </div>
    {showLayers&&<WorkspaceDialog title="Chart settings" subtitle="Display preferences · no change to SMC calculations" onClose={()=>setShowLayers(false)}>
      <div className="settings-layout">
        <nav className="settings-nav" aria-label="Chart settings categories">
          <button aria-pressed={settingsTab==='canvas'} onClick={()=>setSettingsTab('canvas')}>Canvas</button>
          <button aria-pressed={settingsTab==='layers'} onClick={()=>setSettingsTab('layers')}>SMC visibility</button>
        </nav>
        <div className="settings-content">
          {settingsTab==='canvas'?<>
            <h3>Appearance</h3>
            <label className="settings-row"><span>Color theme</span><select value={appearance.theme} onChange={e=>setAppearance(p=>({...p,theme:e.target.value==='light'?'light':'dark'}))}><option value="dark">Dark</option><option value="light">Light</option></select></label>
            <label className="settings-row"><span>Chart grid</span><input type="checkbox" checked={appearance.grid} onChange={e=>setAppearance(p=>({...p,grid:e.target.checked}))}/></label>
            <label className="settings-row"><span>Volume histogram</span><input type="checkbox" checked={prefs.volume} onChange={e=>setPrefs(p=>({...p,volume:e.target.checked}))}/></label>
            <h3>Navigation</h3>
            <label className="settings-row"><span>Default visible candles</span><select value={prefs.visible} onChange={e=>setPrefs(p=>({...p,visible:Number(e.target.value)}))}><option value={80}>80 · Close</option><option value={140}>140 · Standard</option><option value={250}>250 · Wide</option></select></label>
            <label className="settings-row"><span>Developing candle</span><input type="checkbox" checked={showDeveloping} onChange={e=>{setPlaying(false);setShowDeveloping(e.target.checked);}}/></label>
            <p className="muted small">Developing candles contain completed 1M observations only; they are not structural inputs.</p>
          </>:<>
            <h3>Structural events</h3>
            <label className="settings-row"><span>{adaptiveSMC?'15M adaptive SMC':adaptive?'15M adaptive legs':hierarchyBreaks?'15M Swing BOS / CHoCH':hierarchy?'15M hierarchy':external?'15M Swing BOS / CHoCH':'15M BOS / CHoCH / Failed CHoCH'}</span><input type="checkbox" checked={overlay15} onChange={e=>setOverlay15(e.target.checked)}/></label>
            <label className="settings-row"><span>{adaptiveSMC?'4H adaptive SMC':adaptive?'4H adaptive legs':hierarchyBreaks?'4H Swing BOS / CHoCH':hierarchy?'4H hierarchy':external?'4H Swing BOS / CHoCH':'4H BOS / CHoCH / Failed CHoCH'}</span><input type="checkbox" disabled={engineId==='reference15-history'||engineId==='reference15-candidate'} checked={overlay4h&&engineId!=='reference15-history'&&engineId!=='reference15-candidate'} onChange={e=>setOverlay4h(e.target.checked)}/></label>
            {hierarchy&&<><h3>Swing hierarchy</h3>
              {hierarchyBreaks&&<label className="settings-row"><span>Strong / Weak levels</span><input type="checkbox" checked={weakStrong} onChange={e=>setWeakStrong(e.target.checked)}/></label>}
              <label className="settings-row"><span>Alternating selected swings</span><input type="checkbox" checked={candidates} onChange={e=>setCandidates(e.target.checked)}/></label>
              <label className="settings-row"><span>Ranked ITH/ITL or LTH/LTL observations</span><input type="checkbox" checked={swings} onChange={e=>setSwings(e.target.checked)}/></label>
              <p className="muted small">Selected points may include a lower-rank intervening turn. Selection-only modes omit protection and breaks; Swing Structure modes show experimental BOS/CHoCH and Strong/Weak.</p>
            </>}
            {adaptive&&<><h3>Adaptive structural legs</h3><label className="settings-row"><span>Selected alternating path</span><input type="checkbox" checked={candidates} onChange={e=>setCandidates(e.target.checked)}/></label><label className="settings-row"><span>Raw PW observations</span><input type="checkbox" checked={swings} onChange={e=>setSwings(e.target.checked)}/></label>{adaptiveSMC?<><label className="settings-row"><span>SMC events (BOS / CHoCH)</span><input type="checkbox" checked={adaptiveEvents} onChange={e=>setAdaptiveEvents(e.target.checked)}/></label><label className="settings-row"><span>Strong / Weak / Reference</span><input type="checkbox" checked={weakStrong} onChange={e=>setWeakStrong(e.target.checked)}/></label><label className="settings-row"><span>Retained context boundaries</span><input type="checkbox" checked={adaptiveContext} onChange={e=>setAdaptiveContext(e.target.checked)}/></label>{lifecycle?<><label className="settings-row"><span>Reference breaks (non-primary)</span><input type="checkbox" checked={referenceBreaks} onChange={e=>setReferenceBreaks(e.target.checked)}/></label><p className="muted small">Initial / Transition levels are provisional; only primary BOS confirms direction.</p></>:<p className="muted small">rCHoCH = selected-reference reversal, not proven protection breach.</p>}</>:<p className="muted small">Selection only. No BOS, CHoCH, Strong or Weak.</p>}</>}
            {external&&!hierarchy&&!adaptive&&<><h3>{owned?'Range-owned Swing + Internal':cycles?'Nested Cycles':'Experimental Swing Structure'}</h3>
               {owned&&<>{([['swing4','4H Swing (solid)'],['internal4','4H Internal (dashed)'],['swing15','15M Swing (solid)'],['internal15','15M Internal (dashed)']] as const).map(([key,label])=><label key={key} className="settings-row"><span>{label}</span><input type="checkbox" checked={rangeLayers[key]} onChange={e=>{const checked=e.target.checked;setRangeLayers(p=>({...p,[key]:checked}));}}/></label>)}</>}
               {cycles&&!owned&&<><label className="settings-row"><span>Swing structure (solid)</span><input type="checkbox" checked={cycleOuter} onChange={e=>setCycleOuter(e.target.checked)}/></label><label className="settings-row"><span>Internal structure (dashed)</span><input type="checkbox" checked={cycleInner} onChange={e=>setCycleInner(e.target.checked)}/></label></>}
              <label className="settings-row"><span>Weak / Strong lines</span><input type="checkbox" checked={weakStrong} onChange={e=>setWeakStrong(e.target.checked)}/></label>
              <label className="settings-row"><span>Raw HH / HL / LH / LL labels</span><input type="checkbox" checked={swings} onChange={e=>setSwings(e.target.checked)}/></label>
              <label className="settings-row"><span>Developing extreme</span><input type="checkbox" checked={candidates} onChange={e=>setCandidates(e.target.checked)}/></label>
              <p className="muted small">{owned?'Child starts after parent Strong/Weak qualification; parent remains independent.':cycles?'Concurrent experimental cycles.':'Swing-only baseline; no internal structure.'}</p>
            </>}
            {combined&&<><h3>Primary structure</h3>
              <label className="settings-row"><span>Weak / Strong lines</span><input type="checkbox" checked={weakStrong} onChange={e=>setWeakStrong(e.target.checked)}/></label>
              <label className="settings-row"><span>HH / HL / LH / LL labels</span><input type="checkbox" checked={swings} onChange={e=>setSwings(e.target.checked)}/></label>
              <label className="settings-row"><span>Candidate / developing labels</span><input type="checkbox" checked={candidates} onChange={e=>setCandidates(e.target.checked)}/></label>
              <label className="settings-row"><span>State dashboard</span><input type="checkbox" checked={showDashboard} onChange={e=>{setShowDashboard(e.target.checked);if(e.target.checked){setPrefs(p=>({...p,inspector:true}));setInspectorTab('state');setFocusChart(false);}}}/></label>
              {engine?.available&&<><h3>Display range</h3><label className="settings-row"><span>Display start (UTC)</span><input type="datetime-local" value={inputUtc(displayStart)} onChange={e=>{if(e.target.value){try{const t=parseUtc(e.target.value);if(t>=meta.first_ms&&t<=meta.cutoff_ms)setDisplayStartOverride(t);}catch{/* incomplete native field */}}}}/></label><button onClick={()=>setDisplayStartOverride(null)}>Reset display start</button></>}
              {engine?.available&&!visual&&<p className="muted small">Visual index not built; basic overlays remain available.</p>}
            </>}
          </>}
        </div>
      </div>
      <footer className="dialog-footer"><span className="muted small">Display changes apply immediately.</span><button className="primary-action" onClick={()=>setShowLayers(false)}>Done</button></footer>
    </WorkspaceDialog>}
    {showRuns&&<ReferenceRuns initialProfile={engineId==='reference15-pine'?'pine_reference':'research_full_candidate'} onClose={()=>setShowRuns(false)} onApplied={p=>{setPlaying(false);setEngineId(p==='pine_reference'?'reference15-pine':'reference15-primary4');setDisplayStartOverride(null);setRunRevision(n=>n+1);}}/>}
    <section className="replay replay-dock" hidden={!replayOpen} aria-label="Bar replay">
      <div className="replay-heading"><div className="replay-title"><UiIcon name="replay"/><strong>Bar Replay</strong></div><span className="tag">{displayedCutoff===meta.cutoff_ms?'Dataset end':'Historical cutoff'}</span><b>{utc(displayedCutoff)}</b><span className="replay-status" role="status">{error?'Load failed':pending?'Loading '+utc(cutoff):edgeLoading?'Loading history…':playing?'Playing':'Paused'}</span>{error&&<button title={error} onClick={()=>setRetry(n=>n+1)}>Retry frame</button>}<span className="toolbar-spacer"/><ToolButton icon="close" label="Close replay panel (pause)" onClick={toggleReplay}/></div>
      <div className="replay-controls">
        <div className="replay-group-controls"><ToolButton icon="target" label="Select bar" text pressed={choosingReplay} disabled={!ready||!page?.rows.length} onClick={()=>{setPlaying(false);setDateError('');setChoosingReplay(v=>!v);}}/></div>
        <span className="toolbar-separator"/>
        <div className="replay-group-controls">
          <ToolButton icon="previous" label="Step backward" disabled={!ready||edgeLoading||cutoff<=meta.first_ms} onClick={()=>stepTo(stepReplay(cutoff,-1,meta,stepMinutes))}/>
          <ToolButton icon={playing?'pause':'play'} label={playing?'Pause':'Play'} pressed={playing} disabled={(!playing&&(!ready||cutoff>=meta.cutoff_ms))||choosingReplay} onClick={()=>setPlaying(v=>!v)}/>
          <ToolButton icon="next" label="Step forward" disabled={!ready||edgeLoading||cutoff>=meta.cutoff_ms} onClick={()=>stepTo(stepReplay(cutoff,1,meta,stepMinutes))}/>
        </div>
        <span className="toolbar-separator"/>
        <label className="replay-field">Step <select aria-label="Replay step" value={stepMinutes} onChange={e=>{setPlaying(false);setStepMinutes(Number(e.target.value) as 1|15|240);}}>{([1,15,240] as const).map(n=><option key={n} value={n}>{formatReplayStep(n)}</option>)}</select></label>
        <label className="replay-field">Speed <select aria-label="Replay speed" value={prefs.speed} onChange={e=>setPrefs(p=>({...p,speed:Number(e.target.value)}))}><option value={1}>1×</option><option value={2}>2×</option><option value={4}>4×</option></select></label>
        <span className="toolbar-separator"/>
        <form className="replay-jump" onSubmit={jump}><UiIcon name="calendar"/><label htmlFor="utc-date">Go to</label><input id="utc-date" aria-label="Jump to UTC date" type="datetime-local" value={date} onChange={e=>setDate(e.target.value)}/><button type="submit">Go</button></form>
        <select aria-label="Replay date shortcuts" value="" onChange={e=>{const v=e.target.value;if(v==="engine"&&engine?.available)manualGoTo(engine.start_ms);else if(v==="reference")manualGoTo(1714521600000);else if(v==="end")manualGoTo(meta.cutoff_ms);}}><option value="">Jump to…</option>{engine?.available&&<option value="engine">Engine start</option>}<option value="reference">Reference start · May 2024</option><option value="end">Dataset end</option></select>
      </div>
      {dateError&&<p role="alert" className="error">{dateError}</p>}
      <details className="replay-help small muted"><summary>Replay & keyboard shortcuts</summary>Space: play/pause · [ / ]: step · Esc: cancel bar selection or focus. Drag/zoom while playing; Follow replay returns to the newest bar. Replay clock is independent of chart timeframe. Developing candles use completed 1M observations only; engine decisions remain on the 15M / completed 4H schedule.</details>
    </section>
  </main>;
}

export function App() {
  const [meta, setMeta] = useState<Metadata>();
  const [error, setError] = useState('');
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    setError('');
    getJson('/api/metadata', controller.signal).then(value => {
      const m = value as Metadata;
      if (m.symbol !== 'BTCUSDT' || m.aggregation_version !== 2 || m.timezone !== 'UTC' ||
          !Number.isSafeInteger(m.first_ms) || !Number.isSafeInteger(m.cutoff_ms) || m.first_ms >= m.cutoff_ms)
        throw Error('Unsupported inspection dataset metadata.');
      if (!controller.signal.aborted) setMeta(m);
    }).catch(e => {if (!controller.signal.aborted) setError(String(e.message ?? e));});
    return () => controller.abort();
  }, [retry]);
  return meta ? <Workspace meta={meta}/> : <div className="startup"><h1>Research POC</h1><p>{error || 'Opening configured local dataset…'}</p>
    {error && <button onClick={() => setRetry(n => n + 1)}>Retry connection</button>}</div>;
}
