import test from 'node:test';
import assert from 'node:assert/strict';
import {checkVisuals,visibleDrawings} from '../src/referenceVisuals.ts';
const line={kind:'line',role:'weak',side:1,label:'4H Weak High',origin_ms:0,available_at_ms:900000,
 price_units:'1200',provenance:'qualified_pullback_weak',end_ms:1800000,active:true};
const p={kind:'pivot',role:'strong',side:-1,label:'4H L Strong',origin_ms:900000,available_at_ms:1800000,
 price_units:'900',provenance:'bos_strong',end_ms:null};
const v={lines:[line],pivots:[p],candidate:null,dashboard:null};
test('visual availability rejects future labels and retirement endpoints',()=>{
 checkVisuals(v,1800000,1800000);
 assert.throws(()=>checkVisuals(v,1799999,900000));
 assert.throws(()=>checkVisuals({...v,lines:[{...line,end_ms:1800001}]},1800000,1800000));
});
test('display start clips lines and hides older source labels without mutating output',()=>{
 const a=visibleDrawings(v,{start:1200000,weakStrong:true,swings:true,candidates:true});
 assert.equal(a.length,1);
 assert.equal(a[0].origin_ms,1200000);
 assert.equal(v.lines[0].origin_ms,0);
 assert.equal(visibleDrawings(v,{start:0,weakStrong:false,swings:false,candidates:false}).length,0);
});
