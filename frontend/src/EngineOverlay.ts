import type {IChartApi, ISeriesApi, ISeriesPrimitive, IPrimitivePaneView, UTCTimestamp, Logical} from 'lightweight-charts';
import type {Interval} from './model';
import type {StructuralEvent, StructuralLevel, ExternalSwingDrawing} from './replay';
import {bucketStart,eventLineOrigin} from './replay';
import type {VisualDrawing} from './referenceVisuals';
import {placeLabel} from './overlayLayout';
import type {LabelRect} from './overlayLayout';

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
        const occupied:LabelRect[]=[];
        const labels:{x:number;y:number;text:string;color:string;below:boolean;box:boolean;right:boolean;priority:number}[]=[];
        const queue=(x:number,y:number,text:string,color:string,below:boolean,box:boolean,right:boolean,priority:number)=>{if(text)labels.push({x,y,text,color,below,box,right,priority});};
        const timeSet=new Set(this.times);
        const x=(time:number,endpoint=false)=>{
          const t=bucketStart(time,this.tf);
          if(t<this.times[0])return -1;
          if(t>this.times.at(-1)!&&endpoint)return this.chart.timeScale().logicalToCoordinate(this.times.length as Logical);
          if(!timeSet.has(t))return null;
          return this.chart.timeScale().timeToCoordinate((t/1000) as UTCTimestamp);
        };
        const draw=(origin:number,end:number,price:string,label:string,color:string,dash:number[],labelAtEnd=false,below=false,eventLabel=false)=>{
          const a=x(origin),b=x(end,true),y=this.series.priceToCoordinate(Number(price)/10**this.scale);
          if(a===null||b===null||y===null||b<0||a>mediaSize.width||b<a)return;
          c.strokeStyle=color;c.fillStyle=color;c.setLineDash(dash);
          c.beginPath();c.moveTo(a,y);c.lineTo(b,y);c.stroke();
          if(a===b){c.beginPath();c.arc(a,y,2.5,0,2*Math.PI);c.fill();}
          c.setLineDash([]);
          const left=Math.max(0,a),right=Math.min(mediaSize.width,b);
          if(right>=left)queue(labelAtEnd?right:(left+right)/2,y+(below?13:-5),label,color,below,eventLabel,labelAtEnd,labelAtEnd?0:eventLabel?1:2);
        };
        for(const e of this.events){
          if(e.kind==='Bootstrap Resolve'||e.kind==='Priming Reset')continue;
          const diagnostic=e.kind.startsWith('diagnostic_');
          const external=e.provenance==='external_swing';
          // Reference confirmation is the exclusive close boundary; project
          // an endpoint beyond the loaded page to its next logical slot.
          // This does not create any future price observation.
          const resolvedEnd=external?e.confirmed_at_ms-1:diagnostic?e.confirmed_at_ms-1:e.confirmed_at_ms;
          c.lineWidth=diagnostic?1.5:e.timeframe==='4h'?2:1;
          draw(Math.max(this.displayStart,eventLineOrigin(e)),resolvedEnd,e.level_price_units,
            e.timeframe.toUpperCase()+(external&&e.kind==='initial_break'?(e.cycle_scope==='internal'?' iInit':' Init'):diagnostic?' D '+e.direction:' '+(e.cycle_scope==='internal'?'i':e.adaptive_break_basis==='selected_reference'&&e.kind==='CHoCH'?'r':'')+e.kind),
            external?((e.kind==='initial_break'||e.kind==='Initial Reset'||e.kind==='Reference Break')?'#8799ad':e.kind==='Failed CHoCH'?'#e69b2d':e.direction==='above'?'#089981':'#f23645'):e.kind==='Failed CHoCH'?'#e69b2d':e.direction==='above'?'#14a06e':'#dc414b',
            external?(e.kind==='Reference Break'||e.kind==='Initial Reset'||e.cycle_scope==='internal'||e.adaptive_break_basis==='selected_reference'&&e.kind==='CHoCH'?[4,3]:[]):e.kind==='CHoCH'?[5,4]:e.kind==='Failed CHoCH'?[2,3]:[],false,
            e.timeframe==='15m'&&e.kind==='Failed CHoCH'?e.direction==='above':e.direction==='below',!diagnostic);
        }
        // The selected hierarchy path is separate from raw rank observations.
        // Never join points across a source-data discontinuity.
        for(const tf of ['15m','4h']){
          const selected=(this.drawings as ExternalSwingDrawing[]).filter(v=>(v.hierarchy_role==='selected'||v.adaptive_role==='selected')&&v.timeframe===tf)
            .sort((a,b)=>a.source_minute_ms-b.source_minute_ms);
          c.strokeStyle='rgba(150,164,184,.7)';c.lineWidth=tf==='4h'?1.8:1.1;c.setLineDash([]);
          for(let i=1;i<selected.length;i++){
            const a=selected[i-1],b=selected[i];if(a.hierarchy_segment!==b.hierarchy_segment||a.adaptive_segment!==b.adaptive_segment)continue;
            const ax=x(a.source_minute_ms),bx=x(b.source_minute_ms),ay=this.series.priceToCoordinate(Number(a.price_units)/10**this.scale),by=this.series.priceToCoordinate(Number(b.price_units)/10**this.scale);
            if(ax===null||bx===null||ay===null||by===null||ax<0||bx<0)continue;
            c.beginPath();c.moveTo(ax,ay);c.lineTo(bx,by);c.stroke();
          }
        }
        for(const v of this.drawings){
          const color=v.provenance==='external_raw'?(v.side===1?'#f23645':'#089981'):v.role==='strong'?'#2da55a':v.role==='weak'?'#dc505a':'#e69b2d';
          if(v.kind==='line'&&v.end_ms!==null){
            c.lineWidth=v.role==='strong'?2:1;
            draw(v.origin_ms,v.end_ms,v.price_units,v.active?v.label:'',color,
              v.role==='strong'?[]:[5,4],true,v.side===-1);
          }else{
            const a=x(v.provenance==='external_raw'&&'source_minute_ms' in v&&typeof v.source_minute_ms==='number'?v.source_minute_ms:v.origin_ms),y=this.series.priceToCoordinate(Number(v.price_units)/10**this.scale);
            if(a===null||a<0||a>mediaSize.width||y===null)continue;
            if('hierarchy_role' in v||'adaptive_role' in v){c.fillStyle=color;c.beginPath();c.arc(a,y,2.7,0,2*Math.PI);c.fill();}
            queue(a,y+(v.side===1?-8:15),v.label,color,v.side===-1,false,false,3);
          }
        }
        c.lineWidth=1.5;
        for(const l of this.levels){
          if(l.provenance?.startsWith('external_')){
            const developing=l.role.startsWith('Developing');
            c.lineWidth=l.timeframe==='4h'?2:1.4;
            draw(l.source_minute_ms??l.origin_ms,this.times.at(-1)!,l.price_units,l.timeframe.toUpperCase()+' '+(l.cycle_scope==='internal'?'i':'')+l.role,
              l.role.startsWith('Initial')||l.role.startsWith('Transition')?'#e69b2d':developing||l.role.startsWith('Context')||l.role.startsWith('Reference')?'#8799ad':l.provenance.endsWith('_bullish')?'#089981':'#f23645',developing||l.role.startsWith('Context')||l.role.startsWith('Initial')||l.role.startsWith('Transition')?[2,4]:l.cycle_scope==='internal'||l.role.startsWith('Reference')?[4,3]:[],true,l.role.endsWith('Low'));
            continue;
          }
          draw(l.origin_ms,this.times.at(-1)!,l.price_units,
          l.timeframe.toUpperCase()+(l.provenance?' ':' D ')+l.role,
          l.provenance==='weak'||l.provenance==='qualified_pullback_weak'?'#e36b76':l.provenance==='bos_strong'?'#34bfa3':l.provenance==='failed_choch_reclaim'?'#f2ad58':'#8ab9f4',
          l.provenance==='bos_strong'?[]:[5,4]);
        }
        c.setLineDash([]);c.textAlign='left';
        for(const l of labels.sort((a,b)=>a.priority-b.priority)){
          const w=Math.ceil(c.measureText(l.text).width)+10,h=15;
          const r=placeLabel(l.right?l.x-w:l.x-w/2,l.y-11,w,h,mediaSize.width,mediaSize.height,occupied,l.below);
          if(!r)continue;
          occupied.push(r);
          if(l.box){c.fillStyle='rgba(110,120,135,.17)';c.fillRect(r.x,r.y,r.w,r.h);}
          c.fillStyle=l.color;c.fillText(l.text,r.x+5,r.y+11);
        }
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
