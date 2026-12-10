import type {Annotation, Candle, Interval, Metadata} from './model';
import {checkVisuals} from './referenceVisuals.ts';
import type {ReferenceVisuals, VisualDrawing} from './referenceVisuals';

export type Developing = {row:Candle; observed_through_ms:number; elapsed_expected_count:number;
  prefix_complete:boolean; annotation:Annotation};
export type EngineId = 'diagnostic-range' | 'diagnostic-close' | 'reference15-candidate' | 'reference15-history' | 'reference15-primary4' | 'reference15-pine' | 'external-pw' | 'external-minute-pw' | 'hierarchy-geometric-it' | 'hierarchy-geometric-lt' | 'hierarchy-pw-it' | 'hierarchy-pw-lt' | 'hierarchy-minute-pw-it' | 'hierarchy-minute-pw-lt' | 'hierarchy-external-geometric-it' | 'hierarchy-external-geometric-lt' | 'hierarchy-external-pw-it' | 'hierarchy-external-pw-lt' | 'hierarchy-external-minute-pw-it' | 'hierarchy-external-minute-pw-lt' | 'cycle-pw' | 'cycle-minute-pw' | 'adaptive-pw-fine' | 'adaptive-pw-medium' | 'adaptive-pw-coarse' | 'adaptive-smc-fine' | 'adaptive-smc-medium' | 'adaptive-smc-coarse' | 'adaptive-smc-v2-fine' | 'adaptive-smc-v2-medium' | 'adaptive-smc-v2-coarse' | 'range-pw' | 'range-minute-pw';
export const isHierarchyBreakEngine=(id:EngineId|'off')=>id.startsWith('hierarchy-external-');
export const isHierarchyEngine=(id:EngineId|'off')=>id.startsWith('hierarchy-');
export const isRangeEngine=(id:EngineId|'off')=>id.startsWith('range-');
export const isCycleEngine=(id:EngineId|'off')=>id.startsWith('cycle-')||isRangeEngine(id);
export const isAdaptiveLifecycleEngine=(id:EngineId|'off')=>id.startsWith('adaptive-smc-v2-');
export const isAdaptiveStructureEngine=(id:EngineId|'off')=>id.startsWith('adaptive-smc-');
export const isAdaptiveEngine=(id:EngineId|'off')=>id.startsWith('adaptive-');
export const isExternalEngine=(id:EngineId|'off')=>id==='external-pw'||id==='external-minute-pw'||isHierarchyEngine(id)||isCycleEngine(id)||isAdaptiveEngine(id);
export type ExternalSwingDrawing=VisualDrawing & {timeframe:'15m'|'4h';source_minute_ms:number; hierarchy_role?:'ranked'|'selected'; hierarchy_rank?:number; hierarchy_segment?:number; evidence_at_ms?:number; bridge?:boolean; left_anchor_ms?:number|null; right_anchor_ms?:number; adaptive_role?:'raw'|'selected'; adaptive_segment?:number; reversal_source_ms?:number; reversal_price_units?:string; scale?:number; threshold?:number; reversal_magnitude?:number};
export type StructuralEvent = {event_id:string; kind:string; timeframe:'15m'|'4h'; direction:'above'|'below';
  level_price_units:string; origin_ms:number; qualified_at_ms:number; confirmed_at_ms:number;
  trigger_open_ms:number; reason:string; source_minute_ms?:number|null; geometry?:string; provenance?:string;
  promoted?:StructuralLevel|null; transition_anchor_ms?:number|null; cycle_scope?:'external'|'internal'; closed_cycle_id?:string|null; next_cycle_id?:string; parent_cycle_id?:string|null; transition_reclaim?:boolean; range_id?:string|null; context4h_range_id?:string|null; adaptive_break_basis?:'selected_reference'|'protected_level'; lifecycle_before?:string; lifecycle_after?:string; confirmed_before?:string|null; confirmed_after?:string|null; phase_direction_before?:string|null; phase_direction_after?:string|null};
export type StructuralLevel = {level_id:string; timeframe:'15m'|'4h'; role:string; price_units:string;
  origin_ms:number; qualified_at_ms:number; source_minute_ms?:number|null; geometry?:string; provenance?:string; cycle_scope?:'external'|'internal'; cycle_id?:string; parent_cycle_id?:string|null; range_id?:string|null};
