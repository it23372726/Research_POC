import test from 'node:test';
import assert from 'node:assert/strict';
import {checkedEngine} from '../src/replay.ts';
const meta={canonical_fingerprint:'p',derived_fingerprint:'d',quality_fingerprint:'q'};
const T=28800000;
const level={timeframe:'4h',role:'Strong Low',origin_ms:T-900000,
  source_minute_ms:T-60000,price_units:'900',qualified_at_ms:T,provenance:'bos_strong'};
const e={kind:'BOS',timeframe:'4h',direction:'above',origin_ms:0,source_minute_ms:60000,
  level_price_units:'1200',qualified_at_ms:900000,confirmed_at_ms:T,trigger_open_ms:T-14400000,promoted:level};
const r={...meta,available:true,in_range:true,diagnostic_only:false,reference_parity_verified:false,
  research_accepted:false,tick_units:10,engine_id:'reference15-primary4',initialization_profile:'research_full_candidate',
  primary_mode:'hybrid',start_ms:0,end_ms:T,as_of_ms:T,events:[e],snapshot:{at_ms:T,levels:[level]}};
test('combined 4h BOS may use final 15m wick',()=>{
  assert.equal(checkedEngine(r,'reference15-primary4',T,meta),r);
  assert.throws(()=>checkedEngine({...r,events:[{...e,trigger_open_ms:T-900000}]},'reference15-primary4',T,meta));
  assert.throws(()=>checkedEngine({...r,as_of_ms:T-1},'reference15-primary4',T-1,meta));
});
test('synthetic close seed never impersonates a source minute',()=>{
  const weak={...level,origin_ms:T-14400000,source_minute_ms:null,geometry:'close_seed',provenance:'qualified_pullback_weak'};
  const x={...r,events:[],snapshot:{at_ms:T,levels:[weak]}};
  assert.equal(checkedEngine(x,'reference15-primary4',T,meta),x);
  assert.throws(()=>checkedEngine({...x,snapshot:{at_ms:T,levels:[{...weak,geometry:'observed_wick'}]}},'reference15-primary4',T,meta));
});
