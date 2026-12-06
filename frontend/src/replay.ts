import type {Annotation, Candle, Interval, Metadata} from './model';
import {checkVisuals} from './referenceVisuals.ts';
import type {ReferenceVisuals} from './referenceVisuals';

export type Developing = {row:Candle; observed_through_ms:number; elapsed_expected_count:number;
  prefix_complete:boolean; annotation:Annotation};
export type EngineId = 'diagnostic-range' | 'diagnostic-close' | 'reference15-candidate' | 'reference15-history' | 'reference15-primary4' | 'reference15-pine';
export type StructuralEvent = {event_id:string; kind:string; timeframe:'15m'|'4h'; direction:'above'|'below';
  level_price_units:string; origin_ms:number; qualified_at_ms:number; confirmed_at_ms:number;
  trigger_open_ms:number; reason:string; source_minute_ms?:number|null; geometry?:string; provenance?:string;
  promoted?:StructuralLevel|null; transition_anchor_ms?:number|null};
export type StructuralLevel = {level_id:string; timeframe:'15m'|'4h'; role:string; price_units:string;
  origin_ms:number; qualified_at_ms:number; source_minute_ms?:number|null; geometry?:string; provenance?:string};
export type Snapshot = {at_ms:number; decision_state:string; context_state:string;
  levels:StructuralLevel[]; diagnostics:string[]};
export type EngineResult = {available:false; reason:string} | {available:true; in_range:boolean;
  diagnostic_only:boolean; reference_parity_verified?:boolean; research_accepted?:boolean; tick_units?:number; initialization_profile?:string; primary_mode?:string; settings?:Record<string,number>; primary_settings?:Record<string,number|boolean>; reference_source_sha256?:string; engine_id:EngineId; run_fingerprint:string; start_ms:number; end_ms:number;
  as_of_ms:number; canonical_fingerprint:string; derived_fingerprint:string; quality_fingerprint:string|null;
  snapshot:Snapshot|null; events:StructuralEvent[]; reference_visuals?:ReferenceVisuals|null};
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

// Original Pine 4H historical event lines start at the containing 4H block open.
export function eventLineOrigin(e:Pick<StructuralEvent,'origin_ms'|'timeframe'|'kind'>):number {
  return e.timeframe==='4h'&&!e.kind.startsWith('diagnostic_') ? bucketStart(e.origin_ms,'4h') : e.origin_ms;
}