export type Snapshot = {at_ms:number; decision_state:string; context_state:string;
  levels:StructuralLevel[]; diagnostics:string[]};
export type EngineResult = {available:false; reason:string} | {available:true; in_range:boolean;
  diagnostic_only:boolean; reference_parity_verified?:boolean; research_accepted?:boolean; tick_units?:number; initialization_profile?:string; primary_mode?:string; settings?:Record<string,number>; primary_settings?:Record<string,number|boolean>; reference_source_sha256?:string; engine_id:EngineId; run_fingerprint:string; start_ms:number; end_ms:number;
  as_of_ms:number; canonical_fingerprint:string; derived_fingerprint:string; quality_fingerprint:string|null;
  snapshot:Snapshot|null; events:StructuralEvent[]; reference_visuals?:ReferenceVisuals|null; external_version?:number; external_swings?:ExternalSwingDrawing[]; hierarchy_rank?:number; hierarchy_method?:string; selection_only?:boolean; cycle_version?:number; adaptive_version?:number; adaptive_profile?:string; adaptive_window?:number; adaptive_warmup?:number; adaptive_multiplier?:number; adaptive_structure_version?:number; range_version?:number};
const widths:Record<Interval,number>={'1m':60000,'5m':300000,'15m':900000,'30m':1800000,
  '1h':3600000,'2h':7200000,'4h':14400000,'1d':86400000,'1w':604800000};
export function bucketStart(t:number, tf:Interval):number {
  const origin=tf==='1w'?4*86400000:0;
  return origin+Math.floor((t-origin)/widths[tf])*widths[tf];
}
const exact=(v:unknown):v is string=>typeof v==='string' && /^\d+$/.test(v);
const safe=(v:unknown):v is number=>typeof v==='number' && Number.isSafeInteger(v) && v>=0;

