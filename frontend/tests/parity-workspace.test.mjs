import test from 'node:test';
import assert from 'node:assert/strict';
import {checkedEngine,eventLineOrigin} from '../src/replay.ts';
const start=1714521600000;
const cutoff=start+900000;
const meta={canonical_fingerprint:'p',derived_fingerprint:'d',quality_fingerprint:'q'};
const value={...meta,available:true,in_range:true,diagnostic_only:false,reference_parity_verified:false,
 research_accepted:false,tick_units:10,engine_id:'reference15-pine',initialization_profile:'pine_reference',
 primary_mode:'hybrid',start_ms:start,end_ms:cutoff,as_of_ms:cutoff,events:[],snapshot:null};
test('fixed comparison accepts only fixed Pine anchor and profile',()=>{
 assert.equal(checkedEngine(value,'reference15-pine',cutoff,meta),value);
 assert.throws(()=>checkedEngine({...value,start_ms:start-14400000},'reference15-pine',cutoff,meta));
 assert.throws(()=>checkedEngine({...value,initialization_profile:'research_full_candidate'},'reference15-pine',cutoff,meta));
});
test('4h reference event line origin differs from exact wick source',()=>{
 const e={origin_ms:start+900000,timeframe:'4h',kind:'BOS'};
 assert.equal(eventLineOrigin(e),start);
 assert.equal(eventLineOrigin({...e,timeframe:'15m'}),e.origin_ms);
 assert.equal(eventLineOrigin({...e,kind:'diagnostic_close_above'}),e.origin_ms);
});
