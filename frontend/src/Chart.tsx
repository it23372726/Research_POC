import { useEffect, useRef } from 'react';
import { CandlestickSeries, ColorType, CrosshairMode, HistogramSeries, createChart } from 'lightweight-charts';
import type { IChartApi, ISeriesApi, UTCTimestamp } from 'lightweight-charts';
import type { Metadata, Page } from './model';
import { preserveRange, initialRange } from './window';
import type { Direction } from './window';
import { DrawingOverlay } from './DrawingOverlay';
import { priceUnits } from './drawings';
import type { Anchor, Drawing } from './drawings';

export function Chart({page, meta, onSelect, onEdge, showVolume, visible,
                      canEarlier, canLater, drawings, draft}: {
  page: Page; meta: Metadata; onSelect: (ms: number, anchor: Anchor | null) => void;
  onEdge: (direction: Direction) => void; showVolume: boolean; visible: number;
  canEarlier: boolean; canLater: boolean; drawings: Drawing[]; draft: Anchor | null;
}) {
  const container = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const candleRef = useRef<ISeriesApi<'Candlestick'> | null>(null);
  const volumeRef = useRef<ISeriesApi<'Histogram'> | null>(null);
  const times = useRef<number[]>([]);
  const edge = useRef({onEdge, canEarlier, canLater});
  const selection = useRef(onSelect);
  const overlayRef = useRef<DrawingOverlay | null>(null);
  const updating = useRef(false);
  const previousDensity = useRef(visible);
  useEffect(() => { edge.current = {onEdge, canEarlier, canLater}; }, [onEdge, canEarlier, canLater]);
  useEffect(() => { selection.current = onSelect; }, [onSelect]);
  useEffect(() => {
    if (!container.current) return;
    const chart = createChart(container.current, {
      autoSize: true,
      layout: { background: { type: ColorType.Solid, color: '#10151e' },
        textColor: '#aab5c7', attributionLogo: true },
      grid: { vertLines: { color: '#1c2532' }, horzLines: { color: '#1c2532' } },
      crosshair: { mode: CrosshairMode.Normal },
      rightPriceScale: { borderColor: '#303b4c', scaleMargins: {top: 0.10, bottom: 0.24} },
      timeScale: { timeVisible: true, secondsVisible: false, borderColor: '#303b4c', rightOffset: 4 },
      localization: { locale: 'en-GB' },
    });
    const candles = chart.addSeries(CandlestickSeries, {
      upColor: '#34bfa3', downColor: '#e36b76', borderVisible: false,
      wickUpColor: '#34bfa3', wickDownColor: '#e36b76',
      priceFormat: {type: 'price', precision: meta.price_scale, minMove: 10 ** -meta.price_scale},
    });
    const volume = chart.addSeries(HistogramSeries, {
      priceScaleId: 'volume', priceFormat: {type: 'volume'}, lastValueVisible: false, priceLineVisible: false,
    });
    volume.priceScale().applyOptions({scaleMargins: {top: 0.82, bottom: 0}});
    chartRef.current = chart; candleRef.current = candles; volumeRef.current = volume;
    const overlay = new DrawingOverlay(chart, candles, meta.price_scale);
    candles.attachPrimitive(overlay);
    overlayRef.current = overlay;
    chart.subscribeClick(event => {
      if (typeof event.time !== 'number') return;
      const timeMs = event.time * 1000;
      const price = event.point ? candles.coordinateToPrice(event.point.y) : null;
      const units = price === null ? null : priceUnits(price, meta.price_scale);
      selection.current(timeMs, units === null ? null : {timeMs, priceUnits: units});
    });
    chart.timeScale().subscribeVisibleLogicalRangeChange(range => {
      if (!range || updating.current || !times.current.length) return;
      const left = range.from, right = times.current.length - 1 - range.to;
      const options = edge.current;
      const older = options.canEarlier && left < 60;
      const newer = options.canLater && right < 60;
      if (older && (!newer || left <= right)) options.onEdge('backward');
      else if (newer) options.onEdge('forward');
    });
    return () => {
      candles.detachPrimitive(overlay);
      overlayRef.current = null;
      chart.remove();
      chartRef.current = null; candleRef.current = null; volumeRef.current = null; times.current = [];
    };
  }, [meta]);

  useEffect(() => {
    const chart = chartRef.current, candles = candleRef.current, volume = volumeRef.current;
    if (!chart || !candles || !volume) return;
    updating.current = true;
    try {
      const nextTimes = page.rows.map(r => r.open_time_ms);
      const range = previousDensity.current !== visible
        ? initialRange(nextTimes.length, visible)
        : preserveRange(times.current, nextTimes, chart.timeScale().getVisibleLogicalRange(), visible);
      const price = (v: string) => Number(v) / 10 ** meta.price_scale;
      candles.setData(page.rows.map((r, i) => {
        const a = page.inspection_metadata.annotations[i];
        const color = a.source_quality === 'source_disagreement' ? '#f2ad58'
          : a.source_quality === 'unverified_source_window' ? '#b49be6'
          : !r.is_complete ? '#d6c16b' : !a.has_trades ? '#7f8b9d' : undefined;
        return {time: (r.open_time_ms / 1000) as UTCTimestamp,
          open: price(r.open_price_units), high: price(r.high_price_units),
          low: price(r.low_price_units), close: price(r.close_price_units),
          ...(color ? {color, wickColor: color, borderColor: color} : {})};
      }));
      volume.setData(page.rows.map(r => ({
        time: (r.open_time_ms / 1000) as UTCTimestamp,
        value: Number(r.base_volume_units) / 10 ** meta.base_volume_scale,
        color: BigInt(r.close_price_units) >= BigInt(r.open_price_units) ? '#34bfa366' : '#e36b7666',
      })));
      times.current = nextTimes;
      previousDensity.current = visible;
      chart.timeScale().setVisibleLogicalRange(range);
    } finally { updating.current = false; }
  }, [page, meta, visible]);

  useEffect(() => {
    volumeRef.current?.applyOptions({visible: showVolume});
    chartRef.current?.priceScale('right').applyOptions({scaleMargins: {top: 0.10, bottom: showVolume ? 0.24 : 0.10}});
  }, [showVolume, meta]);

  useEffect(() => {
    overlayRef.current?.setData(drawings, page.rows.map(r => r.open_time_ms), draft);
  }, [drawings, page, draft, meta]);

  return <div className="chart" ref={container} aria-label="Historical candlestick and volume chart"/>;
}
