import type { Interval } from './model';

export type DrawingKind = 'horizontal' | 'trend' | 'rectangle';
export type Anchor = {timeMs: number; priceUnits: string};
export type Drawing = {id: string; kind: DrawingKind; interval: Interval; createdAt: number;
  anchors: Anchor[]; label: string; hidden: boolean};
export const MAX_DRAWINGS = 200;
const validIntervals = ['1m','5m','15m','30m','1h','2h','4h','1d','1w'];
const kinds = ['horizontal','trend','rectangle'];

function validTime(value: unknown): value is number {
  return typeof value === 'number' && Number.isSafeInteger(value) && value >= 0;
}
export function validAnchor(value: unknown): value is Anchor {
  if (!value || typeof value !== 'object') return false;
  const a = value as Anchor;
  return validTime(a.timeMs) && typeof a.priceUnits === 'string' && /^[1-9]\d{0,15}$/.test(a.priceUnits)
    && Number.isSafeInteger(Number(a.priceUnits));
}
export function makeDrawing(id: string, kind: DrawingKind, interval: Interval,
                            createdAt: number, anchors: Anchor[]): Drawing {
  if (typeof id !== 'string' || !/^[a-zA-Z0-9-]{1,80}$/.test(id) || !kinds.includes(kind) || !validIntervals.includes(interval) ||
      !validTime(createdAt) || anchors.length !== (kind === 'horizontal' ? 1 : 2) ||
      !anchors.every(a => validAnchor(a) && a.timeMs < createdAt) ||
      (anchors.length === 2 && anchors[0].timeMs === anchors[1].timeMs)) throw Error('Invalid drawing anchors');
  return {id, kind, interval, createdAt, anchors: anchors.map(a=>({...a})),
    label: kind === 'horizontal' ? 'Horizontal level' : kind === 'trend' ? 'Trendline' : 'Rectangle', hidden: false};
}
export function readDrawings(raw: string | null): Drawing[] {
  if (!raw) return [];
  const value: unknown = JSON.parse(raw);
  if (!Array.isArray(value) || value.length > MAX_DRAWINGS) throw Error('Invalid stored drawings');
  const ids = new Set<string>();
  return value.map(d => {
    if (!d || typeof d !== 'object' || !Array.isArray(d.anchors) || typeof d.label !== 'string' ||
        d.label.length > 80 || typeof d.hidden !== 'boolean' || ids.has(d.id)) throw Error('Invalid stored drawing');
    const result = makeDrawing(d.id, d.kind, d.interval, d.createdAt, d.anchors);
    ids.add(d.id);
    return {...result, label: d.label, hidden: d.hidden};
  });
}
export function visibleDrawings(drawings: Drawing[], interval: Interval, cutoff: number): Drawing[] {
  return drawings.filter(d => !d.hidden && d.interval === interval && d.createdAt <= cutoff &&
    d.anchors.every(a => a.timeMs < cutoff));
}
export function priceUnits(price: number, scale: number): string | null {
  if (!Number.isInteger(scale) || scale < 0 || scale > 8) return null;
  const units = Math.round(price * 10 ** scale);
  return Number.isSafeInteger(units) && units > 0 ? String(units) : null;
}