export function checkedDeveloping(value:unknown, tf:Interval, cutoff:number, meta:Metadata):Developing|null {
  const p=value as {interval:Interval;as_of_ms:number;canonical_fingerprint:string;derived_fingerprint:string;
    aggregation_version:number;quality_fingerprint:string|null;developing:Developing|null};
  if (!p || p.interval!==tf || p.as_of_ms!==cutoff || p.canonical_fingerprint!==meta.canonical_fingerprint ||
    p.derived_fingerprint!==meta.derived_fingerprint || p.aggregation_version!==meta.aggregation_version ||
    p.quality_fingerprint!==meta.quality_fingerprint) throw Error('Developing response identity mismatch');
  if (p.developing===null) return null;
  const d=p.developing, r=d?.row, start=bucketStart(cutoff,tf);
  if (!r || tf==='1m' || r.open_time_ms!==start || r.available_at_ms!==start+widths[tf] ||
      r.available_at_ms<=cutoff || r.close_time_ms!==r.available_at_ms-1 ||
      r.is_closed!==false || r.is_complete!==false || !safe(d.observed_through_ms) ||
      d.observed_through_ms>cutoff || d.observed_through_ms!==r.last_input_ms+60000 ||
      !safe(r.first_input_ms) || !safe(r.last_input_ms) || r.first_input_ms<start ||
      r.first_input_ms>r.last_input_ms || !safe(r.high_source_ms) || !safe(r.low_source_ms) ||
      [r.high_source_ms,r.low_source_ms].some(t=>t<r.first_input_ms||t>r.last_input_ms) ||
      d.elapsed_expected_count!==Math.floor((cutoff-start)/60000) ||
      r.expected_count!==widths[tf]/60000 || !safe(r.observed_count) || r.observed_count<1 ||
      r.observed_count>d.elapsed_expected_count || d.prefix_complete!==(r.observed_count===d.elapsed_expected_count) ||
      d.annotation?.open_time_ms!==start ||
      ![r.open_price_units,r.high_price_units,r.low_price_units,r.close_price_units,
        r.base_volume_units,r.quote_volume_units,r.trade_count,r.taker_buy_base_units,r.taker_buy_quote_units].every(exact))
    throw Error('Ineligible developing observation');
  return d;
}
export function enginePath(id:EngineId,start:number,end:number,cutoff:number):string {
  return '/api/engine?'+new URLSearchParams({engine_id:id,start_ms:String(start),end_ms:String(end),as_of_ms:String(cutoff)});
}
export function checkedEngine(value:unknown,id:EngineId,cutoff:number,meta:Metadata):EngineResult {
  const r=value as EngineResult;
  if (r?.available===false && typeof r.reason==='string') return r;
  if(isExternalEngine(id)){checkExternal(r,id,cutoff,meta);return r;}
  const combined=id==='reference15-primary4'||id==='reference15-pine';
  const reference=id==='reference15-candidate'||id==='reference15-history'||combined;
  const sourceValid=(v:{origin_ms:number;source_minute_ms?:number|null;geometry?:string})=>
    (safe(v.source_minute_ms)&&v.source_minute_ms>=v.origin_ms&&v.source_minute_ms<v.origin_ms+900000) ||
    (combined&&v.geometry==='close_seed'&&v.source_minute_ms===null);
  if (!r || r.available!==true || r.diagnostic_only!==!reference || r.engine_id!==id ||
      (reference && (r.reference_parity_verified!==false || r.research_accepted!==false || !safe(r.tick_units) || r.tick_units===0)) ||
      ((id==='reference15-history'||combined) && !['pine_reference','research_full_candidate'].includes(r.initialization_profile??'')) ||
      (combined&&!['hybrid','choch_only'].includes(r.primary_mode??'')) ||
      (id==='reference15-pine'&&(r.initialization_profile!=='pine_reference'||r.start_ms!==1714521600000)) ||
      r.as_of_ms!==cutoff || r.canonical_fingerprint!==meta.canonical_fingerprint ||
      r.derived_fingerprint!==meta.derived_fingerprint || r.quality_fingerprint!==meta.quality_fingerprint ||
      !safe(r.start_ms)||!safe(r.end_ms)||r.start_ms>=r.end_ms ||
      r.in_range!==(r.start_ms<=cutoff&&cutoff<=r.end_ms) || !Array.isArray(r.events) ||
      (!r.in_range&&(r.events.length!==0||r.snapshot!==null))) throw Error('Engine response identity mismatch');
  for(const e of r.events) {
    if (!safe(e.origin_ms)||!safe(e.qualified_at_ms)||!safe(e.confirmed_at_ms)||
        !(e.origin_ms<e.qualified_at_ms&&e.qualified_at_ms<=e.confirmed_at_ms&&e.confirmed_at_ms<=cutoff)||
        !exact(e.level_price_units)||!['15m','4h'].includes(e.timeframe)||
        !['above','below'].includes(e.direction)||!(reference ? ['BOS','CHoCH','Failed CHoCH','Bootstrap Resolve','Priming Reset'] : ['diagnostic_close_above','diagnostic_close_below']).includes(e.kind) ||
        (reference && ((!combined&&e.timeframe!=='15m')||!sourceValid(e)||
          !safe(e.trigger_open_ms)||e.trigger_open_ms+(e.timeframe==='4h'?14400000:900000)!==e.confirmed_at_ms ||
          (e.timeframe==='4h'&&(e.confirmed_at_ms%14400000!==0||!['BOS','CHoCH','Failed CHoCH'].includes(e.kind))) ||
          (e.kind==='BOS' && (!e.promoted || e.promoted.provenance!=='bos_strong'||e.promoted.qualified_at_ms!==e.confirmed_at_ms||
            !safe(e.promoted.origin_ms)||e.promoted.origin_ms>=(e.timeframe==='4h'?e.confirmed_at_ms:e.trigger_open_ms)||!exact(e.promoted.price_units))) ||
          (combined&&e.timeframe==='4h'&&e.kind==='Failed CHoCH'&&(!e.promoted||e.promoted.provenance!=='failed_choch_reclaim'||
            e.promoted.qualified_at_ms!==e.confirmed_at_ms||!safe(e.promoted.origin_ms)||e.promoted.origin_ms>=e.confirmed_at_ms||
            !exact(e.promoted.price_units))))))
      throw Error('Ineligible engine event');
  }
  if(r.snapshot) {
    if (!safe(r.snapshot.at_ms)||r.snapshot.at_ms>cutoff||!Array.isArray(r.snapshot.levels)||
        r.snapshot.levels.some(l=>!safe(l.origin_ms)||!safe(l.qualified_at_ms)||l.origin_ms>=l.qualified_at_ms||
          l.qualified_at_ms>r.snapshot!.at_ms||!exact(l.price_units)||!['15m','4h'].includes(l.timeframe)||
          (reference && ((!combined&&l.timeframe!=='15m')||!sourceValid(l)||
            !(l.timeframe==='15m'?['weak','bos_strong']:['qualified_pullback_weak','bos_strong','failed_choch_reclaim','15m_bos_seed','transition_reference']).includes(l.provenance??'')))))
      throw Error('Ineligible engine state');
  }
  if(r.reference_visuals!=null){
    if(!combined)throw Error('Unexpected reference visuals');
    checkVisuals(r.reference_visuals,cutoff,r.snapshot?.at_ms??null);
  }
  return r;
}

