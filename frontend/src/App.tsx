import { useCallback, useEffect, useRef, useState } from 'react';
import { extendWindow, startWindow, readPreferences } from './window';
import type { CandleWindow, Direction } from './window';
import { makeDrawing, readDrawings, visibleDrawings, MAX_DRAWINGS } from './drawings';
import type { Anchor, DrawingKind } from './drawings';
import type { FormEvent } from 'react';
import { Chart } from './Chart';
import { checkedPage, formatUnits, inputUtc, intervals, latest, parseUtc, queryPath, stepReplay, utc } from './model';
import type { Annotation, Candle, Interval, Metadata, Page, Position } from './model';

async function getJson(path: string, signal: AbortSignal): Promise<unknown> {
  const response = await fetch(path, {signal, cache: 'no-store'});
  if (!response.ok) throw Error('Local API request failed (' + response.status + '). Check the backend terminal.');
  return response.json();
}

function Inspector({row, annotation, meta}: {row?: Candle; annotation?: Annotation; meta: Metadata}) {
  const price = (v: string) => formatUnits(v, meta.price_scale);
  const fields = row ? [
    ['Open time', utc(row.open_time_ms)], ['Available at', utc(row.available_at_ms)],
    ['Open', price(row.open_price_units)], ['High', price(row.high_price_units)],
    ['Low', price(row.low_price_units)], ['Close', price(row.close_price_units)],
    ['Base volume (BTC)', formatUnits(row.base_volume_units, meta.base_volume_scale)],
    ['Quote volume (USDT)', formatUnits(row.quote_volume_units, meta.quote_volume_scale)],
    ['Trade count', row.trade_count], ['First observed minute', utc(row.first_input_ms)],
    ['Last observed minute', utc(row.last_input_ms)], ['High-source minute', utc(row.high_source_ms)],
    ['Low-source minute', utc(row.low_source_ms)], ['Observed / expected', row.observed_count + ' / ' + row.expected_count],
    ['Completeness', row.is_complete ? 'Complete' : 'Incomplete'],
    ['Actual trades', annotation?.has_trades ? 'Present' : 'None'],
    ['Source quality', annotation?.source_quality.replaceAll('_', ' ') ?? 'Unknown'],
  ] : [];
  return <aside className="inspector">
    <div className="panel-title">Candle inspector <span className="tag">UTC</span></div>
    <p className="muted small">Click a candle to inspect its exact values and source minutes.</p>
    {row ? <dl>{fields.map(([key, value]) => <div key={key}><dt>{key}</dt><dd>{value}</dd></div>)}</dl>
      : <p className="muted">No eligible candle selected.</p>}
    <div className="section-title">Dataset provenance</div>
    <p className="small">Aggregation V{meta.aggregation_version} · {meta.status.replaceAll('_', ' ')}</p>
    <p className="muted small">Canonical</p><code title={meta.canonical_fingerprint}>{meta.canonical_fingerprint}</code>
    <p className="muted small">Derived</p><code title={meta.derived_fingerprint}>{meta.derived_fingerprint}</code>
    <p className="muted small">Quality evidence</p><code>{meta.quality_fingerprint ?? 'Not available'}</code>
    <div className="section-title">Market engine</div>
    <p className="muted small">Not loaded. Structural events, BOS, CHoCH and protected levels are not computed by this chart.</p>
  </aside>;
}

