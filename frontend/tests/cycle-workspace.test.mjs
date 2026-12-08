import test from 'node:test';
import assert from 'node:assert/strict';
import {checkedEngine,isCycleEngine,isExternalEngine} from '../src/replay.ts';
const w=14400000,at=3*w,meta={canonical_fingerprint:'c',derived_fingerprint:'d',quality_fingerprint:'q'};
function event(scope,id,parent=null){
 const strong={level_id:scope+':s',timeframe:'4h',role:'Strong Low',price_units:'90',origin_ms:w,source_minute_ms:w+60000,
 qualified_at_ms:at,provenance:'external_strong_bullish',cycle_scope:scope,cycle_id:id,parent_cycle_id:parent};
 return {event_id:id,kind:'BOS',timeframe:'4h',direction:'above',level_price_units:'100',origin_ms:0,source_minute_ms:60000,
 qualified_at_ms:w,confirmed_at_ms:at,trigger_open_ms:2*w,reason:'Nested',provenance:'external_swing',promoted:strong,
 cycle_scope:scope,closed_cycle_id:scope+'-old',next_cycle_id:id,parent_cycle_id:parent,transition_reclaim:false};
}
const outer=event('external','e'),inner=event('internal','i','external-old');
const r={...meta,available:true,in_range:true,diagnostic_only:false,engine_id:'cycle-pw',external_version:1,cycle_version:1,
 reference_parity_verified:false,research_accepted:false,start_ms:0,end_ms:4*w,run_fingerprint:'a'.repeat(64),as_of_ms:at,
 events:[outer,inner],external_swings:[],snapshot:{at_ms:at,decision_state:'unresolved',context_state:'external | internal',levels:[outer.promoted,inner.promoted],diagnostics:[]}};
test('concurrent parent and child events at a single close remain distinct',()=>{
 assert.equal(isCycleEngine('cycle-pw'),true);assert.equal(isExternalEngine('cycle-pw'),true);
 assert.equal(checkedEngine(r,'cycle-pw',at,meta),r);
 assert.throws(()=>checkedEngine({...r,events:[outer,outer]},'cycle-pw',at,meta));
});
test('cycle ownership, provenance, and no future evidence',()=>{
 for(const e of [{...inner,cycle_scope:'external'},{...inner,parent_cycle_id:undefined},
  {...inner,next_cycle_id:'wrong'},{...inner,qualified_at_ms:at},{...inner,transition_reclaim:true},
  {...inner,promoted:{...inner.promoted,cycle_id:'wrong'}}])
  assert.throws(()=>checkedEngine({...r,events:[outer,e]},'cycle-pw',at,meta));
 assert.throws(()=>checkedEngine({...r,cycle_version:2},'cycle-pw',at,meta));
});
