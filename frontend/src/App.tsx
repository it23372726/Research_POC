import { useCallback, useEffect, useRef, useState } from 'react';
import { extendWindow, startWindow, readPreferences } from './window';
import type { CandleWindow, Direction } from './window';
import { checkedDeveloping, checkedEngine, enginePath, eventLineOrigin } from './replay';
import type { Developing, EngineId, EngineResult } from './replay';
import {visibleDrawings} from './referenceVisuals';
import {ReferenceRuns} from './ReferenceRuns';
import type { FormEvent } from 'react';
import { Chart } from './Chart';
import { checkedPage, formatUnits, inputUtc, intervals, latest, parseUtc, queryPath, stepReplay, utc } from './model';
import type { Annotation, Candle, Interval, Metadata, Page, Position } from './model';

async function getJson(path: string, signal: AbortSignal): Promise<unknown> {
  const response = await fetch(path, {signal, cache: 'no-store'});
  if (!response.ok) throw Error('Local API request failed (' + response.status + '). Check the backend terminal.');
  return response.json();
}

function Inspector({row, annotation, meta, partial, engine, engineError, showDashboard}: {row?: Candle; annotation?: Annotation; meta: Metadata; partial: Developing | null; engine?: EngineResult; engineError?: string; showDashboard:boolean}) {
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
    {showDashboard&&dashboard&&<><div className="panel-title">V12.1.3 state dashboard</div><dl>{Object.entries(dashboard).map(([k,v])=><div key={k}><dt>{labels[k]??k}</dt><dd>{v===null?'—':k.endsWith('_price_units')?price(String(v)):k.endsWith('_ms')?utc(Number(v)):typeof v==='number'&&!Number.isInteger(v)?v.toFixed(3):String(v)}</dd></div>)}</dl><p className="small muted">Persisted candidate state. Prior scales and availability times are explicit; exact Pine outcome-text fields are not exported.</p></>}
    <div className="panel-title">Candle inspector <span className="tag">UTC</span></div>
    <p className="muted small">Click a candle to inspect its exact values and source minutes.</p>
    {row ? <dl>{fields.map(([key, value]) => <div key={key}><dt>{key}</dt><dd>{value}</dd></div>)}</dl>
      : <p className="muted">No eligible candle selected.</p>}
    {row && !row.is_closed && partial && <p className="small">Observed through {utc(partial.observed_through_ms)} · {row.observed_count}/{partial.elapsed_expected_count} elapsed minutes · {partial.prefix_complete ? 'prefix complete' : 'prefix missing slots'}</p>}
    <div className="section-title">Dataset provenance</div>
    <p className="small">Aggregation V{meta.aggregation_version} · {meta.status.replaceAll('_', ' ')}</p>
    <p className="muted small">Canonical</p><code title={meta.canonical_fingerprint}>{meta.canonical_fingerprint}</code>
    <p className="muted small">Derived</p><code title={meta.derived_fingerprint}>{meta.derived_fingerprint}</code>
    <p className="muted small">Quality evidence</p><code>{meta.quality_fingerprint ?? 'Not available'}</code>
    <div className="section-title">Market engine</div>
    {engineError ? <p className="error">{engineError}</p> : !engine ? <p className="muted small">No engine selected.</p> :
      !engine.available ? <p className="muted small">{engine.reason}</p> :
      <><p className="warning small">{engine.diagnostic_only ? "Diagnostic only · NOT SMC" : ((engine.engine_id==="reference15-primary4"||engine.engine_id==="reference15-pine")?"V12.1.3 15M + 4H Goal 1 candidate · parity not verified":"V12.1.3 15M candidate · parity not verified")}</p>
      <p className="small">{engine.engine_id}{engine.primary_mode ? " · "+engine.primary_mode : ""}{engine.initialization_profile ? " · "+engine.initialization_profile.replaceAll("_"," ") : ""}{engine.tick_units ? " · tick "+formatUnits(String(engine.tick_units),meta.price_scale) : ""}</p><code>{engine.run_fingerprint}</code>
      <p className="small muted">Coverage: {utc(engine.start_ms)} to {utc(engine.end_ms)}</p>
      {engine.settings&&<details><summary>Run settings (immutable)</summary><dl>{Object.entries({...engine.settings,...Object.fromEntries(Object.entries(engine.primary_settings??{}).map(([k,v])=>["4H "+k,v]))}).map(([k,v])=><div key={k}><dt>{k.replaceAll("_"," ")}</dt><dd>{String(v)}</dd></div>)}</dl>{engine.reference_source_sha256&&<><p className="small muted">Pine source hash</p><code>{engine.reference_source_sha256}</code></>}</details>}
      {!engine.in_range ? <p>Cutoff outside selected engine run.</p> : <>
        <p>15M: {engine.snapshot?.decision_state ?? 'uninitialized'} · 4H: {engine.snapshot?.context_state ?? 'uninitialized'}</p>
        <p className="small muted">{engine.snapshot ? 'State at '+utc(engine.snapshot.at_ms) : 'No completed decision yet'}</p>
        {engine.snapshot?.diagnostics.map((note,i)=><p key={i} className="small">{note}</p>)}
        <details><summary>Active levels ({engine.snapshot?.levels.length ?? 0})</summary>
          {engine.snapshot?.levels.map(l=><div key={l.level_id} className="engine-detail"><b>{l.timeframe} · {l.role}</b><div>{formatUnits(l.price_units,meta.price_scale)}</div><div>Origin: {utc(l.origin_ms)}</div>{l.source_minute_ms!=null&&<div>Source minute: {utc(l.source_minute_ms)}</div>}{l.provenance&&<div>Provenance: {l.provenance}</div>}<div>Qualified: {utc(l.qualified_at_ms)}</div></div>)}
        </details>
        <details><summary>Events in window ({engine.events.length})</summary>
          {engine.events.slice(-100).reverse().map(e=><div key={e.event_id} className="engine-detail"><b>{e.timeframe} · {e.kind}</b><div>{formatUnits(e.level_price_units,meta.price_scale)}</div><div>Origin: {utc(e.origin_ms)}</div>{e.source_minute_ms!=null&&<div>Source minute: {utc(e.source_minute_ms)}</div>}{e.provenance&&<div>Provenance: {e.provenance}</div>}<div>Qualified: {utc(e.qualified_at_ms)}</div><div>Line start: {utc(eventLineOrigin(e))}</div><div>Trigger open: {utc(e.trigger_open_ms)}</div><div>Confirmed: {utc(e.confirmed_at_ms)}</div>{e.promoted&&<div>Promoted {e.promoted.role}: {formatUnits(e.promoted.price_units,meta.price_scale)} · {utc(e.promoted.origin_ms)}</div>}{e.transition_anchor_ms!=null&&<div>Transition trigger: {utc(e.transition_anchor_ms)}</div>}<div>{e.reason}</div></div>)}
          {engine.events.length>100 && <p className="small muted">Latest 100 listed; chart receives all eligible events.</p>}
        </details>
      </>}</>}
  </aside>;
}

