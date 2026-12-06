import type {IChartApi, ISeriesApi, ISeriesPrimitive, IPrimitivePaneView, UTCTimestamp, Logical} from 'lightweight-charts';
import type {Interval} from './model';
import type {StructuralEvent, StructuralLevel} from './replay';
import {bucketStart,eventLineOrigin} from './replay';
import type {VisualDrawing} from './referenceVisuals';

// Engine output is presentation-only. Source/confirmation times remain exact
// in the inspector; x coordinates project into the containing display candle.
export class EngineOverlay implements ISeriesPrimitive {
  private events:StructuralEvent[]=[];
  private levels:StructuralLevel[]=[];
  private times:number[]=[];
  private drawings:VisualDrawing[]=[];
  private displayStart=0;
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
        const x=(time:number,endpoint=false)=>{
          const t=bucketStart(time,this.tf);
          if(t<this.times[0])return -1;
          if(t>this.times.at(-1)!&&endpoint)return this.chart.timeScale().logicalToCoordinate(this.times.length as Logical);
          if(!this.times.includes(t))return null;
          return this.chart.timeScale().timeToCoordinate((t/1000) as UTCTimestamp);
        };
        const draw=(origin:number,end:number,price:string,label:string,color:string,dash:number[],labelAtEnd=false,below=false,eventLabel=false)=>{
          const a=x(origin),b=x(end,true),y=this.series.priceToCoordinate(Number(price)/10**this.scale);
          if(a===null||b===null||y===null||b<0||a>mediaSize.width||b<a)return;
          c.strokeStyle=color;c.fillStyle=color;c.setLineDash(dash);
          c.beginPath();c.moveTo(a,y);c.lineTo(b,y);c.stroke();
          if(a===b){c.beginPath();c.arc(a,y,2.5,0,2*Math.PI);c.fill();}
          c.setLineDash([]);c.textAlign=labelAtEnd?'right':'center';
          const labelX=labelAtEnd?b:(a+b)/2,labelY=y+(below?13:-5);
          if(label&&eventLabel){const w=c.measureText(label).width+10;c.fillStyle='rgba(70,80,95,.23)';c.fillRect(labelX-w/2,labelY-10,w,14);c.fillStyle=color;}
          if(label)c.fillText(label,labelX,labelY);
        };
        for(const e of this.events){
          if(e.kind==='Bootstrap Resolve'||e.kind==='Priming Reset')continue;
          const diagnostic=e.kind.startsWith('diagnostic_');
          // Reference confirmation is the exclusive close boundary; project
          // an endpoint beyond the loaded page to its next logical slot.
          // This does not create any future price observation.
          const resolvedEnd=diagnostic?e.confirmed_at_ms-1:e.confirmed_at_ms;
          c.lineWidth=diagnostic?1.5:e.timeframe==='4h'?2:1;
          draw(Math.max(this.displayStart,eventLineOrigin(e)),resolvedEnd,e.level_price_units,
            e.timeframe.toUpperCase()+(diagnostic?' D '+e.direction:' '+e.kind),
            e.kind==='Failed CHoCH'?'#e69b2d':e.direction==='above'?'#14a06e':'#dc414b',
            e.kind==='CHoCH'?[5,4]:e.kind==='Failed CHoCH'?[2,3]:[],false,
            e.timeframe==='15m'&&e.kind==='Failed CHoCH'?e.direction==='above':e.direction==='below',!diagnostic);
        }
        for(const v of this.drawings){
          const color=v.role==='strong'?'#2da55a':v.role==='weak'?'#dc505a':'#e69b2d';
          if(v.kind==='line'&&v.end_ms!==null){
            c.lineWidth=v.role==='strong'?2:1;
            draw(v.origin_ms,v.end_ms,v.price_units,v.active?v.label:'',color,
              v.role==='strong'?[]:[5,4],true,v.side===-1);
          }else{
            const a=x(v.origin_ms),y=this.series.priceToCoordinate(Number(v.price_units)/10**this.scale);
            if(a===null||a<0||a>mediaSize.width||y===null)continue;
            c.fillStyle=color;c.textAlign='center';c.fillText(v.label,a,y+(v.side===1?-8:15));
          }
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
  setData(events:StructuralEvent[],levels:StructuralLevel[],times:number[],tf:Interval,drawings:VisualDrawing[],displayStart:number){
    this.events=events;this.levels=levels;this.times=times;this.tf=tf;this.drawings=drawings;this.displayStart=displayStart;this.update?.();
  }
}
