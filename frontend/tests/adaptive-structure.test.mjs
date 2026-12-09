import test from 'node:test';
import assert from 'node:assert/strict';
import {checkedEngine,isAdaptiveStructureEngine} from '../src/replay.ts';
const w=14400000,at=4*w,meta={canonical_fingerprint:'c',derived_fingerprint:'d',quality_fingerprint:'q'};
const strong={level_id:'s',timeframe:'4h',role:'Strong Low',price_units:'90',origin_ms:w,source_minute_ms:w+60000,qualified_at_ms:3*w,provenance:'external_strong_bullish'};
const e={event_id:'e',kind:'CHoCH',timeframe:'4h',direction:'above',level_price_units:'100',origin_ms:0,source_minute_ms:60000,qualified_at_ms:w,confirmed_at_ms:3*w,trigger_open_ms:2*w,reason:'active reference',provenance:'external_swing',promoted:strong,adaptive_break_basis:'selected_reference'};
const context={...strong,level_id:'ctx',role:'Context High',price_units:'150',provenance:'external_context_bullish'};
const r={...meta,available:true,in_range:true,diagnostic_only:false,engine_id:'adaptive-smc-medium',external_version:1,adaptive_version:1,adaptive_structure_version:1,adaptive_profile:'medium',adaptive_window:31,adaptive_warmup:15,adaptive_multiplier:2.5,selection_only:false,reference_parity_verified:false,research_accepted:false,start_ms:0,end_ms:5*w,run_fingerprint:'a'.repeat(64),as_of_ms:at,events:[e],external_swings:[],snapshot:{at_ms:at,decision_state:'unresolved',context_state:'Adaptive SMC',levels:[strong,context],diagnostics:[]}};
test('adaptive SMC accepts explicit reference and context provenance',()=>{
 assert.equal(isAdaptiveStructureEngine('adaptive-smc-medium'),true);
 assert.equal(checkedEngine(r,'adaptive-smc-medium',at,meta),r);
 assert.throws(()=>checkedEngine({...r,selection_only:true},'adaptive-smc-medium',at,meta));
 assert.throws(()=>checkedEngine({...r,adaptive_structure_version:undefined},'adaptive-smc-medium',at,meta));
});
test('adaptive SMC rejects unavailable or inconsistent break evidence',()=>{
 for(const bad of [{...e,adaptive_break_basis:undefined},{...e,qualified_at_ms:e.confirmed_at_ms},{...e,kind:'Failed CHoCH'},{...e,kind:'BOS',adaptive_break_basis:'protected_level'}])
  assert.throws(()=>checkedEngine({...r,events:[bad]},'adaptive-smc-medium',at,meta));
});
