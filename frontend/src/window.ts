import type { Page, Position } from './model';

export type CandleWindow = {page: Page; earlier: boolean; later: boolean};
export type Direction = 'forward' | 'backward';
export type Range = {from: number; to: number};
export const windowLimit = 4500;

export function startWindow(page: Page, pos: Position): CandleWindow {
  return {page, earlier: pos.direction === 'backward' ? page.has_more : pos.cursor !== null,
    later: pos.direction === 'forward' ? page.has_more : pos.cursor !== null};
}

export function extendWindow(current: CandleWindow, next: Page, direction: Direction): CandleWindow {
  const old = current.page;
  if (old.interval !== next.interval || old.as_of_ms !== next.as_of_ms ||
      old.dataset_fingerprint !== next.dataset_fingerprint || old.aggregation_version !== next.aggregation_version ||
      old.inspection_metadata.quality_fingerprint !== next.inspection_metadata.quality_fingerprint ||
      old.inspection_metadata.status !== next.inspection_metadata.status) throw Error('Historical window identity mismatch');
  const earlier = direction === 'backward';
  if (!next.rows.length) return {...current, [earlier ? 'earlier' : 'later']: false};
  if (old.rows.length && (earlier
      ? next.rows.at(-1)!.open_time_ms >= old.rows[0].open_time_ms
      : next.rows[0].open_time_ms <= old.rows.at(-1)!.open_time_ms)) throw Error('Historical pages overlap');
  const pages = earlier ? [next, old] : [old, next];
  const rows = pages.flatMap(p => p.rows);
  const annotations = pages.flatMap(p => p.inspection_metadata.annotations);
  const trimmed = rows.length > windowLimit;
  const from = earlier ? 0 : Math.max(0, rows.length - windowLimit);
  const to = from + windowLimit;
  return {page: {...old, rows: rows.slice(from, to),
    partitions_read: next.partitions_read,
    inspection_metadata: {...old.inspection_metadata, annotations: annotations.slice(from, to)}},
    earlier: earlier ? next.has_more : current.earlier || trimmed,
    later: earlier ? current.later || trimmed : next.has_more};
}

export function initialRange(count: number, visible: number): Range {
  return {from: Math.max(0, count-visible), to: count + 4};
}

export function preserveRange(oldTimes: number[], newTimes: number[], range: Range | null,
                              visible: number): Range {
  if (!range || !oldTimes.length || !newTimes.length) return initialRange(newTimes.length, visible);
  const indices = new Map(newTimes.map((t, i) => [t, i]));
  const index = Math.min(oldTimes.length-1, Math.max(0, Math.floor(range.from)));
  // Preserve a common visible anchor rather than relying on unchanged logical indices.
  const end = Math.min(oldTimes.length-1, Math.max(index, Math.ceil(range.to)));
  for (let i = index; i <= end; i++) {
    const next = indices.get(oldTimes[i]);
    if (next !== undefined) {
      const shift = next-i;
      return {from: range.from+shift, to: range.to+shift};
    }
  }
  return initialRange(newTimes.length, visible);
}

export type Preferences = {volume: boolean; inspector: boolean; visible: number; speed: number};
export const defaultPreferences: Preferences = {volume: true, inspector: true, visible: 140, speed: 1};
export function readPreferences(raw: string | null): Preferences {
  try {
    const p = JSON.parse(raw ?? '{}');
    return {volume: typeof p.volume === 'boolean' ? p.volume : true,
      inspector: typeof p.inspector === 'boolean' ? p.inspector : true,
      visible: [80,140,250].includes(p.visible) ? p.visible : 140,
      speed: [1,2,4].includes(p.speed) ? p.speed : 1};
  } catch { return {...defaultPreferences}; }
}
