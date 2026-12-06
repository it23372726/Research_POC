export type VisualDrawing = {
  kind:'line'|'pivot'|'candidate';
  role:'weak'|'strong'|'transition'|'candidate';
  side:-1|1; label:string; origin_ms:number; available_at_ms:number;
  price_units:string; provenance:string; end_ms:number|null; active?:boolean;
};
export type ReferenceVisuals = {
  lines:VisualDrawing[]; pivots:VisualDrawing[]; candidate:VisualDrawing|null;
  dashboard:Record<string,string|number|boolean|null>|null;
};
export type DisplayOptions = {start:number; weakStrong:boolean; swings:boolean; candidates:boolean};
const safe=(v:unknown):v is number=>typeof v==='number'&&Number.isSafeInteger(v)&&v>=0;
export function checkVisuals(v:ReferenceVisuals,cutoff:number,stateAt:number|null):void {
  if(!v||!Array.isArray(v.lines)||!Array.isArray(v.pivots)||
     (v.candidate!==null&&typeof v.candidate!=='object'))throw Error('Invalid reference visuals');
  const all=[...v.lines,...v.pivots,...(v.candidate?[v.candidate]:[])];
  for(const x of all){
    if(!safe(x.origin_ms)||!safe(x.available_at_ms)||x.origin_ms>x.available_at_ms||
       x.available_at_ms>(stateAt??cutoff)||x.available_at_ms>cutoff||
       ![-1,1].includes(x.side)||typeof x.label!=='string'||typeof x.provenance!=='string'||
       typeof x.price_units!=='string'||!/^\d+$/.test(x.price_units)||
       !['weak','strong','transition','candidate'].includes(x.role)||
       (x.kind==='line'?(!safe(x.end_ms)||x.end_ms<x.available_at_ms||x.end_ms>(stateAt??cutoff)||typeof x.active!=='boolean'):x.end_ms!==null))
      throw Error('Ineligible reference drawing');
  }
  if(v.lines.some(x=>x.kind!=='line')||v.pivots.some(x=>x.kind!=='pivot')||
     (v.candidate&&v.candidate.kind!=='candidate')||
     (stateAt===null&&(all.length||v.dashboard!==null)))throw Error('Invalid reference drawing group');
  if(v.dashboard){
    for(const k of ['ready_since_ms','last_priming_reset_ms','last_internal_failed_ms','anchor_ms','first_open_ms','last_open_ms']){
      const t=v.dashboard[k];
      if(t!==null&&(!safe(t)||t>(stateAt??cutoff)))throw Error('Future dashboard field');
    }
  }
}
export function visibleDrawings(v:ReferenceVisuals,opts:DisplayOptions):VisualDrawing[]{
  return [
    ...(opts.weakStrong?v.lines.filter(x=>x.end_ms!==null&&x.end_ms>=opts.start)
      .map(x=>({...x,origin_ms:Math.max(opts.start,x.origin_ms)})):[]),
    ...(opts.swings?v.pivots.filter(x=>x.origin_ms>=opts.start):[]),
    ...(opts.candidates&&v.candidate&&v.candidate.available_at_ms>=opts.start?
      [{...v.candidate,origin_ms:Math.max(opts.start,v.candidate.origin_ms)}]:[]),
  ];
}
