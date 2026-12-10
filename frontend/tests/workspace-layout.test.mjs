import test from 'node:test';
import assert from 'node:assert/strict';
import {intervalGroups,favoriteIntervals,engineGroups,engineLabel,intervalLabel,formatReplayStep} from '../src/workspaceLayout.ts';
test('grouped timeframe menu retains every supported interval exactly once',()=>{
 const values=intervalGroups.flatMap(g=>g.items);
 assert.deepEqual(values,['1m','5m','15m','30m','1h','2h','4h','1d','1w']);
 assert.ok(favoriteIntervals.every(t=>values.includes(t)));
 assert.equal(intervalLabel('1d'),'1D');
 assert.equal(intervalLabel('15m'),'15m');
});
test('normal selector shows only retained baselines and range-owned modes',()=>{
 const values=engineGroups.flatMap(g=>g.items.map(i=>i.value));
 assert.deepEqual(values,['range-pw','range-minute-pw','external-pw','external-minute-pw','reference15-primary4','reference15-pine','off']);
 assert.notEqual(engineLabel('reference15-primary4'),engineLabel('reference15-pine'));
 assert.equal(engineLabel('range-pw'),'Range-owned · PW');
});
test('replay step labels retain the original allowed clock increments',()=>{
 assert.deepEqual([1,15,240].map(formatReplayStep),['1m','15m','4h']);
});
