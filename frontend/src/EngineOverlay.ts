import type {IChartApi, ISeriesApi, ISeriesPrimitive, IPrimitivePaneView, UTCTimestamp} from 'lightweight-charts';
import type {Interval} from './model';
import type {StructuralEvent, StructuralLevel} from './replay';
import {bucketStart,eventLineOrigin} from './replay';

// Engine output is presentation-only. Source/confirmation times remain exact
// in the inspector; x coordinates project into the containing display candle.
export class EngineOverlay implements ISeriesPrimitive {
  private events:StructuralEvent[]=[];
  private levels:StructuralLevel[]=[];
  private times:number[]=[];
  private tf:Interval='15m';
  private update:(()=>void)|null=null;
  private readonly views:IPrimitivePaneView[];
  constructor(private readonly chart:IChartApi,private readonly series:ISeriesApi<'Candlestick'>,
              private readonly scale:number) {
    this.views=[{zOrder:()=> 'top',renderer:()=>({draw:target=>target.useMediaCoordinateSpace(({context:c,mediaSize})=>{
      if(!this.times.length)return;
      c.save();
      try {
        c.beginPath();c.rect(0,0,mediaSize.width,mediaSize.height);c.clip();
        c.font='11px system-ui';c.lineWidth=1.5;
        const x=(time:number)=>{
          const t=bucketStart(time,this.tf);
          if(t<this.times[0])return -1;
          if(!this.times.includes(t))return null;
          return this.chart.timeScale().timeToCoordinate((t/1000) as UTCTimestamp);
        };
        const draw=(origin:number,end:number,price:string,label:string,color:string,dash:number[])=>{
          const a=x(origin),b=x(end),y=this.series.priceToCoordinate(Number(price)/10**this.scale);
          if(a===null||b===null||y===null||b<0||a>mediaSize.width||b<a)return;
          c.strokeStyle=color;c.fillStyle=color;c.setLineDash(dash);
          c.beginPath();c.moveTo(a,y);c.lineTo(b,y);c.stroke();
          if(a===b){c.beginPath();c.arc(a,y,2.5,0,2*Math.PI);c.fill();}
          c.setLineDash([]);c.textAlign='center';c.fillText(label,(a+b)/2,y-5);
        };
        for(const e of this.events){
          if(e.kind==='Bootstrap Resolve'||e.kind==='Priming Reset')continue;
          const diagnostic=e.kind.startsWith('diagnostic_');
          // The Pine line ends at the confirmation boundary. At the latest
          // cutoff the next display candle may not exist: use the right edge
          // of the last confirmed display bar instead of adding a future point.
          const end=diagnostic?e.confirmed_at_ms-1:e.confirmed_at_ms;
          const resolvedEnd=bucketStart(end,this.tf)>this.times.at(-1)!?e.confirmed_at_ms-1:end;
          c.lineWidth=diagnostic?1.5:e.timeframe==='4h'?2:1;
          draw(eventLineOrigin(e),resolvedEnd,e.level_price_units,
            e.timeframe.toUpperCase()+(diagnostic?' D '+e.direction:' '+e.kind),
            e.kind==='Failed CHoCH'?'#e69b2d':e.direction==='above'?'#14a06e':'#dc414b',
            e.kind==='CHoCH'?[5,4]:e.kind==='Failed CHoCH'?[2,3]:[]);
        }
        c.lineWidth=1.5;
        for(const l of this.levels)draw(l.origin_ms,this.times.at(-1)!,l.price_units,
          l.timeframe.toUpperCase()+(l.provenance?' ':' D ')+l.role,
          l.provenance==='weak'||l.provenance==='qualified_pullback_weak'?'#e36b76':l.provenance==='bos_strong'?'#34bfa3':l.provenance==='failed_choch_reclaim'?'#f2ad58':'#8ab9f4',
          l.provenance==='bos_strong'?[]:[5,4]);
      }finally{c.restore();}
    })})}];
  }
  attached({requestUpdate}:{requestUpdate:()=>void}){this.update=requestUpdate;}
  detached(){this.update=null;}
  paneViews(){return this.views;}
  setData(events:StructuralEvent[],levels:StructuralLevel[],times:number[],tf:Interval){
    this.events=events;this.levels=levels;this.times=times;this.tf=tf;this.update?.();
  }
}
