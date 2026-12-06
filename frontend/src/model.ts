export const intervals = ['1m', '5m', '15m', '30m', '1h', '2h', '4h', '1d', '1w'] as const;
export type Interval = typeof intervals[number];
export type Metadata = {
  symbol: string; market: string; timezone: string; first_ms: number; cutoff_ms: number;
  canonical_fingerprint: string; derived_fingerprint: string; aggregation_version: number;
  status: string; quality_fingerprint: string | null; research_accepted: boolean;
  price_scale: number; base_volume_scale: number; quote_volume_scale: number;
};
export type Candle = {
  open_time_ms: number; close_time_ms: number; available_at_ms: number;
  open_price_units: string; high_price_units: string; low_price_units: string; close_price_units: string;
  base_volume_units: string; quote_volume_units: string; trade_count: string;
  taker_buy_base_units: string; taker_buy_quote_units: string;
  first_input_ms: number; last_input_ms: number; high_source_ms: number; low_source_ms: number;
  observed_count: number; expected_count: number; is_closed: boolean; is_complete: boolean;
};
export type Quality = 'not_flagged' | 'source_disagreement' | 'unverified_source_window';
export type Annotation = {open_time_ms: number; source_quality: Quality; has_trades: boolean};
export type Page = {
  interval: Interval; dataset_fingerprint: string; aggregation_version: number | null;
  as_of_ms: number; rows: Candle[]; has_more: boolean; next_cursor_ms: number | null;
  partitions_read: number;
  inspection_metadata: {status: string; quality_fingerprint: string | null;
    retrospective_not_model_features: boolean; annotations: Annotation[]};
};
export type Position = {direction: 'forward' | 'backward'; cursor: number | null};
export const latest: Position = {direction: 'backward', cursor: null};
export const pageLimit = 1500;

export function formatUnits(value: string, places: number): string {
  if (!/^\d+$/.test(value) || !Number.isInteger(places) || places < 0 || places > 18) throw Error('Invalid exact quantity');
  const digits = BigInt(value).toString().padStart(places + 1, '0');
  return places ? `${digits.slice(0, -places)}.${digits.slice(-places)}` : digits;
}
export function utc(ms: number): string {
  return new Date(ms).toISOString().replace('T', ' ').replace('.000Z', 'Z');
}
export function inputUtc(ms: number): string { return new Date(ms).toISOString().slice(0, 16); }
export function parseUtc(text: string): number {
  if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/.test(text)) throw Error('Use a UTC date and time.');
  const ms = Date.parse(text + ':00Z');
  if (!Number.isSafeInteger(ms) || inputUtc(ms) !== text) throw Error('Invalid UTC date.');
  return ms;
}
export function stepReplay(cutoff: number, direction: -1 | 1, meta: Metadata, minutes: 1 | 15 | 240 = 15): number {
  const width = minutes * 60000;
  const next = direction === 1 ? (Math.floor(cutoff / width) + 1) * width : (Math.ceil(cutoff / width) - 1) * width;
  return Math.max(meta.first_ms, Math.min(meta.cutoff_ms, next));
}
export function queryPath(tf: Interval, cutoff: number, pos: Position): string {
  const params = new URLSearchParams({interval: tf, start_ms: '0', end_ms: String(Math.max(1, cutoff)),
    as_of_ms: String(cutoff), direction: pos.direction, limit: String(pageLimit), include_incomplete: 'true'});
  if (pos.cursor !== null) params.set('cursor_ms', String(pos.cursor));
  return '/api/candles?' + params;
}
export function checkedPage(value: unknown, tf: Interval, cutoff: number, meta: Metadata): Page {
  const p = value as Page;
  if (!p || p.interval !== tf || p.as_of_ms !== cutoff || p.dataset_fingerprint !==
      (tf === '1m' ? meta.canonical_fingerprint : meta.derived_fingerprint) ||
      p.aggregation_version !== (tf === '1m' ? null : meta.aggregation_version) ||
      !Array.isArray(p.rows) || p.rows.length > pageLimit ||
      p.inspection_metadata?.quality_fingerprint !== meta.quality_fingerprint ||
      p.inspection_metadata?.status !== meta.status || !p.inspection_metadata?.retrospective_not_model_features ||
      p.inspection_metadata.annotations?.length !== p.rows.length) throw Error('Dataset response identity mismatch');
  let previous = -1;
  p.rows.forEach((r, i) => {
    if (!Number.isSafeInteger(r.open_time_ms) || !Number.isSafeInteger(r.available_at_ms) ||
        r.open_time_ms <= previous || r.open_time_ms < 0 || r.available_at_ms <= r.open_time_ms ||
        r.available_at_ms > cutoff || r.close_time_ms !== r.available_at_ms - 1 || r.is_closed !== true ||
        p.inspection_metadata.annotations[i].open_time_ms !== r.open_time_ms) throw Error('Ineligible or unordered candle');
    previous = r.open_time_ms;
    for (const n of [r.open_price_units, r.high_price_units, r.low_price_units, r.close_price_units,
      r.base_volume_units, r.quote_volume_units, r.trade_count, r.taker_buy_base_units, r.taker_buy_quote_units]) {
      if (typeof n !== 'string' || !/^\d+$/.test(n)) throw Error('Invalid exact quantity in candle');
    }
  });
  return p;
}
