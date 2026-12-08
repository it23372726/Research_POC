import test from 'node:test';
import assert from 'node:assert/strict';
import {checkedEngine,isHierarchyEngine,isExternalEngine} from '../src/replay.ts';
const meta={canonical_fingerprint:'c',derived_fingerprint:'d',quality_fingerprint:'q'};
const w=14400000,at=4*w;
const ranked={timeframe:'4h',kind:'pivot',role:'candidate',side:1,label:'4H ITH',origin_ms:0,
 source_minute_ms:60000,available_at_ms:2*w,price_units:'100',provenance:'external_raw',end_ms:null,
 hierarchy_rank:2,hierarchy_role:'ranked',hierarchy_segment:1,evidence_at_ms:2*w,bridge:false,left_anchor_ms:null,right_anchor_ms:60000};
const selected={...ranked,label:'4H H · ITH',hierarchy_role:'selected',available_at_ms:3*w};
const result={...meta,available:true,in_range:true,diagnostic_only:false,engine_id:'hierarchy-pw-it',
 external_version:1,reference_parity_verified:false,research_accepted:false,start_ms:0,end_ms:5*w,
 run_fingerprint:'b'.repeat(64),as_of_ms:at,events:[],external_swings:[ranked,selected],
 selection_only:true,hierarchy_rank:2,hierarchy_method:'previous_wick',
 snapshot:{at_ms:at,decision_state:'awaiting selection',context_state:'Intermediate hierarchy',levels:[],diagnostics:[]}};
test('hierarchy modes are separately identified and selection only',()=>{
 assert.equal(isHierarchyEngine('hierarchy-pw-it'),true);
 assert.equal(isExternalEngine('hierarchy-pw-it'),true);
 assert.equal(checkedEngine(result,'hierarchy-pw-it',at,meta),result);
 assert.throws(()=>checkedEngine(result,'hierarchy-geometric-it',at,meta));
 for(const r of [{...result,hierarchy_rank:3},{...result,selection_only:false},{...result,events:[{}]},
  {...result,snapshot:{...result.snapshot,levels:[{}]}}])assert.throws(()=>checkedEngine(r,'hierarchy-pw-it',at,meta));
});
test('rank and selection availability remain distinct',()=>{
 for(const s of [{...selected,available_at_ms:at+w},{...selected,evidence_at_ms:at+w},
  {...ranked,evidence_at_ms:w},{...selected,hierarchy_segment:0},
  {...selected,hierarchy_rank:1},{...selected,bridge:true,hierarchy_rank:1,left_anchor_ms:0,right_anchor_ms:0}])
   assert.throws(()=>checkedEngine({...result,external_swings:[s]},'hierarchy-pw-it',at,meta));
});

test('actual intervening extreme may be unranked but only with bridge provenance',()=>{
 const bridge={...selected,side:-1,hierarchy_rank:0,bridge:true,left_anchor_ms:0,right_anchor_ms:w, label:'4H HL'};
 assert.equal(checkedEngine({...result,external_swings:[bridge]},'hierarchy-pw-it',at,meta).external_swings.length,1);
 assert.throws(()=>checkedEngine({...result,external_swings:[{...bridge,bridge:false}]},'hierarchy-pw-it',at,meta));
});
test('external hierarchy and selection-only identities remain separate',()=>{
 const id='hierarchy-external-pw-it';
 const external={...result,engine_id:id,selection_only:false};
 assert.equal(checkedEngine(external,id,at,meta),external);
 assert.throws(()=>checkedEngine({...external,selection_only:true},id,at,meta));
});
