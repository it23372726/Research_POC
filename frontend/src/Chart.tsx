import { useLayoutEffect, useRef } from 'react';
import { CandlestickSeries, ColorType, CrosshairMode, HistogramSeries, createChart } from 'lightweight-charts';
import type { IChartApi, ISeriesApi, UTCTimestamp } from 'lightweight-charts';
import type { Metadata, Page } from './model';
import { preserveRange, initialRange } from './window';
import type { Direction } from './window';
import { EngineOverlay } from './EngineOverlay';
import type { Developing, StructuralEvent, StructuralLevel } from './replay';
import type { VisualDrawing } from './referenceVisuals';
import {palette} from './workspaceUi';
import type {ChartAppearance} from './workspaceUi';
import {seriesPlan,nearLatest,sameRange} from './replayFrame';
import type {RenderPoint} from './replayFrame';

export function Chart({page, meta, onSelect, onEdge, showVolume, visible,
                      canEarlier, canLater, developing, events, levels, followLatest, drawings, displayStart, appearance, onHover, onViewport, viewReset, choosingReplay}: {
  page: Page; meta: Metadata; onSelect: (ms: number) => void;
  onEdge: (direction: Direction) => void; showVolume: boolean; visible: number;
  canEarlier: boolean; canLater: boolean; developing: Developing | null;
  events: StructuralEvent[]; levels: StructuralLevel[]; followLatest: boolean;
  drawings:VisualDrawing[]; displayStart:number;
  appearance:ChartAppearance; onHover:(ms:number|null)=>void; onViewport:(anchor:number|null,near:boolean)=>void; viewReset:string; choosingReplay:boolean;
}) {
  const container = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const candleRef = useRef<ISeriesApi<'Candlestick'> | null>(null);
  const volumeRef = useRef<ISeriesApi<'Histogram'> | null>(null);
  const times = useRef<number[]>([]);
  const edge = useRef({onEdge, canEarlier, canLater});
  const selection = useRef(onSelect);
  const hover = useRef(onHover);
  const viewport=useRef(onViewport);
  const rendered=useRef<RenderPoint[]>([]);
  const followRef=useRef(followLatest);
  const appearanceRef=useRef(appearance);
  const latestView=useRef(viewReset);
  const overlayRef = useRef<EngineOverlay | null>(null);
  const previousCutoff = useRef<number | null>(null);
  const updating = useRef(false);
  const previousDensity = useRef(visible);
  useLayoutEffect(() => { edge.current = {onEdge, canEarlier, canLater}; }, [onEdge, canEarlier, canLater]);
  useLayoutEffect(() => { selection.current = onSelect; }, [onSelect]);
  useLayoutEffect(()=>{hover.current=onHover;},[onHover]);
  useLayoutEffect(()=>{viewport.current=onViewport;},[onViewport]);
  useLayoutEffect(()=>{followRef.current=followLatest;},[followLatest]);
  useLayoutEffect(() => {
    if (!container.current) return;
    const p=palette(appearanceRef.current.theme);
    const chart = createChart(container.current, {
      autoSize: true,
      layout: { background: { type: ColorType.Solid, color: p.background },
        textColor: p.text, attributionLogo: true },
      grid: { vertLines: { color:p.grid,visible:appearanceRef.current.grid }, horzLines: { color:p.grid,visible:appearanceRef.current.grid } },
      crosshair: { mode: CrosshairMode.Normal },
      rightPriceScale: { borderColor: p.border, scaleMargins: {top: 0.10, bottom: 0.24} },
      timeScale: { timeVisible: true, secondsVisible: false, borderColor: p.border, rightOffset: 4, shiftVisibleRangeOnNewBar:false },
      localization: { locale: 'en-GB' },
    });
    const candles = chart.addSeries(CandlestickSeries, {
      upColor: p.up, downColor: p.down, borderVisible: false,
      wickUpColor: p.up, wickDownColor: p.down,
      priceFormat: {type: 'price', precision: meta.price_scale, minMove: 10 ** -meta.price_scale},
    });
    const volume = chart.addSeries(HistogramSeries, {
      priceScaleId: 'volume', priceFormat: {type: 'volume'}, lastValueVisible: false, priceLineVisible: false,
    });
    volume.priceScale().applyOptions({scaleMargins: {top: 0.82, bottom: 0}});
    chartRef.current = chart; candleRef.current = candles; volumeRef.current = volume;
    const overlay = new EngineOverlay(chart, candles, meta.price_scale);
    candles.attachPrimitive(overlay);
    overlayRef.current = overlay;
    chart.subscribeClick(event => {
      if (typeof event.time !== 'number') return;
      selection.current(event.time * 1000);
    });
    chart.subscribeCrosshairMove(event=>hover.current(typeof event.time==='number'?event.time*1000:null));
    chart.timeScale().subscribeVisibleLogicalRangeChange(range => {
      if (!range || updating.current || !times.current.length) return;
      const left = range.from, right = times.current.length - 1 - range.to;
      const anchor=times.current[Math.max(0,Math.min(times.current.length-1,Math.ceil(left)))];
      viewport.current(anchor,nearLatest(times.current.length,range));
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
      chartRef.current = null; candleRef.current = null; volumeRef.current = null; times.current = [];rendered.current=[];
      hover.current(null);
    };
  }, [meta]);

  useLayoutEffect(() => {
    const chart = chartRef.current, candles = candleRef.current, volume = volumeRef.current;
    if (!chart || !candles || !volume) return;
    updating.current = true;
    try {
      const rows=developing?[...page.rows,developing.row]:page.rows;
      const annotations=developing?[...page.inspection_metadata.annotations,developing.annotation]:page.inspection_metadata.annotations;
      const nextTimes=rows.map(r=>r.open_time_ms);
      const points=rows.map((r,i)=>({time:r.open_time_ms,
        key:[r.open_price_units,r.high_price_units,r.low_price_units,r.close_price_units,r.base_volume_units,
          r.is_closed,r.is_complete,annotations[i].source_quality,annotations[i].has_trades].join('|')}));
      const plan=seriesPlan(rendered.current,points);
      const densityChanged=previousDensity.current!==visible;
      const oldRange=chart.timeScale().getVisibleLogicalRange();
      let range=densityChanged?initialRange(nextTimes.length,visible):preserveRange(times.current,nextTimes,oldRange,visible);
      // Follow only when requested AND the user was already at the right edge.
      // Translate the existing range rather than resetting its zoom or padding.
      if(followRef.current&&!densityChanged&&previousCutoff.current!==null&&page.as_of_ms>previousCutoff.current&&
         oldRange&&times.current.length&&nearLatest(times.current.length,oldRange)){
        const shift=nextTimes.length-times.current.length;
        range={from:oldRange.from+shift,to:oldRange.to+shift};
      }
      previousCutoff.current=page.as_of_ms;
      const price=(v:string)=>Number(v)/10**meta.price_scale;
      const from=plan.kind==='tail'?plan.from:0;
      const changed=plan.kind==='none'?[]:rows.slice(from);
      const candleData=changed.map((r,i)=>{
        const a=annotations[from+i];
        const color=a.source_quality==='source_disagreement'?'#f2ad58':
          a.source_quality==='unverified_source_window'?'#b49be6':
          !r.is_closed?'#80a8dc':!r.is_complete?'#d6c16b':!a.has_trades?'#7f8b9d':undefined;
        return {time:(r.open_time_ms/1000) as UTCTimestamp,
          open:price(r.open_price_units),high:price(r.high_price_units),low:price(r.low_price_units),close:price(r.close_price_units),
          ...(color?{color,wickColor:color,borderColor:color}:{})};
      });
      const volumeData=changed.map(r=>({time:(r.open_time_ms/1000) as UTCTimestamp,
        value:Number(r.base_volume_units)/10**meta.base_volume_scale,
        color:BigInt(r.close_price_units)>=BigInt(r.open_price_units)?'#34bfa366':'#e36b7666'}));
      if(plan.kind==='replace'){
        candles.setData(candleData);volume.setData(volumeData);
      }else if(plan.kind==='tail'){
        for(let i=0;i<candleData.length;i++){
          candles.update(candleData[i]);volume.update(volumeData[i]);
        }
      }
      times.current=nextTimes;rendered.current=points;previousDensity.current=visible;
      if(nextTimes.length&&(plan.kind!=='none'||densityChanged)&&!sameRange(chart.timeScale().getVisibleLogicalRange(),range))
        chart.timeScale().setVisibleLogicalRange(range);
    } finally { updating.current = false; }
  }, [page, meta, visible, developing]);

  useLayoutEffect(()=>{
    appearanceRef.current=appearance;
    const p=palette(appearance.theme);
    chartRef.current?.applyOptions({layout:{background:{type:ColorType.Solid,color:p.background},textColor:p.text},
      grid:{vertLines:{color:p.grid,visible:appearance.grid},horzLines:{color:p.grid,visible:appearance.grid}},
      rightPriceScale:{borderColor:p.border},timeScale:{borderColor:p.border}});
    candleRef.current?.applyOptions({upColor:p.up,downColor:p.down,wickUpColor:p.up,wickDownColor:p.down});
  },[appearance,meta]);
  useLayoutEffect(()=>{
    if(latestView.current===viewReset)return;
    latestView.current=viewReset;
    const chart=chartRef.current;
    if(!chart||!times.current.length)return;
    updating.current=true;
    try{chart.priceScale('right').applyOptions({autoScale:true});
      chart.timeScale().setVisibleLogicalRange(initialRange(times.current.length,visible));
    }finally{updating.current=false;}
  },[viewReset,visible]);

  useLayoutEffect(() => {
    volumeRef.current?.applyOptions({visible: showVolume});
    chartRef.current?.priceScale('right').applyOptions({scaleMargins: {top: 0.10, bottom: showVolume ? 0.24 : 0.10}});
  }, [showVolume, meta]);

  useLayoutEffect(() => {
    overlayRef.current?.setData(events, levels, times.current, page.interval,drawings,displayStart);
  }, [events, levels, page, developing,drawings,displayStart]);

  return <div className={choosingReplay?"chart replay-select":"chart"} ref={container} aria-label="Historical candlestick and volume chart"/>;
}