// Experimental external candidates have their own contract. Do not weaken
// the original Pine/reference validators to accommodate them.
function checkExternal(r:EngineResult,id:EngineId,cutoff:number,meta:Metadata):void {
  if(!r||r.available!==true||r.engine_id!==id||r.external_version!==1||r.diagnostic_only!==false||
      r.research_accepted!==false||r.reference_parity_verified!==false||
      r.as_of_ms!==cutoff||r.canonical_fingerprint!==meta.canonical_fingerprint||
      r.derived_fingerprint!==meta.derived_fingerprint||r.quality_fingerprint!==meta.quality_fingerprint||
      !safe(r.start_ms)||!safe(r.end_ms)||r.start_ms>=r.end_ms||
      typeof r.run_fingerprint!=='string'||!/^[a-f0-9]{64}$/.test(r.run_fingerprint)||
      r.in_range!==(r.start_ms<=cutoff&&cutoff<=r.end_ms)||
      !Array.isArray(r.events)||!Array.isArray(r.external_swings)||r.reference_visuals!=null||
      (!r.in_range&&(r.events.length>0||r.external_swings.length>0||r.snapshot!==null)))
    throw Error('External engine response identity mismatch');
  const owned=isRangeEngine(id),cycle=isCycleEngine(id),adaptive=isAdaptiveEngine(id),adaptiveSMC=isAdaptiveStructureEngine(id),lifecycle=isAdaptiveLifecycleEngine(id);
  const profile=id.slice(lifecycle?'adaptive-smc-v2-'.length:adaptiveSMC?'adaptive-smc-'.length:'adaptive-pw-'.length), multiplier=({fine:1.5,medium:2.5,coarse:4} as Record<string,number>)[profile];
  if(adaptive?(r.adaptive_version!==1||r.adaptive_profile!==profile||r.adaptive_multiplier!==multiplier||r.adaptive_window!==31||r.adaptive_warmup!==15||r.selection_only!==!adaptiveSMC||(!adaptiveSMC&&(r.events.length!==0||(r.snapshot?.levels.length??0)!==0))):[r.adaptive_version,r.adaptive_profile,r.adaptive_multiplier,r.adaptive_window,r.adaptive_warmup].some(x=>x!==undefined))throw Error('Adaptive selection identity mismatch');
  if(adaptiveSMC?r.adaptive_structure_version!==(lifecycle?2:1):r.adaptive_structure_version!==undefined)throw Error('Unexpected adaptive structure version');
  if(owned?r.range_version!==1:r.range_version!==undefined)throw Error('Unexpected range version');
  if(cycle?r.cycle_version!==1:r.cycle_version!==undefined)throw Error('Unexpected cycle version');
  const scope=(v:unknown)=>v==='external'||v==='internal';
  const cid=(v:unknown)=>typeof v==='string'&&v.length>0;
  const parent=(v:unknown)=>v===null||cid(v);
  const hierarchy=isHierarchyEngine(id),rank=id.endsWith('-it')?2:3;
  const method=id.includes('-geometric-')?'three_bar':id.includes('-minute-pw-')?'minute_pw':'previous_wick';
  if(hierarchy&&(r.selection_only===isHierarchyBreakEngine(id)||typeof r.selection_only!=='boolean'||r.hierarchy_rank!==rank||r.hierarchy_method!==method||(!isHierarchyBreakEngine(id)&&(r.events.length!==0||(r.snapshot?.levels.length??0)!==0))))
    throw Error('Hierarchy mode or selection-only output mismatch');
  if(!hierarchy&&((!adaptive&&r.selection_only!==undefined)||r.hierarchy_rank!==undefined||r.hierarchy_method!==undefined))throw Error('Unexpected hierarchy response');
  const geo=(p:{timeframe:string;origin_ms:number;source_minute_ms?:number|null},at:number)=>{
    const w=p.timeframe==='4h'?14400000:p.timeframe==='15m'?900000:0;
    return w>0&&safe(p.origin_ms)&&p.origin_ms%w===0&&safe(p.source_minute_ms)&&
      p.source_minute_ms%60000===0&&p.source_minute_ms>=p.origin_ms&&p.source_minute_ms<p.origin_ms+w&&p.origin_ms+w<=at;
  };
  const level=(l:StructuralLevel,at:number)=>l&&geo(l,l.qualified_at_ms)&&safe(l.qualified_at_ms)&&
    l.qualified_at_ms<=at&&exact(l.price_units)&&typeof l.level_id==='string'&&
    (owned?/^(Strong|Weak|Developing|Initial|Transition) (High|Low)$/:lifecycle?/^(Strong|Weak|Reference|Context|Initial|Transition) (High|Low)$/:adaptiveSMC?/^(Strong|Weak|Reference|Context) (High|Low)$/:/^(Strong|Weak|Developing) (High|Low)$/).test(l.role)&&
    (owned?/^external_(strong|weak|developing|initial|transition)_(bullish|bearish)$/:lifecycle?/^external_(strong|weak|reference|context|initial|transition)_(bullish|bearish)$/:adaptiveSMC?/^external_(strong|weak|reference|context)_(bullish|bearish)$/:/^external_(strong|weak|developing)_(bullish|bearish)$/).test(l.provenance??'')&&
    l.provenance?.startsWith('external_'+l.role.split(' ')[0].toLowerCase()+'_')&&
    (cycle?scope(l.cycle_scope)&&cid(l.cycle_id)&&parent(l.parent_cycle_id)&&(l.cycle_scope!=='external'||l.parent_cycle_id===null):l.cycle_scope===undefined&&l.cycle_id===undefined&&l.parent_cycle_id===undefined)&&
    (owned?(l.cycle_scope==='external'?l.range_id===null:cid(l.range_id)&&cid(l.parent_cycle_id)):l.range_id===undefined);
  const seen=new Set<string>();let previous=-1;
  for(const e of r.events){
    const w=e.timeframe==='4h'?14400000:900000;
    const k=e.timeframe+':'+e.confirmed_at_ms+(cycle?':'+e.cycle_scope:'');
    if(!safe(e.confirmed_at_ms)||e.confirmed_at_ms>cutoff||e.confirmed_at_ms<previous||
      seen.has(k)||!safe(e.qualified_at_ms)||e.qualified_at_ms>=e.confirmed_at_ms||
      !geo(e,e.qualified_at_ms)||!safe(e.trigger_open_ms)||e.trigger_open_ms+w!==e.confirmed_at_ms||
      !exact(e.level_price_units)||!['above','below'].includes(e.direction)||
      !(owned?['BOS','CHoCH','Failed CHoCH','initial_break','Initial Reset']:lifecycle?['BOS','CHoCH','Failed CHoCH','initial_break','Initial Reset','Reference Break']:(cycle||adaptiveSMC)?['BOS','CHoCH','Failed CHoCH','initial_break']:['BOS','CHoCH','initial_break']).includes(e.kind)||e.provenance!=='external_swing'||
      (cycle?(!scope(e.cycle_scope)||!parent(e.closed_cycle_id)||!cid(e.next_cycle_id)||e.next_cycle_id!==e.event_id||!parent(e.parent_cycle_id)||(e.cycle_scope==='external'&&e.parent_cycle_id!==null)||e.transition_reclaim!==(e.kind==='Failed CHoCH')||(e.kind==='initial_break')!==(e.closed_cycle_id===null)||e.closed_cycle_id===e.next_cycle_id):e.cycle_scope!==undefined)||
      (owned?((e.cycle_scope==='external'?(e.range_id!==null||e.kind==='Initial Reset'||e.kind==='Failed CHoCH'):(!cid(e.range_id)||!cid(e.parent_cycle_id)))||(e.timeframe==='15m'?!parent(e.context4h_range_id):e.context4h_range_id!==undefined)):e.range_id!==undefined||e.context4h_range_id!==undefined)||
      (adaptiveSMC?(!['selected_reference','protected_level'].includes(e.adaptive_break_basis??'')||(e.kind==='Failed CHoCH'&&e.adaptive_break_basis!=='protected_level')||(e.adaptive_break_basis==='protected_level'&&!(lifecycle?['CHoCH','Failed CHoCH','Initial Reset']:['CHoCH','Failed CHoCH']).includes(e.kind))):e.adaptive_break_basis!==undefined)||
      typeof e.event_id!=='string'||typeof e.reason!=='string'||
      (lifecycle?!checkLifecycle(e,level):(!e.promoted||
      !level(e.promoted,e.confirmed_at_ms)||e.promoted.timeframe!==e.timeframe||
      (cycle&&(e.promoted.cycle_scope!==e.cycle_scope||e.promoted.cycle_id!==e.next_cycle_id||e.promoted.parent_cycle_id!==e.parent_cycle_id||(owned&&e.promoted.range_id!==e.range_id)))||
      e.promoted.qualified_at_ms!==e.confirmed_at_ms||
      e.promoted.role!==((owned&&e.cycle_scope==='internal'?(e.kind==='initial_break'||e.kind==='Initial Reset'?'Initial':e.kind==='CHoCH'?'Transition':'Strong'):'Strong')+(e.direction==='above'?' Low':' High'))||
      e.promoted.provenance!==('external_'+e.promoted.role.split(' ')[0].toLowerCase()+'_'+(e.direction==='above'?'bullish':'bearish'))))||
      (!lifecycle&&[e.lifecycle_before,e.lifecycle_after,e.confirmed_before,e.confirmed_after,e.phase_direction_before,e.phase_direction_after].some(v=>v!==undefined)))
      throw Error('Ineligible external event');
    seen.add(k);previous=e.confirmed_at_ms;
  }
  if(r.snapshot&&(!safe(r.snapshot.at_ms)||r.snapshot.at_ms>cutoff||
      !Array.isArray(r.snapshot.levels)||!r.snapshot.levels.every(l=>level(l,r.snapshot!.at_ms))||
      typeof r.snapshot.decision_state!=='string'||typeof r.snapshot.context_state!=='string'||
      !Array.isArray(r.snapshot.diagnostics)||!r.snapshot.diagnostics.every(n=>typeof n==='string')))
    throw Error('Ineligible external state');
  for(const s of r.external_swings){
    if(!safe(s.available_at_ms)||s.available_at_ms>cutoff||!geo(s,s.available_at_ms)||
       s.kind!=='pivot'||s.role!=='candidate'||s.provenance!=='external_raw'||s.end_ms!==null||
       !exact(s.price_units)||![-1,1].includes(s.side)||typeof s.label!=='string')
      throw Error('Ineligible external swing');
    if(adaptive){
      const pos=(n:unknown):n is number=>typeof n==='number'&&Number.isFinite(n)&&n>0;
      if(!safe(s.adaptive_segment)||s.adaptive_segment<1||!['raw','selected'].includes(s.adaptive_role??''))throw Error('Invalid adaptive role');
      if(s.adaptive_role==='selected'){
        if(!safe(s.evidence_at_ms)||s.evidence_at_ms>s.available_at_ms||!geo(s,s.evidence_at_ms)||!safe(s.reversal_source_ms)||s.reversal_source_ms%60000!==0||s.reversal_source_ms<=s.source_minute_ms||s.reversal_source_ms>=s.available_at_ms||!exact(s.reversal_price_units)||!pos(s.scale)||!pos(s.threshold)||!pos(s.reversal_magnitude)||Math.abs(s.threshold-s.scale*multiplier)>1e-10||s.reversal_magnitude<s.threshold||Math.abs(s.reversal_magnitude-Math.abs(Math.log(Number(s.reversal_price_units)/Number(s.price_units))))>1e-10||(s.side===1?BigInt(s.reversal_price_units)>=BigInt(s.price_units):BigInt(s.reversal_price_units)<=BigInt(s.price_units)))throw Error('Invalid adaptive evidence');
      }else if([s.evidence_at_ms,s.reversal_source_ms,s.reversal_price_units,s.scale,s.threshold,s.reversal_magnitude].some(x=>x!==undefined))throw Error('Unexpected raw adaptive evidence');
    }else if(s.adaptive_role!==undefined||s.adaptive_segment!==undefined)throw Error('Unexpected adaptive observation');
    if(hierarchy){
      const selected=s.hierarchy_role==='selected';
      if((!selected&&s.hierarchy_role!=='ranked')||!safe(s.hierarchy_segment)||s.hierarchy_segment<1||
         !safe(s.evidence_at_ms)||s.evidence_at_ms>s.available_at_ms||!geo(s,s.evidence_at_ms)||
         typeof s.bridge!=='boolean'||!safe(s.right_anchor_ms)||s.right_anchor_ms>=s.available_at_ms||
         (s.bridge?(!selected||(s.hierarchy_rank!==1&&s.hierarchy_rank!==0)||!safe(s.left_anchor_ms)||s.left_anchor_ms>=s.source_minute_ms||s.right_anchor_ms<=s.source_minute_ms):
                   (s.hierarchy_rank!==rank||s.left_anchor_ms!==null||s.right_anchor_ms!==s.source_minute_ms))||
         (!selected&&(s.bridge||s.evidence_at_ms!==s.available_at_ms)))throw Error('Ineligible hierarchy observation');
    }else if(s.hierarchy_role!==undefined)throw Error('Unexpected hierarchy observation');
  }
}

