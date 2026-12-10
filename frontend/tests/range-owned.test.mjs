import test from 'node:test';
import assert from 'node:assert/strict';
import {checkedEngine,isRangeEngine} from '../src/replay.ts';
const w=14400000,at=5*w,meta={canonical_fingerprint:'c',derived_fingerprint:'d',quality_fingerprint:'q'};
const promoted={level_id:'i',timeframe:'4h',role:'Initial Low',price_units:'90',origin_ms:2*w,source_minute_ms:2*w+60000,qualified_at_ms:4*w,provenance:'external_initial_bullish',cycle_scope:'internal',cycle_id:'i',parent_cycle_id:'p',range_id:'range'};
const e={event_id:'i',kind:'initial_break',timeframe:'4h',direction:'above',level_price_units:'100',origin_ms:w,source_minute_ms:w+60000,qualified_at_ms:2*w,confirmed_at_ms:4*w,trigger_open_ms:3*w,reason:'child',provenance:'external_swing',promoted,cycle_scope:'internal',closed_cycle_id:null,next_cycle_id:'i',parent_cycle_id:'p',range_id:'range',transition_reclaim:false};
const r={...meta,available:true,in_range:true,diagnostic_only:false,engine_id:'range-pw',external_version:1,cycle_version:1,range_version:1,reference_parity_verified:false,research_accepted:false,start_ms:0,end_ms:6*w,run_fingerprint:'a'.repeat(64),as_of_ms:at,events:[e],external_swings:[],snapshot:{at_ms:at,decision_state:'unresolved',context_state:'range owned',levels:[promoted],diagnostics:[]}};
test('owned child requires range and parent identity',()=>{
 assert.equal(isRangeEngine('range-pw'),true);
 assert.equal(checkedEngine(r,'range-pw',at,meta),r);
 for(const bad of [{...e,range_id:null},{...e,parent_cycle_id:null},{...e,promoted:{...promoted,range_id:'other'}},{...e,promoted:{...promoted,role:'Strong Low',provenance:'external_strong_bullish'}}])
  assert.throws(()=>checkedEngine({...r,events:[bad]},'range-pw',at,meta));
 assert.throws(()=>checkedEngine({...r,range_version:2},'range-pw',at,meta));
});
