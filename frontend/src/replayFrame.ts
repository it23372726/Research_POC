/** Display-frame coordination only. Existing response validators remain authoritative. */
import type {Page,Position} from './model';
import type {CandleWindow,Range} from './window';
import type {Developing,EngineResult} from './replay';

export type Frame={key:string;scope:string;cutoff:number;generation:number;window:CandleWindow;
  partial:Developing|null;engine:EngineResult|null};
export function eligibleFrame(frame:Frame|undefined,scope:string,target:number):Frame|undefined{
  return frame&&frame.scope===scope&&frame.cutoff<=target?frame:undefined;
}
export function frameReady(frame:Frame|undefined,key:string):boolean{
  return frame?.key===key;
}

/** Retain only already validated, closed immutable rows. Fresh page wins on overlap.
 * If user is viewing older history, do not discard it when the clock advances.
 * A detached window can load its later edge separately; it never invents bars.
 */
export function advanceWindow(old:CandleWindow,fresh:Page,pos:Position,limit:number,anchor:number|null):CandleWindow{
  const p=old.page;
  const latest=pos.cursor===null&&pos.direction==='backward';
  const base={page:fresh,earlier:pos.direction==='backward'?fresh.has_more:pos.cursor!==null,
    later:pos.direction==='forward'?fresh.has_more:pos.cursor!==null};
  if(p.interval!==fresh.interval||p.dataset_fingerprint!==fresh.dataset_fingerprint||
     p.aggregation_version!==fresh.aggregation_version||
     p.inspection_metadata.quality_fingerprint!==fresh.inspection_metadata.quality_fingerprint||
     p.inspection_metadata.status!==fresh.inspection_metadata.status||
     p.as_of_ms>=fresh.as_of_ms||!p.rows.length)return base;
  if(old.later||!latest){
    // All retained rows were completed at an earlier cutoff. The new server
    // page confirms the same immutable dataset and quality identity.
    return {...old,later:true,page:{...p,as_of_ms:fresh.as_of_ms,partitions_read:fresh.partitions_read}};
  }
  if(!fresh.rows.length)return base;
  const first=fresh.rows[0].open_time_ms;
  const overlap=p.rows.findIndex(r=>r.open_time_ms===first);
  if(overlap<0)return base; // disjoint range: never bridge an unqueried gap
  const prefix=p.rows.slice(0,overlap);
  const rows=[...prefix,...fresh.rows];
  const annotations=[...p.inspection_metadata.annotations.slice(0,overlap),...fresh.inspection_metadata.annotations];
  const overflow=Math.max(0,rows.length-limit);
  // Leave headroom after pruning rather than replacing the entire chart on
  // every subsequent append. Never discard the fresh page just for headroom.
  let from=overflow?Math.max(overflow,Math.min(prefix.length,overflow+Math.floor(limit/6))):0;
  if(anchor!==null){
    const i=rows.findIndex(r=>r.open_time_ms===anchor);
    if(i>=0&&i<from)from=i<overflow?Math.max(0,i-60):overflow;
  }
  const to=Math.min(rows.length,from+limit);
  return {page:{...fresh,rows:rows.slice(from,to),
    inspection_metadata:{...fresh.inspection_metadata,annotations:annotations.slice(from,to)}},
    earlier:from>0||(prefix.length?old.earlier:fresh.has_more),later:to<rows.length};
}

export type RenderPoint={time:number;key:string};
export type SeriesPlan={kind:'none'}|{kind:'replace'}|{kind:'tail';from:number};
/** Lightweight Charts update() is safe only for an unchanged prefix and
 * replacement of the previous last point and/or appending newer points. */
export function seriesPlan(old:readonly RenderPoint[],next:readonly RenderPoint[]):SeriesPlan{
  if(!old.length||next.length<old.length)return {kind:'replace'};
  const same=(i:number)=>old[i].time===next[i].time&&old[i].key===next[i].key;
  for(let i=0;i<old.length-1;i++)if(!same(i))return {kind:'replace'};
  const last=old.length-1;
  if(old[last].time!==next[last].time)return {kind:'replace'};
  if(!same(last))return {kind:'tail',from:last};
  return next.length===old.length?{kind:'none'}:{kind:'tail',from:old.length};
}
export function nearLatest(count:number,range:Range):boolean{
  return count-1-range.to<=12;
}
export function sameRange(a:Range|null,b:Range):boolean{
  return !!a&&Math.abs(a.from-b.from)<0.001&&Math.abs(a.to-b.to)<0.001;
}
export function inspectorWidth(value:number,available=Infinity):number{
  return Math.round(Math.max(240,Math.min(560,Math.max(240,available-360),Number.isFinite(value)?value:320)));
}
