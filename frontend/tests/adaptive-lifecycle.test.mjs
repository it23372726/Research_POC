import test from 'node:test';
import assert from 'node:assert/strict';
import {checkedEngine,isAdaptiveLifecycleEngine} from '../src/replay.ts';
const w=14400000,at=6*w,meta={canonical_fingerprint:'c',derived_fingerprint:'d',quality_fingerprint:'q'};
const promoted={level_id:'t',timeframe:'4h',role:'Transition Low',price_units:'90',origin_ms:w,source_minute_ms:w+60000,qualified_at_ms:3*w,provenance:'external_transition_bullish'};
const choch={event_id:'e',kind:'CHoCH',timeframe:'4h',direction:'above',level_price_units:'100',origin_ms:0,source_minute_ms:60000,qualified_at_ms:w,confirmed_at_ms:3*w,trigger_open_ms:2*w,reason:'protected',provenance:'external_swing',promoted,adaptive_break_basis:'protected_level',lifecycle_before:'confirmed',lifecycle_after:'transition',confirmed_before:'bearish',confirmed_after:'bearish',phase_direction_before:'bearish',phase_direction_after:'bullish'};
const ref={...choch,event_id:'r',kind:'Reference Break',direction:'below',origin_ms:3*w,source_minute_ms:3*w+60000,qualified_at_ms:4*w,confirmed_at_ms:5*w,trigger_open_ms:4*w,promoted:null,adaptive_break_basis:'selected_reference',lifecycle_before:'transition',phase_direction_before:'bullish'};
const r={...meta,available:true,in_range:true,diagnostic_only:false,engine_id:'adaptive-smc-v2-fine',external_version:1,adaptive_version:1,adaptive_structure_version:2,adaptive_profile:'fine',adaptive_window:31,adaptive_warmup:15,adaptive_multiplier:1.5,selection_only:false,reference_parity_verified:false,research_accepted:false,start_ms:0,end_ms:7*w,run_fingerprint:'a'.repeat(64),as_of_ms:at,events:[choch,ref],external_swings:[],snapshot:{at_ms:at,decision_state:'unresolved',context_state:'Adaptive V2',levels:[promoted],diagnostics:[]}};
test('lifecycle accepts provisional protection and reference-only breaks',()=>{
 assert.equal(isAdaptiveLifecycleEngine('adaptive-smc-v2-fine'),true);
 assert.equal(checkedEngine(r,'adaptive-smc-v2-fine',at,meta),r);
});
test('lifecycle rejects false CHoCH or reference promotion during transition',()=>{
 for(const bad of [{...ref,kind:'CHoCH'},{...ref,promoted},{...ref,confirmed_after:'bullish'},{...ref,phase_direction_after:'bearish'},{...ref,lifecycle_after:'confirmed'}])
   assert.throws(()=>checkedEngine({...r,events:[choch,bad]},'adaptive-smc-v2-fine',at,meta));
 assert.throws(()=>checkedEngine({...r,events:[{...choch,lifecycle_before:'initial',confirmed_before:null}]},'adaptive-smc-v2-fine',at,meta));
});