function checkLifecycle(e:StructuralEvent,level:(l:StructuralLevel,at:number)=>boolean|undefined):boolean {
  const phase=(p:unknown,c:unknown,d:unknown)=>p==='unresolved'?c===null&&d===null:p==='initial'?c===null&&(d==='bullish'||d==='bearish'):p==='confirmed'?(c==='bullish'||c==='bearish')&&c===d:p==='transition'?(c==='bullish'||c==='bearish')&&(d==='bullish'||d==='bearish')&&c!==d:false;
  const b=e.lifecycle_before,a=e.lifecycle_after,c=e.confirmed_before,n=e.confirmed_after,d=e.phase_direction_before,nd=e.phase_direction_after;
  if(!phase(b,c,d)||!phase(a,n,nd))return false;
  if(e.kind==='Reference Break')return e.promoted===null&&b!=='unresolved'&&a===b&&c===n&&d===nd&&e.adaptive_break_basis==='selected_reference';
  const direction=e.direction==='above'?'bullish':'bearish';
  if(nd!==direction||!e.promoted||!level(e.promoted,e.confirmed_at_ms)||e.promoted.timeframe!==e.timeframe||e.promoted.qualified_at_ms!==e.confirmed_at_ms)return false;
  const role=a==='confirmed'?'Strong':a==='initial'?'Initial':'Transition';
  if(e.promoted.role!==role+(direction==='bullish'?' Low':' High')||e.promoted.provenance!=='external_'+role.toLowerCase()+'_'+direction)return false;
  switch(e.kind){
    case 'initial_break': return b==='unresolved'&&a==='initial'&&e.adaptive_break_basis==='selected_reference';
    case 'Initial Reset': return b==='initial'&&a==='initial'&&d!==nd&&e.adaptive_break_basis==='protected_level';
    case 'BOS': return b!=='unresolved'&&a==='confirmed'&&d===nd&&e.adaptive_break_basis==='selected_reference';
    case 'CHoCH': return b==='confirmed'&&a==='transition'&&c===n&&d!==nd&&e.adaptive_break_basis==='protected_level';
    case 'Failed CHoCH': return b==='transition'&&a==='confirmed'&&c===n&&d!==nd&&e.adaptive_break_basis==='protected_level';
    default: return false;
  }
}

// Original Pine 4H historical event lines start at the containing 4H block open.
export function eventLineOrigin(e:Pick<StructuralEvent,'origin_ms'|'timeframe'|'kind'|'provenance'|'source_minute_ms'>):number {
  if(e.provenance==='external_swing'&&e.source_minute_ms!=null)return e.source_minute_ms;
  return e.timeframe==='4h'&&!e.kind.startsWith('diagnostic_') ? bucketStart(e.origin_ms,'4h') : e.origin_ms;
}
