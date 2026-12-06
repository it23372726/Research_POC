import test from 'node:test';
import assert from 'node:assert/strict';
import {checkedEngine} from '../src/replay.ts';
const meta={canonical_fingerprint:'p',derived_fingerprint:'d',quality_fingerprint:'q'};
const r={...meta,available:true,in_range:true,diagnostic_only:false,reference_parity_verified:false,
  research_accepted:false,tick_units:10,engine_id:'reference15-history',initialization_profile:'research_full_candidate',
  as_of_ms:900000,start_ms:0,end_ms:1800000,snapshot:null,events:[]};
test('full history identity and initialization profile required',()=>{
  assert.equal(checkedEngine(r,'reference15-history',900000,meta),r);
  assert.throws(()=>checkedEngine({...r,initialization_profile:'unknown'},'reference15-history',900000,meta));
  assert.throws(()=>checkedEngine({...r,research_accepted:true},'reference15-history',900000,meta));
});
