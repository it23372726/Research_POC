import test from 'node:test';
import assert from 'node:assert/strict';
import {checkedEngine,isAdaptiveEngine} from '../src/replay.ts';
const w=14400000,at=4*w,meta={canonical_fingerprint:'c',derived_fingerprint:'d',quality_fingerprint:'q'};
const raw={timeframe:'4h',kind:'pivot',role:'candidate',side:1,label:'4H H',origin_ms:0,source_minute_ms:60000,available_at_ms:w,price_units:'100',provenance:'external_raw',end_ms:null,adaptive_role:'raw',adaptive_segment:1};
const selected={...raw,adaptive_role:'selected',available_at_ms:3*w,evidence_at_ms:w,reversal_source_ms:w+60000,reversal_price_units:'80',scale:.05,threshold:.125,reversal_magnitude:Math.abs(Math.log(.8))};
const r={...meta,available:true,in_range:true,diagnostic_only:false,engine_id:'adaptive-pw-medium',external_version:1,adaptive_version:1,adaptive_profile:'medium',adaptive_window:31,adaptive_warmup:15,adaptive_multiplier:2.5,selection_only:true,reference_parity_verified:false,research_accepted:false,start_ms:0,end_ms:5*w,run_fingerprint:'a'.repeat(64),as_of_ms:at,events:[],external_swings:[raw,selected],snapshot:{at_ms:at,decision_state:'unresolved',context_state:'Adaptive medium',levels:[],diagnostics:[]}};
test('adaptive selection is independent of hierarchy and breaks',()=>{
 assert.equal(isAdaptiveEngine('adaptive-pw-medium'),true);
 assert.equal(checkedEngine(r,'adaptive-pw-medium',at,meta),r);
 for(const bad of [{...r,adaptive_multiplier:4},{...r,selection_only:false},{...r,events:[{}]},{...r,snapshot:{...r.snapshot,levels:[{}]}}])
  assert.throws(()=>checkedEngine(bad,'adaptive-pw-medium',at,meta));
});
test('adaptive evidence cannot be future, misordered or below threshold',()=>{
 for(const bad of [{...selected,available_at_ms:at+w},{...selected,evidence_at_ms:at+w},{...selected,reversal_source_ms:0},{...selected,reversal_price_units:'120'},{...selected,threshold:.5},{...selected,reversal_magnitude:.01},{...selected,adaptive_segment:0}])
  assert.throws(()=>checkedEngine({...r,external_swings:[bad]},'adaptive-pw-medium',at,meta));
});
