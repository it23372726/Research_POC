import test from 'node:test';
import assert from 'node:assert/strict';
import {eligibleFrame,frameReady,advanceWindow,seriesPlan,nearLatest,sameRange,inspectorWidth} from '../src/replayFrame.ts';
import {placeLabel} from '../src/overlayLayout.ts';
const latest={direction:'backward',cursor:null};
function page(start,count,cutoff,more=true){
  const times=Array.from({length:count},(_,i)=>start+i);
  return {interval:'15m',dataset_fingerprint:'data',aggregation_version:2,as_of_ms:cutoff,
    rows:times.map(open_time_ms=>({open_time_ms,is_closed:true,available_at_ms:open_time_ms+1})),
    has_more:more,partitions_read:1,inspection_metadata:{quality_fingerprint:'quality',status:'pending',
      annotations:times.map(open_time_ms=>({open_time_ms,source_quality:'not_flagged'}))}};
}
function win(p,later=false){return {page:p,earlier:p.has_more,later};}
function times(w){return w.page.rows.map(r=>r.open_time_ms);}
test('only a validated frame at or before requested time can remain displayed',()=>{
  const old={key:'a',scope:'same',cutoff:10,generation:0,window:win(page(0,10,10)),partial:null,engine:null};
  assert.equal(eligibleFrame(old,'same',11),old);
  assert.equal(eligibleFrame(old,'same',9),undefined);
  assert.equal(eligibleFrame(old,'different',11),undefined);
  assert.equal(frameReady(old,'b'),false);
  assert.equal(frameReady(old,'a'),true);
});
test('forward replay extends existing history instead of discarding the expanded window',()=>{
  const w=advanceWindow(win(page(0,6,6,false)),page(2,5,7),latest,12,null);
  assert.deepEqual(times(w),[0,1,2,3,4,5,6]);
  assert.equal(w.page.as_of_ms,7);
  assert.equal(w.earlier,false);
  assert.equal(w.later,false);
  assert.deepEqual(w.page.inspection_metadata.annotations.map(a=>a.open_time_ms),times(w));
});
test('fresh overlap is authoritative and bounded window trims old rows when following',()=>{
  const fresh=page(4,4,8);
  fresh.rows[0].marker='fresh';
  const w=advanceWindow(win(page(0,7,7)),fresh,latest,5,null);
  assert.deepEqual(times(w),[3,4,5,6,7]);
  assert.equal(w.page.rows[1].marker,'fresh');
  assert.equal(w.earlier,true);
  assert.equal(w.later,false);
});
test('panned viewport is retained when rolling window would evict its anchor',()=>{
  const w=advanceWindow(win(page(0,6,6,false)),page(3,5,8),latest,6,1);
  assert.deepEqual(times(w),[0,1,2,3,4,5]);
  assert.equal(w.later,true);
  assert.equal(w.page.as_of_ms,8);
  const next=advanceWindow(w,page(4,5,9),latest,6,1);
  assert.deepEqual(times(next),times(w));
  assert.equal(next.page.as_of_ms,9);
  assert.equal(next.later,true);
});
test('disjoint pages and changed identities are never stitched together',()=>{
  const old=win(page(0,5,5));
  assert.deepEqual(times(advanceWindow(old,page(8,5,13),latest,12,null)),[8,9,10,11,12]);
  const different={...page(2,5,7),dataset_fingerprint:'different'};
  assert.deepEqual(times(advanceWindow(old,different,latest,12,null)),[2,3,4,5,6]);
  const earlier=advanceWindow(old,page(1,3,4),latest,12,null);
  assert.deepEqual(times(earlier),[1,2,3]);
});
test('explicit historical cursor retains expanded history while replay advances',()=>{
  const w=advanceWindow(win(page(0,6,6)),page(2,3,7),{direction:'forward',cursor:1},12,null);
  assert.deepEqual(times(w),[0,1,2,3,4,5]);
  assert.equal(w.page.as_of_ms,7);
  assert.equal(w.later,true);
});
const p=(time,key=String(time))=>({time,key});
test('series plans update only appended or changed tail candles',()=>{
  const old=[p(1),p(2),p(3,'developing')];
  assert.deepEqual(seriesPlan(old,old),{kind:'none'});
  assert.deepEqual(seriesPlan(old,[p(1),p(2),p(3,'closed'),p(4)]),{kind:'tail',from:2});
  assert.deepEqual(seriesPlan(old,[...old,p(4)]),{kind:'tail',from:3});
  assert.deepEqual(seriesPlan(old,[p(1),p(2),p(3,'closed')]),{kind:'tail',from:2});
});
test('rewind prepend trim or non-tail revision require full replacement',()=>{
  const old=[p(1),p(2),p(3)];
  for(const next of [[p(1),p(2)],[p(0),...old],[p(2),p(3),p(4)],[p(1,'changed'),p(2),p(3)]])
    assert.deepEqual(seriesPlan(old,next),{kind:'replace'});
});
test('follow is based on viewport proximity and unchanged ranges need no reset',()=>{
  assert.equal(nearLatest(100,{from:50,to:103}),true);
  assert.equal(nearLatest(100,{from:0,to:50}),false);
  assert.equal(sameRange({from:1,to:10},{from:1.00001,to:10}),true);
  assert.equal(sameRange(null,{from:1,to:10}),false);
});
test('panel sizing remains within usable bounds',()=>{
  assert.equal(inspectorWidth(900),560);
  assert.equal(inspectorWidth(100),240);
  assert.equal(inspectorWidth(500,800),440);
  assert.equal(inspectorWidth(NaN),320);
});
test('labels avoid overlap, clamp to chart and do not occupy impossible space',()=>{
  const a=placeLabel(5,50,70,15,200,100,[]);
  const b=placeLabel(5,50,70,15,200,100,[a]);
  assert.deepEqual(a,{x:5,y:50,w:70,h:15});
  assert.notEqual(b.y,a.y);
  assert.equal(placeLabel(185,30,40,15,200,100,[]).x,158);
  assert.equal(placeLabel(0,0,250,15,200,100,[]),null);
});

test('pruning leaves append headroom without exceeding the rolling limit',()=>{
  const w=advanceWindow(win(page(0,4500,4500)),page(3001,1500,4501),latest,4500,4400);
  assert.equal(w.page.rows.length,3750);
  assert.equal(w.page.rows[0].open_time_ms,751);
  assert.equal(w.page.rows.at(-1).open_time_ms,4500);
  assert.equal(w.later,false);
});
