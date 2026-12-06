import test from 'node:test';
import assert from 'node:assert/strict';
import {makeDrawing, readDrawings, visibleDrawings, priceUnits, validAnchor, MAX_DRAWINGS} from '../src/drawings.ts';
const a={timeMs:100,priceUnits:'5836890'};
const b={timeMs:200,priceUnits:'5900000'};
const make=(kind='trend', anchors=[a,b])=>makeDrawing('id-1',kind,'15m',300,anchors);
test('drawing retains exact integer price anchors and does not alias input',()=>{
  const d=make(); assert.deepEqual(d.anchors,[a,b]); assert.notEqual(d.anchors[0],a);
  assert.equal(d.label,'Trendline'); assert.equal(d.hidden,false);
});
test('drawing replay creation cutoff and interval are enforced',()=>{
  const d=make(); assert.deepEqual(visibleDrawings([d],'15m',299),[]);
  assert.deepEqual(visibleDrawings([d],'15m',300),[d]);
  assert.deepEqual(visibleDrawings([d],'4h',300),[]);
  assert.deepEqual(visibleDrawings([{...d,hidden:true}],'15m',300),[]);
});
test('invalid, future and duplicate-time anchors rejected',()=>{
  assert.throws(()=>make('trend',[a,a]));
  assert.throws(()=>make('rectangle',[a,{...b,timeMs:300}]));
  assert.throws(()=>make('horizontal',[a,b]));
  assert.throws(()=>make('trend',[a,{...b,priceUnits:'0'}]));
  assert.equal(validAnchor({...a,priceUnits:'9007199254740992'}),false);
});
test('storage roundtrip preserves labels and visibility',()=>{
  const d={...make(),label:'Manual test',hidden:true};
  assert.deepEqual(readDrawings(JSON.stringify([d])),[d]);
  assert.deepEqual(readDrawings(null),[]);
});
test('malformed or duplicate drawing storage fails closed',()=>{
  assert.throws(()=>readDrawings('bad'));
  assert.throws(()=>readDrawings(JSON.stringify([make(),make()])));
  assert.throws(()=>readDrawings(JSON.stringify(Array(MAX_DRAWINGS+1).fill(make()))));
});
test('price coordinate conversion rounds to exact safe units',()=>{
  assert.equal(priceUnits(58368.90,2),'5836890');
  assert.equal(priceUnits(1.239,2),'124');
  assert.equal(priceUnits(Infinity,2),null);
  assert.equal(priceUnits(-1,2),null);
  assert.equal(priceUnits(1e20,2),null);
});