function Workspace({meta}: {meta: Metadata}) {
  const [tf, setTf] = useState<Interval>('15m');
  const [cutoff, setCutoff] = useState(meta.cutoff_ms);
  const [date, setDate] = useState(inputUtc(meta.cutoff_ms));
  const [pos, setPos] = useState<Position>(latest);
  const [selected, setSelected] = useState<number | null>(null);
  const [retry, setRetry] = useState(0);
  const [result, setResult] = useState<{key: string; page?: Page; partial?: Developing | null; latest: boolean; error?: string}>();
  const [dateError, setDateError] = useState('');
  const [prefs, setPrefs] = useState(() => {
    try { return readPreferences(localStorage.getItem('research-poc-display-v1')); }
    catch { return readPreferences(null); }
  });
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
  const [swings,setSwings]=useState(true);
  const [candidates,setCandidates]=useState(true);
  const [showDashboard,setShowDashboard]=useState(true);
  const [engineResult, setEngineResult] = useState<{key:string; value?:EngineResult; error?:string}>();
  const [expanded, setExpanded] = useState<{key: string; window: CandleWindow}>();
  const [edgeError, setEdgeError] = useState('');
  const [edgeLoading, setEdgeLoading] = useState(false);
  const edgeRequest = useRef<AbortController | null>(null);
  useEffect(() => {
    try { localStorage.setItem('research-poc-display-v1', JSON.stringify(prefs)); }
    catch { /* Storage disabled: preferences are session-only. */ }
  }, [prefs]);
  const path = queryPath(tf, cutoff, pos);
  const key = path + '#' + retry + '#' + showDeveloping;
  useEffect(() => {
    const controller = new AbortController();
    const isLatest = pos.cursor === null && pos.direction === 'backward';
    Promise.all([
      getJson(path, controller.signal).then(value => checkedPage(value, tf, cutoff, meta)),
      showDeveloping && isLatest
        ? getJson('/api/developing?'+new URLSearchParams({interval:tf,as_of_ms:String(cutoff)}),controller.signal)
            .then(value=>checkedDeveloping(value,tf,cutoff,meta))
        : Promise.resolve(null),
    ]).then(([page, partial]) => { if (!controller.signal.aborted) setResult({key, page, partial, latest:isLatest}); })
      .catch(error => { if (!controller.signal.aborted) setResult({key, latest:isLatest, error: String(error.message ?? error)}); });
    return () => controller.abort();
  }, [key, path, tf, cutoff, meta, pos, showDeveloping]);

  // Never render the previous response under a new cutoff or timeframe.
  const current = result?.key === key ? result : undefined;
  const window = expanded?.key === key ? expanded.window : current?.page ? startWindow(current.page, pos) : undefined;
  const page = window?.page;
  useEffect(() => {
    setExpanded(undefined);
    setEdgeError('');
    setEdgeLoading(false);
    return () => { edgeRequest.current?.abort(); edgeRequest.current = null; };
  }, [key]);
  const loadEdge = useCallback(async (direction: Direction) => {
    if (!window || !page?.rows.length || edgeRequest.current || playing || edgeError ||
        !(direction === 'backward' ? window.earlier : window.later)) return;
    const cursor = direction === 'backward' ? page.rows[0].open_time_ms : page.rows.at(-1)!.open_time_ms;
    const controller = new AbortController();
    edgeRequest.current = controller;
    setEdgeLoading(true);
    try {
      const next = checkedPage(await getJson(queryPath(tf, cutoff, {direction, cursor}), controller.signal), tf, cutoff, meta);
      if (!controller.signal.aborted) setExpanded({key, window: extendWindow(window, next, direction)});
    } catch (error) {
      if (!controller.signal.aborted) setEdgeError(error instanceof Error ? error.message : String(error));
    } finally {
      if (edgeRequest.current === controller) { edgeRequest.current = null; setEdgeLoading(false); }
    }
  }, [window, page, playing, edgeError, tf, cutoff, meta, key]);
  const partial = current?.partial && !window?.later ? current.partial : null;
  const displayPage = page ?? (!current && pos.cursor===null && result?.latest && result.page?.interval===tf &&
      result.page.as_of_ms<=cutoff ? result.page : undefined);
  const first = page?.rows[0];
  const last = page?.rows.at(-1);
  const selectedPartial = partial && selected === partial.row.open_time_ms;
  const index = page?.rows.findIndex(r=>r.open_time_ms===selected) ?? -1;
  const selectedIndex = index>=0 ? index : (page?.rows.length??0)-1;
  const row = selectedPartial ? partial.row : page?.rows[selectedIndex] ?? partial?.row;
  const annotation = row && !row.is_closed ? partial?.annotation : page?.inspection_metadata.annotations[selectedIndex];
  const rangeStart = first?.open_time_ms ?? partial?.row.open_time_ms ?? Math.max(0,cutoff-1);
  const rangeEnd = Math.max(rangeStart+1, partial ? cutoff : last?.available_at_ms ?? cutoff);
  const combined=engineId==='reference15-primary4'||engineId==='reference15-pine';
  const overlayKey = engineId !== 'off' && page ? enginePath(engineId,rangeStart,rangeEnd,cutoff)+(combined?'&visuals=true&refresh='+runRevision:'') : '';
  useEffect(()=>{
    if(!overlayKey || engineId==='off') return;
    const controller=new AbortController();
    getJson(overlayKey,controller.signal).then(v=>checkedEngine(v,engineId,cutoff,meta))
      .then(value=>{if(!controller.signal.aborted)setEngineResult({key:overlayKey,value});})
      .catch(e=>{if(!controller.signal.aborted)setEngineResult({key:overlayKey,error:String(e.message??e)});});
    return ()=>controller.abort();
  },[overlayKey,engineId,cutoff,meta]);
  const engineCurrent = overlayKey && engineResult?.key===overlayKey ? engineResult : undefined;
  const engine = engineCurrent?.value;
  const enabled = (tf:string)=>tf==='15m'?overlay15:overlay4h;
  const displayStart=combined?(displayStartOverride??(engine?.available?engine.start_ms:0)):0;
  const visual=engine?.available?engine.reference_visuals:null;
  const events = engine?.available && engine.in_range ? engine.events.filter(e=>enabled(e.timeframe)&&e.confirmed_at_ms>=displayStart) : [];
  const levels = engine?.available && engine.in_range && !visual ? (engine.snapshot?.levels??[]).filter(l=>enabled(l.timeframe)) : [];
  const drawings=visual?visibleDrawings(visual,{start:displayStart,weakStrong,swings,candidates}):[];
  const goTo = useCallback((value: number) => {
    setCutoff(Math.max(meta.first_ms, Math.min(meta.cutoff_ms, value)));
    setDate(inputUtc(Math.max(meta.first_ms, Math.min(meta.cutoff_ms, value))));
    setPos(latest);
    setSelected(null);
    setDateError('');
  }, [meta]);
  const manualGoTo = useCallback((value: number) => { setPlaying(false); goTo(value); }, [goTo]);
  useEffect(() => {
    if (!playing) return;
    if (current?.error || engineCurrent?.error || cutoff >= meta.cutoff_ms) { setPlaying(false); return; }
    if (!current?.page || (engineId !== 'off' && !engineCurrent?.value)) return;
    if (engineId !== 'off' && (!engine?.available || !engine.in_range)) { setPlaying(false); return; }
    const timer = setTimeout(() => goTo(stepReplay(cutoff, 1, meta, stepMinutes)), 1000 / prefs.speed);
    return () => clearTimeout(timer);
  }, [playing, current, cutoff, meta, prefs.speed, goTo, stepMinutes, engineId, engineCurrent, engine]);
  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if (event.defaultPrevented || event.ctrlKey || event.metaKey || event.altKey ||
          (event.target instanceof HTMLElement && (event.target.isContentEditable ||
           ['INPUT','SELECT','TEXTAREA','BUTTON','A'].includes(event.target.tagName)))) return;
      if (event.code === 'Space' && !event.repeat) {
        event.preventDefault();
        if (cutoff < meta.cutoff_ms) setPlaying(v => !v);
      } else if (event.key === '[' || event.key === ']') {
        event.preventDefault();
        manualGoTo(stepReplay(cutoff, event.key === '[' ? -1 : 1, meta, stepMinutes));
      }
    }
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [cutoff, meta, manualGoTo, stepMinutes]);
  function jump(event: FormEvent) {
    event.preventDefault();
    try {
      const t = parseUtc(date);
      if (t < meta.first_ms || t > meta.cutoff_ms) throw Error('Choose a UTC time within dataset coverage.');
      manualGoTo(t);
    } catch (error) { setDateError(error instanceof Error ? error.message : 'Invalid date'); }
  }
  function move(direction: 'forward' | 'backward', cursor: number) {
    setPlaying(false);
    setPos({direction, cursor});
    setSelected(null);
  }

  return <main className="workspace">
    <header className="topbar">
      <div className="brand"><span className="brand-mark">R</span><div><strong>Research POC</strong><span>MARKET WORKSPACE</span></div></div>
      <div className="instrument"><strong>{meta.symbol}</strong><span>{meta.market} · Binance</span></div>
      <div className="top-right"><span className="tag">Historical · UTC</span><span className="tag amber">Inspection only</span></div>
    </header>
    <div className="warning">Provisional research data. Known archive/API disagreements remain flagged. Quality annotations are retrospective, not trading features.</div>
    <div className="toolbar">
      <div className="timeframes" aria-label="Display timeframe">{intervals.map(t =>
        <button key={t} className={tf === t ? 'active' : ''} aria-pressed={tf === t}
          onClick={() => {setPlaying(false); setTf(t); setPos(latest); setSelected(null);}}>{t.toUpperCase()}</button>)}</div>
      <div className="pages">
        <button disabled={!first || !window?.earlier || edgeLoading}
          onClick={() => first && move('backward', first.open_time_ms)}>‹ Earlier</button>
        <button disabled={!last || !window?.later || last.available_at_ms >= cutoff || edgeLoading}
          onClick={() => last && move('forward', last.open_time_ms)}>Later ›</button>
        <button onClick={() => {setPlaying(false);setPos(latest);setSelected(null);setRetry(n=>n+1);}}>Latest at cutoff</button>
        <button aria-pressed={prefs.volume} onClick={() => setPrefs(p=>({...p,volume:!p.volume}))}>Volume</button>
        <button aria-pressed={prefs.inspector} onClick={() => setPrefs(p=>({...p,inspector:!p.inspector}))}>Inspector</button>
        <label className="small">Density <select value={prefs.visible} onChange={e=>setPrefs(p=>({...p,visible:Number(e.target.value)}))}>
          <option value={80}>80</option><option value={140}>140</option><option value={250}>250</option>
        </select></label>
      </div>
    </div>
    <div className={prefs.inspector ? "body" : "body without-inspector"}>
      <section className="chart-panel">
        <div className="chart-heading"><div><strong>{meta.symbol} · {tf.toUpperCase()}</strong> <span className="muted">Trade-price candles</span></div>
          {row && <div className="ohlc">{(['open','high','low','close'] as const).map(k =>
            <span key={k}>{k[0].toUpperCase()} <b>{formatUnits(row[k === 'open' ? 'open_price_units' : k === 'high' ? 'high_price_units' : k === 'low' ? 'low_price_units' : 'close_price_units'], meta.price_scale)}</b></span>)}</div>}</div>
        <div className="legend small"><span><i className="dot amber-dot"/> Source disagreement</span><span><i className="dot purple-dot"/> Unverified window</span><span><i className="dot yellow-dot"/> Incomplete</span><span><i className="dot gray-dot"/> No trades</span></div>
        <div className="drawing-toolbar" aria-label="Engine overlays">
          <label>Engine <select value={engineId} onChange={e=>{setPlaying(false);setDisplayStartOverride(null);setEngineId(e.target.value as EngineId | 'off');}}>
            <option value="off">Off</option><option value="reference15-primary4">15M + 4H selected full-history run</option><option value="reference15-pine">V12.1.3 fixed-anchor comparison</option><option value="reference15-history">15M full-history candidate</option><option value="reference15-candidate">V12.1.3 May parity candidate</option><option value="diagnostic-range">Diagnostic range (not SMC)</option><option value="diagnostic-close">Diagnostic close (not SMC)</option>
          </select></label>
          <button onClick={()=>{setPlaying(false);setShowRuns(true);}}>Engine settings / runs</button>
          <button aria-pressed={overlay15} onClick={()=>setOverlay15(v=>!v)}>15M events</button>
          <button disabled={engineId==='reference15-history'||engineId==='reference15-candidate'} aria-pressed={overlay4h && engineId!=='reference15-history'&&engineId!=='reference15-candidate'} onClick={()=>setOverlay4h(v=>!v)}>4H events</button>
          <button aria-pressed={showDeveloping} onClick={()=>{setPlaying(false);setShowDeveloping(v=>!v);}}>Developing candle</button>
          {engine?.available&&engine.initialization_profile&&<span className="small muted">{engine.initialization_profile.replaceAll("_"," ")} · {engine.primary_mode}</span>}
          {engineId!=='off' && <span className="small muted">{engineCurrent?.error ?? (!engine ? 'Loading engine output…' : !engine.available ? engine.reason : engine.in_range ? (engine.diagnostic_only ? 'Diagnostic output only — NOT SMC' : ((engine.engine_id==='reference15-primary4'||engine.engine_id==='reference15-pine')?'15M + 4H Goal 1 candidate · parity pending':'15M reference candidate · parity pending · 4H not implemented')) : 'Outside selected engine run coverage')}</span>}
        </div>
        {combined&&<div className="drawing-toolbar" aria-label="Reference display options">
          <button aria-pressed={weakStrong} onClick={()=>setWeakStrong(v=>!v)}>4H Weak / Strong</button>
          <button aria-pressed={swings} onClick={()=>setSwings(v=>!v)}>4H HH / HL / LH / LL</button>
          <button aria-pressed={candidates} onClick={()=>setCandidates(v=>!v)}>Candidate labels</button>
          <button aria-pressed={showDashboard} onClick={()=>{setShowDashboard(v=>prefs.inspector?!v:true);setPrefs(p=>({...p,inspector:true}));}}>State dashboard</button>
          {engine?.available&&<><label>Display start (UTC) <input type="datetime-local" value={inputUtc(displayStart)} onChange={e=>{if(e.target.value){try{const t=parseUtc(e.target.value);if(t>=meta.first_ms&&t<=meta.cutoff_ms)setDisplayStartOverride(t);}catch{/* native field may be incomplete */}}}}/></label>
            <button onClick={()=>setDisplayStartOverride(null)}>Reset display start</button></>}
          {engine?.available&&!visual&&<span className="small muted">Visual index not built; showing basic overlays.</span>}
        </div>}
        {partial && <div className="small partial-status">Developing {tf.toUpperCase()} · observed through {utc(partial.observed_through_ms)} · {partial.row.observed_count}/{partial.elapsed_expected_count} elapsed minutes · not engine input</div>}
        {!current && displayPage && <div className="small partial-status">Loading cutoff · displaying completed history through {utc(displayPage.as_of_ms)}</div>}
        {displayPage && (displayPage.rows.length || partial) ? <Chart key={tf} page={displayPage} meta={meta} onSelect={setSelected} onEdge={loadEdge} showVolume={prefs.volume} visible={prefs.visible} canEarlier={!!window?.earlier} canLater={!!window?.later} developing={partial} events={events} levels={levels} drawings={drawings} displayStart={displayStart} followLatest={pos.cursor===null}/>
          : <div className="empty">{current?.error ? <><p>{current.error}</p><button onClick={() => setRetry(n => n+1)}>Retry</button></>
            : page ? <p>No completed observed candle in this page. Return to latest or change cutoff.</p> : <p>Loading historical window…</p>}</div>}
        {edgeError && <div className="edge-notice" role="alert">{edgeError} <button onClick={()=>setEdgeError("")}>Clear error / scroll to retry</button></div>}
        <div className="chart-footer small"><span>{page ? page.rows.length + ' loaded candles' + (edgeLoading ? ' · Loading history…' : '') : 'No active page'}</span>
          <span>{first && last ? utc(first.open_time_ms) + ' → ' + utc(last.open_time_ms) : ''}</span>
          <a href="https://www.tradingview.com/" target="_blank" rel="noreferrer">Charts by TradingView</a></div>
      </section>
      {prefs.inspector && <Inspector row={row} annotation={annotation} meta={meta} partial={partial} engine={engine} engineError={engineCurrent?.error} showDashboard={showDashboard}/>}
    </div>
    {showRuns&&<ReferenceRuns initialProfile={engineId==='reference15-pine'?'pine_reference':'research_full_candidate'} onClose={()=>setShowRuns(false)} onApplied={p=>{setPlaying(false);setEngineId(p==='pine_reference'?'reference15-pine':'reference15-primary4');setDisplayStartOverride(null);setRunRevision(n=>n+1);}}/>}
    <section className="replay">
      <div className="replay-heading"><strong>Historical replay</strong><span className="tag">{cutoff === meta.cutoff_ms ? 'Dataset end' : 'Replay cutoff'}</span><b>{utc(cutoff)}</b></div>
      <div className="replay-controls">
        <button disabled={cutoff <= meta.first_ms} onClick={() => manualGoTo(stepReplay(cutoff, -1, meta, stepMinutes))}>‹ Step</button>
        <button disabled={cutoff >= meta.cutoff_ms} onClick={() => manualGoTo(stepReplay(cutoff, 1, meta, stepMinutes))}>Step ›</button>
        <button aria-pressed={playing} disabled={cutoff >= meta.cutoff_ms} onClick={()=>setPlaying(v=>!v)}>{playing ? 'Pause' : 'Play'}</button>
        <label className="small">Step <select value={stepMinutes} onChange={e=>{setPlaying(false);setStepMinutes(Number(e.target.value) as 1|15|240);}}>
          <option value={1}>1m</option><option value={15}>15m</option><option value={240}>4h</option>
        </select></label>
        <label className="small">Speed <select value={prefs.speed} onChange={e=>setPrefs(p=>({...p,speed:Number(e.target.value)}))}>
          <option value={1}>1×</option><option value={2}>2×</option><option value={4}>4×</option>
        </select></label>
        <form onSubmit={jump}><label htmlFor="utc-date">Jump (UTC)</label><input id="utc-date" type="datetime-local" value={date} onChange={e => setDate(e.target.value)}/><button type="submit">Go</button></form>
        {engine?.available && <button onClick={()=>manualGoTo(engine.start_ms)}>Engine start</button>}
        <button onClick={() => manualGoTo(1714521600000)}>Reference start</button>
        <button onClick={() => manualGoTo(meta.cutoff_ms)}>Dataset end</button>
      </div>
      {dateError && <p role="alert" className="error">{dateError}</p>}
      <p className="small muted">Replay clock is independent of display timeframe. Space: play/pause; [ / ]: step. Developing candles use completed 1M observations only; engine decisions remain on the 15M / completed 4H schedule.</p>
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
