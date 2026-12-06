import test from 'node:test';
import assert from 'node:assert/strict';
import {bucketStart,checkedDeveloping,checkedEngine} from '../src/replay.ts';
const meta={canonical_fingerprint:'p',derived_fingerprint:'d',aggregation_version:2,quality_fingerprint:'q'};
const row={open_time_ms:0,close_time_ms:899999,available_at_ms:900000,is_closed:false,is_complete:false,
  first_input_ms:0,last_input_ms:60000,high_source_ms:0,low_source_ms:60000,expected_count:15,observed_count:2,
  open_price_units:'100',high_price_units:'120',low_price_units:'90',close_price_units:'100',
  base_volume_units:'10',quote_volume_units:'20',trade_count:'3',taker_buy_base_units:'1',taker_buy_quote_units:'2'};
const partial={row,observed_through_ms:120000,elapsed_expected_count:2,prefix_complete:true,
  annotation:{open_time_ms:0,source_quality:'not_flagged',has_trades:true}};
const response={...meta,interval:'15m',as_of_ms:120000,developing:partial};
test('weekly bucket UTC Monday and minute-grid projection',()=>{
  assert.equal(bucketStart(Date.parse('2024-05-01T00:00Z'),'1w'),Date.parse('2024-04-29T00:00Z'));
  assert.equal(bucketStart(899999,'15m'),0);
});
test('developing observation cannot be a completed candle or leak future minutes',()=>{
  assert.equal(checkedDeveloping(response,'15m',120000,meta),partial);
  assert.throws(()=>checkedDeveloping({...response,developing:{...partial,observed_through_ms:180000}},'15m',120000,meta));
  assert.throws(()=>checkedDeveloping({...response,developing:{...partial,row:{...row,is_closed:true}}},'15m',120000,meta));
});
test('developing absence is explicit and identity-bound',()=>{
  assert.equal(checkedDeveloping({...response,developing:null},'15m',120000,meta),null);
  assert.throws(()=>checkedDeveloping({...response,canonical_fingerprint:'wrong'},'15m',120000,meta));
});
const event={origin_ms:0,qualified_at_ms:900000,confirmed_at_ms:1800000,level_price_units:'101',
  timeframe:'15m',kind:'diagnostic_close_above',direction:'above'};
const engine={...meta,available:true,in_range:true,diagnostic_only:true,engine_id:'diagnostic-range',
  start_ms:0,end_ms:3600000,as_of_ms:1800000,snapshot:null,events:[event]};
test('diagnostic events become visible at confirmation, never before',()=>{
  assert.equal(checkedEngine(engine,'diagnostic-range',1800000,meta),engine);
  assert.throws(()=>checkedEngine({...engine,as_of_ms:1799999},'diagnostic-range',1799999,meta));
});
test('future snapshot and mismatched engine identities rejected',()=>{
  assert.throws(()=>checkedEngine({...engine,snapshot:{at_ms:1800001,levels:[]}},'diagnostic-range',1800000,meta));
  assert.throws(()=>checkedEngine({...engine,derived_fingerprint:'other'},'diagnostic-range',1800000,meta));
});

test('reference candidate is explicit, 15m-only and not certified',()=>{
  const e={...event,kind:'BOS',source_minute_ms:60000,trigger_open_ms:900000,
    promoted:{origin_ms:0,price_units:'90',qualified_at_ms:1800000,provenance:'bos_strong'}};
  const ref={...engine,engine_id:'reference15-candidate',diagnostic_only:false,
    reference_parity_verified:false,research_accepted:false,tick_units:10,events:[e]};
  assert.equal(checkedEngine(ref,'reference15-candidate',1800000,meta),ref);
  assert.throws(()=>checkedEngine({...ref,reference_parity_verified:true},'reference15-candidate',1800000,meta));
  assert.throws(()=>checkedEngine({...ref,events:[{...e,timeframe:'4h'}]},'reference15-candidate',1800000,meta));
  assert.throws(()=>checkedEngine({...ref,events:[{...e,promoted:null}]},'reference15-candidate',1800000,meta));
});
