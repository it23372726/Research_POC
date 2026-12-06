import { useEffect, useState } from 'react';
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
  const path = queryPath(tf, cutoff, pos);
  const key = path + '#' + retry;
  useEffect(() => {
    const controller = new AbortController();
    getJson(path, controller.signal).then(value => checkedPage(value, tf, cutoff, meta))
      .then(page => { if (!controller.signal.aborted) setResult({key, page}); })
      .catch(error => { if (!controller.signal.aborted) setResult({key, error: String(error.message ?? error)}); });
    return () => controller.abort();
  }, [key, path, tf, cutoff, meta]);

  // Never render the previous response under a new cutoff or timeframe.
  const current = result?.key === key ? result : undefined;
  const page = current?.page;
  const index = page ? page.rows.findIndex(r => r.open_time_ms === selected) : -1;
  const selectedIndex = index >= 0 ? index : (page?.rows.length ?? 0) - 1;
  const row = page?.rows[selectedIndex];
  const annotation = page?.inspection_metadata.annotations[selectedIndex];
  const first = page?.rows[0];
  const last = page?.rows.at(-1);
  function goTo(value: number) {
    setCutoff(Math.max(meta.first_ms, Math.min(meta.cutoff_ms, value)));
    setDate(inputUtc(Math.max(meta.first_ms, Math.min(meta.cutoff_ms, value))));
    setPos(latest);
    setSelected(null);
    setDateError('');
  }
  function jump(event: FormEvent) {
    event.preventDefault();
    try {
      const t = parseUtc(date);
      if (t < meta.first_ms || t > meta.cutoff_ms) throw Error('Choose a UTC time within dataset coverage.');
      goTo(t);
    } catch (error) { setDateError(error instanceof Error ? error.message : 'Invalid date'); }
  }
  function move(direction: 'forward' | 'backward', cursor: number) {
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
          onClick={() => {setTf(t); setPos(latest); setSelected(null);}}>{t.toUpperCase()}</button>)}</div>
      <div className="pages">
        <button disabled={!first || (pos.direction === 'backward' && !page?.has_more)}
          onClick={() => first && move('backward', first.open_time_ms)}>‹ Earlier</button>
        <button disabled={!last || (pos.direction === 'backward' && pos.cursor === null) ||
          (pos.direction === 'forward' && !page?.has_more) || last.available_at_ms >= cutoff}
          onClick={() => last && move('forward', last.open_time_ms)}>Later ›</button>
        <button onClick={() => {setPos(latest);setSelected(null);}}>Latest at cutoff</button>
      </div>
    </div>
    <div className="body">
      <section className="chart-panel">
        <div className="chart-heading"><div><strong>{meta.symbol} · {tf.toUpperCase()}</strong> <span className="muted">Trade-price candles</span></div>
          {row && <div className="ohlc">{(['open','high','low','close'] as const).map(k =>
            <span key={k}>{k[0].toUpperCase()} <b>{formatUnits(row[k === 'open' ? 'open_price_units' : k === 'high' ? 'high_price_units' : k === 'low' ? 'low_price_units' : 'close_price_units'], meta.price_scale)}</b></span>)}</div>}</div>
        <div className="legend small"><span><i className="dot amber-dot"/> Source disagreement</span><span><i className="dot purple-dot"/> Unverified window</span><span><i className="dot yellow-dot"/> Incomplete</span><span><i className="dot gray-dot"/> No trades</span></div>
        {page && page.rows.length ? <Chart key={key} page={page} meta={meta} onSelect={setSelected}/>
          : <div className="empty">{current?.error ? <><p>{current.error}</p><button onClick={() => setRetry(n => n+1)}>Retry</button></>
            : page ? <p>No completed observed candle in this page. Return to latest or change cutoff.</p> : <p>Loading historical window…</p>}</div>}
        <div className="chart-footer small"><span>{page ? page.rows.length + ' candles · ' + page.partitions_read + ' partitions read' : 'No active page'}</span>
          <span>{first && last ? utc(first.open_time_ms) + ' → ' + utc(last.open_time_ms) : ''}</span>
          <a href="https://www.tradingview.com/" target="_blank" rel="noreferrer">Charts by TradingView</a></div>
      </section>
      <Inspector row={row} annotation={annotation} meta={meta}/>
    </div>
    <section className="replay">
      <div className="replay-heading"><strong>Historical replay</strong><span className="tag">{cutoff === meta.cutoff_ms ? 'Dataset end' : 'Replay cutoff'}</span><b>{utc(cutoff)}</b></div>
      <div className="replay-controls">
        <button disabled={cutoff <= meta.first_ms} onClick={() => goTo(stepReplay(cutoff, -1, meta))}>‹ 15m</button>
        <button disabled={cutoff >= meta.cutoff_ms} onClick={() => goTo(stepReplay(cutoff, 1, meta))}>15m ›</button>
        <form onSubmit={jump}><label htmlFor="utc-date">Jump (UTC)</label><input id="utc-date" type="datetime-local" value={date} onChange={e => setDate(e.target.value)}/><button type="submit">Go</button></form>
        <button onClick={() => goTo(1714521600000)}>Reference start</button>
        <button onClick={() => goTo(meta.cutoff_ms)}>Dataset end</button>
      </div>
      {dateError && <p role="alert" className="error">{dateError}</p>}
      <p className="small muted">Replay advances on the 15-minute decision grid, independent of display timeframe. Developing candles are hidden. No future candle values are requested or displayed.</p>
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
