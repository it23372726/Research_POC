import test from 'node:test';
import assert from 'node:assert/strict';
import {startWindow, extendWindow, preserveRange, initialRange, readPreferences, windowLimit} from '../src/window.ts';

function page(start, count, more=true) {
  const times = Array.from({length:count}, (_,i)=>start+i);
  return {interval:'15m',as_of_ms:9000000,dataset_fingerprint:'child',aggregation_version:2,
    rows:times.map(open_time_ms=>({open_time_ms})),has_more:more,partitions_read:1,
    inspection_metadata:{quality_fingerprint:'quality',status:'pending_source_review',
      annotations:times.map(open_time_ms=>({open_time_ms,source_quality:'not_flagged'}))}};
}
const latest={direction:'backward',cursor:null};
test('latest window has only earlier history',()=>{
  const w=startWindow(page(1500,1500),latest);
  assert.equal(w.earlier,true);assert.equal(w.later,false);
});
test('prepend retains ordered matching annotations',()=>{
  const w=extendWindow(startWindow(page(1500,1500),latest),page(0,1500,false),'backward');
  assert.equal(w.page.rows.length,3000);assert.equal(w.earlier,false);
  assert.deepEqual(w.page.rows.map(r=>r.open_time_ms),w.page.inspection_metadata.annotations.map(r=>r.open_time_ms));
});
test('rolling limit trims opposite side and permits reload',()=>{
  let w=startWindow(page(4500,1500),latest);
  for(const start of [3000,1500,0])w=extendWindow(w,page(start,1500,start!==0),'backward');
  assert.equal(w.page.rows.length,windowLimit);assert.equal(w.page.rows.at(-1).open_time_ms,4499);
  assert.equal(w.later,true);assert.equal(w.earlier,false);
  w=extendWindow(w,page(4500,1500,false),'forward');
  assert.equal(w.page.rows[0].open_time_ms,1500);assert.equal(w.earlier,true);assert.equal(w.later,false);
});
test('overlapping and wrong-cutoff pages fail closed',()=>{
  const w=startWindow(page(10,10),latest);
  assert.throws(()=>extendWindow(w,page(0,11),'backward'),/overlap/);
  assert.throws(()=>extendWindow(w,{...page(0,10),as_of_ms:0},'backward'),/identity/);
});
test('empty page closes only requested edge',()=>{
  const w=extendWindow(startWindow(page(10,10),latest),page(0,0,false),'backward');
  assert.equal(w.earlier,false);assert.equal(w.page.rows.length,10);
});
test('prepend and trim preserve visible time anchor',()=>{
  assert.deepEqual(preserveRange([2,3,4,5],[0,1,2,3,4,5],{from:.5,to:2.5},140),{from:2.5,to:4.5});
  assert.deepEqual(preserveRange([0,1,2,3],[1,2,3,4],{from:1,to:3},140),{from:0,to:2});
  assert.deepEqual(preserveRange([0,1],[2,3],{from:0,to:1},140),initialRange(2,140));
});
test('malformed preferences recover safely',()=>{
  assert.deepEqual(readPreferences('bad'),{volume:true,inspector:true,visible:140,speed:1});
  assert.deepEqual(readPreferences('{"volume":false,"inspector":false,"visible":80,"speed":4}'),
    {volume:false,inspector:false,visible:80,speed:4});
  assert.equal(readPreferences('{"visible":9000,"speed":0}').visible,140);
});
