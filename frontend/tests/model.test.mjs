import test from 'node:test';
import assert from 'node:assert/strict';
import {formatUnits, parseUtc, stepReplay, queryPath, checkedPage} from '../src/model.ts';

const meta = {first_ms: 0, cutoff_ms: 3600000, canonical_fingerprint: 'parent', derived_fingerprint: 'child',
  aggregation_version: 2, status: 'pending_source_review', quality_fingerprint: 'quality'};
const row = {open_time_ms: 0, close_time_ms: 899999, available_at_ms: 900000, is_closed: true,
  open_price_units: '100', high_price_units: '120', low_price_units: '90', close_price_units: '110',
  base_volume_units: '1', quote_volume_units: '9007199254740993', trade_count: '1',
  taker_buy_base_units: '1', taker_buy_quote_units: '1'};
const page = {interval:'15m', as_of_ms:900000, dataset_fingerprint:'child', aggregation_version:2, rows:[row],
  inspection_metadata:{status:meta.status, quality_fingerprint:'quality', retrospective_not_model_features:true,
    annotations:[{open_time_ms:0}]}};

test('exact quantity display preserves integers beyond JS precision', () => {
  assert.equal(formatUnits('9007199254740993', 5), '90071992547.40993');
  assert.equal(formatUnits('1', 2), '0.01');
  assert.throws(() => formatUnits('1.5', 2));
});
test('UTC input is not local time and rejects calendar rollover', () => {
  assert.equal(parseUtc('2024-05-01T00:00'), 1714521600000);
  assert.throws(() => parseUtc('2024-02-30T00:00'));
});
test('replay steps on 15m UTC grid independent of display timeframe', () => {
  assert.equal(stepReplay(899999, 1, meta), 900000);
  assert.equal(stepReplay(900000, -1, meta), 0);
  assert.equal(stepReplay(meta.cutoff_ms, 1, meta), meta.cutoff_ms);
});
test('query pins cutoff and exclusive cursor', () => {
  const q = new URL(queryPath('4h', 1800000, {direction:'backward',cursor:900000}), 'http://localhost');
  assert.equal(q.searchParams.get('as_of_ms'), '1800000');
  assert.equal(q.searchParams.get('cursor_ms'), '900000');
  assert.equal(q.searchParams.get('limit'), '1500');
});
test('page accepted at exact close boundary; future rows rejected', () => {
  assert.equal(checkedPage(page, '15m', 900000, meta), page);
  assert.throws(() => checkedPage({...page,as_of_ms:899999}, '15m', 899999, meta), /Ineligible/);
});
test('stale identity, open candle, unordered or misaligned annotations rejected', () => {
  assert.throws(() => checkedPage({...page,dataset_fingerprint:'other'}, '15m', 900000, meta), /identity/);
  assert.throws(() => checkedPage({...page,rows:[{...row,is_closed:false}]}, '15m', 900000, meta), /Ineligible/);
  assert.throws(() => checkedPage({...page,inspection_metadata:{...page.inspection_metadata,annotations:[{open_time_ms:1}]}}, '15m', 900000, meta), /Ineligible/);
});
