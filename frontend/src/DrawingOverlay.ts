import type { IChartApi, ISeriesApi, ISeriesPrimitive, IPrimitivePaneView, UTCTimestamp } from 'lightweight-charts';
import type { Anchor, Drawing } from './drawings';

// Pure presentation: no additional time-scale points, no candle mutation,
// no contribution to price autoscaling or market-engine state.
export class DrawingOverlay implements ISeriesPrimitive {
  private drawings: Drawing[] = [];
  private loaded = new Set<number>();
  private draft: Anchor | null = null;
  private requestUpdate: (() => void) | null = null;
  private readonly views: IPrimitivePaneView[];

  constructor(private readonly chart: IChartApi,
              private readonly series: ISeriesApi<'Candlestick'>,
              private readonly scale: number) {
    this.views = [{
      zOrder: () => 'top',
      renderer: () => ({
        draw: target => target.useMediaCoordinateSpace(({context: c, mediaSize}) => {
          c.save();
          try {
            c.beginPath(); c.rect(0, 0, mediaSize.width, mediaSize.height); c.clip();
            c.strokeStyle = '#8ab9f4'; c.fillStyle = '#8ab9f4'; c.lineWidth = 1.5;
            c.font = '11px system-ui';
            for (const drawing of this.drawings) {
              const first = drawing.anchors[0];
              const y = this.y(first);
              if (y === null) continue;
              if (drawing.kind === 'horizontal') {
                c.setLineDash([6, 4]); c.beginPath();
                c.moveTo(0, y); c.lineTo(mediaSize.width, y); c.stroke();
                c.setLineDash([]); c.fillText(drawing.label, 12, y-5);
                continue;
              }
              const a = this.point(first), b = this.point(drawing.anchors[1]);
              if (!a || !b) continue;
              if (drawing.kind === 'rectangle') {
                const x = Math.min(a.x,b.x), y = Math.min(a.y,b.y);
                const w = Math.abs(a.x-b.x), h = Math.abs(a.y-b.y);
                c.globalAlpha = .12; c.fillRect(x,y,w,h); c.globalAlpha = 1;
                c.strokeRect(x,y,w,h);
                c.fillText(drawing.label, x+4, y-5);
              } else {
                c.beginPath(); c.moveTo(a.x,a.y); c.lineTo(b.x,b.y); c.stroke();
                c.fillText(drawing.label, (a.x+b.x)/2+4, (a.y+b.y)/2-5);
              }
              for (const p of [a,b]) {
                c.beginPath(); c.arc(p.x,p.y,3,0,2*Math.PI); c.fill();
              }
            }
            const p = this.draft && this.point(this.draft);
            if (p) { c.beginPath(); c.arc(p.x,p.y,5,0,2*Math.PI); c.stroke(); }
          } finally { c.restore(); }
        }),
      }),
    }];
  }
  attached({requestUpdate}: {requestUpdate: () => void}) { this.requestUpdate = requestUpdate; }
  detached() { this.requestUpdate = null; }
  paneViews() { return this.views; }
  setData(drawings: Drawing[], loaded: number[], draft: Anchor | null) {
    this.drawings = drawings; this.loaded = new Set(loaded); this.draft = draft;
    this.requestUpdate?.();
  }
  private y(a: Anchor) { return this.series.priceToCoordinate(Number(a.priceUnits) / 10 ** this.scale); }
  private point(a: Anchor) {
    if (!this.loaded.has(a.timeMs)) return null;
    const x = this.chart.timeScale().timeToCoordinate((a.timeMs / 1000) as UTCTimestamp);
    const y = this.y(a);
    return x === null || y === null ? null : {x,y};
  }
}