function Workspace({meta}: {meta: Metadata}) {
  const [tf, setTf] = useState<Interval>('15m');
  const [cutoff, setCutoff] = useState(meta.cutoff_ms);
  const [date, setDate] = useState(inputUtc(meta.cutoff_ms));
  const [pos, setPos] = useState<Position>(latest);
  const [selected, setSelected] = useState<number | null>(null);
  const [retry, setRetry] = useState(0);
  const [result, setResult] = useState<{key: string; page?: Page; error?: string}>();
  const [dateError, setDateError] = useState('');
  const [prefs, setPrefs] = useState(() => {
    try { return readPreferences(localStorage.getItem('research-poc-display-v1')); }
    catch { return readPreferences(null); }
  });
  const [playing, setPlaying] = useState(false);
  const drawingStorageKey = 'research-poc-manual-v1:' + meta.derived_fingerprint;
  const [drawingInitial] = useState(() => {
    try { return {rows: readDrawings(localStorage.getItem(drawingStorageKey)), error: ''}; }
    catch { return {rows: [], error: 'Stored drawings could not be read. Existing storage has been left unchanged.'}; }
  });
  const [drawings, setDrawings] = useState(drawingInitial.rows);
  const [drawingTool, setDrawingTool] = useState<DrawingKind | 'select'>('select');
  const [draft, setDraft] = useState<Anchor | null>(null);
  const [drawingError, setDrawingError] = useState(drawingInitial.error);
  useEffect(() => {
    if (drawingInitial.error) return;
    try { localStorage.setItem(drawingStorageKey, JSON.stringify(drawings)); }
    catch { setDrawingError('Could not save drawings. Current changes are session-only.'); }
  }, [drawings, drawingStorageKey, drawingInitial.error]);
  const [expanded, setExpanded] = useState<{key: string; window: CandleWindow}>();
  const [edgeError, setEdgeError] = useState('');
  const [edgeLoading, setEdgeLoading] = useState(false);
  const edgeRequest = useRef<AbortController | null>(null);
  useEffect(() => {
    try { localStorage.setItem('research-poc-display-v1', JSON.stringify(prefs)); }
    catch { /* Storage disabled: preferences are session-only. */ }
  }, [prefs]);
  const path = queryPath(tf, cutoff, pos);
  const key = path + '#' + retry;
  useEffect(() => { setDraft(null); setDrawingTool('select'); }, [key]);
  useEffect(() => { if (playing) { setDraft(null); setDrawingTool('select'); } }, [playing]);
  useEffect(() => {
    const controller = new AbortController();
    getJson(path, controller.signal).then(value => checkedPage(value, tf, cutoff, meta))
      .then(page => { if (!controller.signal.aborted) setResult({key, page}); })
      .catch(error => { if (!controller.signal.aborted) setResult({key, error: String(error.message ?? error)}); });
    return () => controller.abort();
  }, [key, path, tf, cutoff, meta]);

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
  const index = page ? page.rows.findIndex(r => r.open_time_ms === selected) : -1;
  const selectedIndex = index >= 0 ? index : (page?.rows.length ?? 0) - 1;
  const row = page?.rows[selectedIndex];
  const annotation = page?.inspection_metadata.annotations[selectedIndex];
  const shownDrawings = visibleDrawings(drawings, tf, cutoff);
  const listedDrawings = drawings.filter(d => d.interval === tf && d.createdAt <= cutoff);
  function selectTool(tool: DrawingKind | 'select') {
    setPlaying(false);
    setDraft(null);
    setDrawingTool(tool);
    if (!drawingInitial.error) setDrawingError('');
  }
  function onChartSelect(ms: number, anchor: Anchor | null) {
    const candle = page?.rows.find(r => r.open_time_ms === ms);
    if (!candle || candle.available_at_ms > cutoff) return;
    setSelected(ms);
    if (playing || drawingTool === 'select' || drawingInitial.error || !anchor) return;
    if (drawings.length >= MAX_DRAWINGS) { setDrawingError('Drawing limit reached. Remove an existing drawing first.'); return; }
    if (drawingTool !== 'horizontal' && !draft) {
      setDraft(anchor);
      return;
    }
    try {
      const anchors = drawingTool === 'horizontal' ? [anchor] : [draft!, anchor];
      const drawing = makeDrawing(crypto.randomUUID(), drawingTool, tf, cutoff, anchors);
      setDrawings(old => [...old, drawing]);
      setDraft(null);
      setDrawingTool('select');
      setDrawingError('');
    } catch (error) { setDrawingError(error instanceof Error ? error.message : 'Invalid drawing'); }
  }
  const first = page?.rows[0];
  const last = page?.rows.at(-1);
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
    if (current?.error || cutoff >= meta.cutoff_ms) { setPlaying(false); return; }
    if (!current?.page) return;
    const timer = setTimeout(() => goTo(stepReplay(cutoff, 1, meta)), 1000 / prefs.speed);
    return () => clearTimeout(timer);
  }, [playing, current, cutoff, meta, prefs.speed, goTo]);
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
        manualGoTo(stepReplay(cutoff, event.key === '[' ? -1 : 1, meta));
      }
    }
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [cutoff, meta, manualGoTo]);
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
        <div className="drawing-toolbar" aria-label="Manual drawing tools">
          <span className="muted small">Manual tools</span>
          <button aria-pressed={drawingTool === 'select'} onClick={()=>selectTool('select')}>Cursor</button>
          <button disabled={!page?.rows.length || !!drawingInitial.error} aria-pressed={drawingTool === 'horizontal'} onClick={()=>selectTool('horizontal')}>Horizontal level</button>
          <button disabled={!page?.rows.length || !!drawingInitial.error} aria-pressed={drawingTool === 'trend'} onClick={()=>selectTool('trend')}>Trendline</button>
          <button disabled={!page?.rows.length || !!drawingInitial.error} aria-pressed={drawingTool === 'rectangle'} onClick={()=>selectTool('rectangle')}>Rectangle</button>
          {drawingTool !== 'select' && <button onClick={()=>selectTool('select')}>Cancel</button>}
          <span className="muted small">{drawingTool === 'select' ? 'Click a candle to inspect'
            : drawingTool === 'horizontal' ? 'Click a price on an observed candle'
            : draft ? 'Click a different observed candle for the second anchor' : 'Click the first anchor'}</span>
        </div>
        <details className="drawing-list">
          <summary>Manual annotations ({listedDrawings.length}) · {tf.toUpperCase()} · browser-local</summary>
          <p className="small muted">Drawings are not engine signals. They appear only at or after their creation cutoff. Two-point shapes require both anchor candles in the loaded window.</p>
          {listedDrawings.length === 0 && <p className="small muted">No drawings for this timeframe and cutoff.</p>}
          {listedDrawings.map(d => <div className="drawing-item" key={d.id}>
            <div><strong>{d.label}</strong> <span className="small muted">{d.anchors.map(a => formatUnits(a.priceUnits, meta.price_scale)).join(' → ')}</span>
              <div className="small muted">Created at cutoff {utc(d.createdAt)}</div></div>
            <button disabled={!!drawingInitial.error} onClick={()=>setDrawings(old=>old.map(x=>x.id===d.id?{...x,hidden:!x.hidden}:x))}>{d.hidden ? 'Show' : 'Hide'}</button>
            <button disabled={!!drawingInitial.error} onClick={()=>setDrawings(old=>old.filter(x=>x.id!==d.id))}>Delete</button>
          </div>)}
        </details>
        {drawingError && <div className="edge-notice" role="alert">{drawingError}</div>}
        {page && page.rows.length ? <Chart key={key} page={page} meta={meta} onSelect={onChartSelect} onEdge={loadEdge} showVolume={prefs.volume} visible={prefs.visible} canEarlier={!!window?.earlier} canLater={!!window?.later} drawings={shownDrawings} draft={draft}/>
          : <div className="empty">{current?.error ? <><p>{current.error}</p><button onClick={() => setRetry(n => n+1)}>Retry</button></>
            : page ? <p>No completed observed candle in this page. Return to latest or change cutoff.</p> : <p>Loading historical window…</p>}</div>}
        {edgeError && <div className="edge-notice" role="alert">{edgeError} <button onClick={()=>setEdgeError("")}>Clear error / scroll to retry</button></div>}
        <div className="chart-footer small"><span>{page ? page.rows.length + ' loaded candles' + (edgeLoading ? ' · Loading history…' : '') : 'No active page'}</span>
          <span>{first && last ? utc(first.open_time_ms) + ' → ' + utc(last.open_time_ms) : ''}</span>
          <a href="https://www.tradingview.com/" target="_blank" rel="noreferrer">Charts by TradingView</a></div>
      </section>
      {prefs.inspector && <Inspector row={row} annotation={annotation} meta={meta}/>}
    </div>
    <section className="replay">
      <div className="replay-heading"><strong>Historical replay</strong><span className="tag">{cutoff === meta.cutoff_ms ? 'Dataset end' : 'Replay cutoff'}</span><b>{utc(cutoff)}</b></div>
      <div className="replay-controls">
        <button disabled={cutoff <= meta.first_ms} onClick={() => manualGoTo(stepReplay(cutoff, -1, meta))}>‹ 15m</button>
        <button disabled={cutoff >= meta.cutoff_ms} onClick={() => manualGoTo(stepReplay(cutoff, 1, meta))}>15m ›</button>
        <button aria-pressed={playing} disabled={cutoff >= meta.cutoff_ms} onClick={()=>setPlaying(v=>!v)}>{playing ? 'Pause' : 'Play'}</button>
        <label className="small">Speed <select value={prefs.speed} onChange={e=>setPrefs(p=>({...p,speed:Number(e.target.value)}))}>
          <option value={1}>1×</option><option value={2}>2×</option><option value={4}>4×</option>
        </select></label>
        <form onSubmit={jump}><label htmlFor="utc-date">Jump (UTC)</label><input id="utc-date" type="datetime-local" value={date} onChange={e => setDate(e.target.value)}/><button type="submit">Go</button></form>
        <button onClick={() => manualGoTo(1714521600000)}>Reference start</button>
        <button onClick={() => manualGoTo(meta.cutoff_ms)}>Dataset end</button>
      </div>
      {dateError && <p role="alert" className="error">{dateError}</p>}
      <p className="small muted">Replay advances on the 15-minute decision grid. Space: play/pause; [ / ]: step. Each step waits for a valid response. Developing candles remain hidden.</p>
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
