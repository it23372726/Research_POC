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
test('engine categories preserve both reference profiles and diagnostic selectors',()=>{
 const values=engineGroups.flatMap(g=>g.items.map(i=>i.value));
 assert.deepEqual(values,['adaptive-smc-v2-fine','adaptive-smc-v2-medium','adaptive-smc-v2-coarse','adaptive-smc-fine','adaptive-smc-medium','adaptive-smc-coarse','adaptive-pw-fine','adaptive-pw-medium','adaptive-pw-coarse','cycle-pw','cycle-minute-pw','hierarchy-external-geometric-it','hierarchy-external-geometric-lt','hierarchy-external-pw-it','hierarchy-external-pw-lt','hierarchy-external-minute-pw-it','hierarchy-external-minute-pw-lt','hierarchy-geometric-it','hierarchy-geometric-lt','hierarchy-pw-it','hierarchy-pw-lt','hierarchy-minute-pw-it','hierarchy-minute-pw-lt','external-pw','external-minute-pw','reference15-primary4','reference15-pine','reference15-history','reference15-candidate','diagnostic-range','diagnostic-close','off']);
 assert.notEqual(engineLabel('reference15-primary4'),engineLabel('reference15-pine'));
 assert.match(engineLabel('diagnostic-close'),/Diagnostic/);
});
test('replay step labels retain the original allowed clock increments',()=>{
 assert.deepEqual([1,15,240].map(formatReplayStep),['1m','15m','4h']);
});
