import test from 'node:test';
import assert from 'node:assert/strict';
import {readAppearance,palette,replayStart,priceChange} from '../src/workspaceUi.ts';
test('appearance preferences tolerate invalid storage and retain supported values',()=>{
  assert.deepEqual(readAppearance('broken'),{theme:'dark',grid:true});
  assert.deepEqual(readAppearance('{"theme":"light","grid":false}'),{theme:'light',grid:false});
  assert.deepEqual(readAppearance('{"theme":"other","grid":0}'),{theme:'dark',grid:true});
  assert.notEqual(palette('light').background,palette('dark').background);
});
test('selecting replay bar hides selected bar at its open boundary',()=>{
  const rows=[{open_time_ms:900000,available_at_ms:1800000,is_closed:true},
              {open_time_ms:1800000,available_at_ms:2700000,is_closed:true}];
  assert.equal(replayStart(rows,1800000,0,2700000),1800000);
  assert.equal(replayStart(rows,900000,0,2700000),900000);
});
test('replay selection cannot use developing future missing or precoverage bars',()=>{
  const rows=[{open_time_ms:0,available_at_ms:900000,is_closed:true},
    {open_time_ms:900000,available_at_ms:1800000,is_closed:false},
    {open_time_ms:1800000,available_at_ms:2700000,is_closed:true}];
  assert.equal(replayStart(rows,0,1,2700000),null);
  assert.equal(replayStart(rows,900000,0,2700000),null);
  assert.equal(replayStart(rows,1800000,0,2000000),null);
  assert.equal(replayStart(rows,450000,0,2700000),null);
});
test('OHLC open-to-close display change uses exact integer units',()=>{
  assert.deepEqual(priceChange('10000','10125'),{units:'125',positive:true,percent:'1.25'});
  assert.deepEqual(priceChange('10000','9875'),{units:'125',positive:false,percent:'1.25'});
  assert.deepEqual(priceChange('9007199254740993','9007199254740994'),{units:'1',positive:true,percent:'0.00'});
});
