import { useEffect, useRef } from 'react';
import { CandlestickSeries, ColorType, CrosshairMode, HistogramSeries, createChart } from 'lightweight-charts';
import type { UTCTimestamp } from 'lightweight-charts';
import type { Metadata, Page } from './model';

export function Chart({page, meta, onSelect}: {
  page: Page; meta: Metadata; onSelect: (ms: number) => void;
}) {
  const container = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!container.current) return;
    const chart = createChart(container.current, {
      autoSize: true,
      layout: { background: { type: ColorType.Solid, color: '#10151e' },
        textColor: '#aab5c7', attributionLogo: true },
      grid: { vertLines: { color: '#1c2532' }, horzLines: { color: '#1c2532' } },
      crosshair: { mode: CrosshairMode.Normal },
      rightPriceScale: { borderColor: '#303b4c', scaleMargins: {top: 0.10, bottom: 0.24} },
      timeScale: { timeVisible: true, secondsVisible: false, borderColor: '#303b4c' },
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
    chart.timeScale().setVisibleLogicalRange({from: Math.max(0, page.rows.length - 140), to: page.rows.length + 4});
    chart.subscribeClick(event => {
      if (typeof event.time === 'number') onSelect(event.time * 1000);
    });
    return () => chart.remove();
  }, [page, meta, onSelect]);

  return <div className="chart" ref={container} aria-label="Historical candlestick and volume chart"/>;
}
