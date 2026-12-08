import test from 'node:test';
import assert from 'node:assert/strict';
import {checkedEngine,eventLineOrigin,enginePath} from '../src/replay.ts';
const meta={canonical_fingerprint:'c',derived_fingerprint:'d',quality_fingerprint:'q'};
const w=14400000,at=3*w;
const strong={level_id:'s',timeframe:'4h',role:'Strong Low',price_units:'90',
 origin_ms:w,source_minute_ms:w+60000,qualified_at_ms:at,provenance:'external_strong_bullish'};
const event={event_id:'e',kind:'BOS',timeframe:'4h',direction:'above',level_price_units:'100',
 origin_ms:0,source_minute_ms:60000,qualified_at_ms:w,confirmed_at_ms:at,trigger_open_ms:2*w,
 reason:'External',provenance:'external_swing',promoted:strong};
const swing={timeframe:'4h',kind:'pivot',role:'candidate',side:1,label:'4H H',origin_ms:0,
 source_minute_ms:60000,available_at_ms:w,price_units:'100',provenance:'external_raw',end_ms:null};
const result={...meta,available:true,in_range:true,diagnostic_only:false,engine_id:'external-pw',
 external_version:1,reference_parity_verified:false,research_accepted:false,start_ms:0,end_ms:4*w,
 run_fingerprint:'a'.repeat(64),as_of_ms:at,events:[event],external_swings:[swing],
 snapshot:{at_ms:at,decision_state:'unresolved',context_state:'bullish · confirmed',levels:[strong],diagnostics:[]}};
test('external selection is distinct and source-minute geometry retained',()=>{
 assert.equal(checkedEngine(result,'external-pw',at,meta),result);
 assert.equal(eventLineOrigin(event),60000);
 assert.match(enginePath('external-minute-pw',0,at,at),/engine_id=external-minute-pw/);
 assert.throws(()=>checkedEngine(result,'external-minute-pw',at,meta));
});
test('future event, raw swing and protection are rejected',()=>{
 for(const r of [
  {...result,events:[{...event,confirmed_at_ms:at+w}]},
  {...result,external_swings:[{...swing,available_at_ms:at+w}]},
  {...result,snapshot:{...result.snapshot,levels:[{...strong,qualified_at_ms:at+w}]}},
  {...result,events:[{...event,qualified_at_ms:at}]}
 ])assert.throws(()=>checkedEngine(r,'external-pw',at,meta));
});
test('parent close, exact quantities and provenance cannot be forged',()=>{
 for(const r of [
  {...result,events:[{...event,trigger_open_ms:2*w+60000}]},
  {...result,events:[{...event,level_price_units:100}]},
  {...result,events:[{...event,promoted:{...strong,role:'Weak Low'}}]},
  {...result,external_swings:[{...swing,source_minute_ms:w}]},
  {...result,research_accepted:true},
  {...result,events:[event,event]}
 ])assert.throws(()=>checkedEngine(r,'external-pw',at,meta));
});
