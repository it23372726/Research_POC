/** Presentation-only helpers. No market or engine calculation. */
import type { Candle } from './model';
export type Theme='dark'|'light';
export type InspectorTab='state'|'candle'|'events'|'data';
export type ChartAppearance={theme:Theme;grid:boolean};
export const defaultAppearance:ChartAppearance={theme:'dark',grid:true};
export function readAppearance(raw:string|null):ChartAppearance{
  try{
    const v=JSON.parse(raw??'{}');
    return {theme:v.theme==='light'?'light':'dark',grid:typeof v.grid==='boolean'?v.grid:true};
  }catch{return {...defaultAppearance};}
}
export function palette(theme:Theme){
  return theme==='light'
    ? {background:'#ffffff',text:'#505963',grid:'#e9edf2',border:'#d7dce4',up:'#089981',down:'#f23645'}
    : {background:'#131722',text:'#b2b5be',grid:'#242936',border:'#303746',up:'#089981',down:'#f23645'};
}
/** The chosen bar is the first hidden bar, not a completed future observation. */
export function replayStart(rows:readonly Candle[],open:number,first:number,cutoff:number):number|null{
  const row=rows.find(r=>r.open_time_ms===open);
  if(!row||!row.is_closed||row.available_at_ms>cutoff||open<first||open>=cutoff)return null;
  return open;
}
export function priceChange(open:string,close:string):{units:string;positive:boolean;percent:string}{
  const o=BigInt(open),c=BigInt(close),d=c-o;
  const magnitude=d<0n?-d:d;
  const hundredths=o>0n?(magnitude*10000n+o/2n)/o:0n;
  return {units:magnitude.toString(),positive:d>=0n,
    percent:(hundredths/100n).toString()+'.'+(hundredths%100n).toString().padStart(2,'0')};
}
