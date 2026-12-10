/** Workspace presentation choices only. Values are existing API selectors. */
import type {Interval} from './model';
import type {EngineId} from './replay';
export const intervalGroups:readonly {label:string;items:readonly Interval[]}[]=[
  {label:'Minutes',items:['1m','5m','15m','30m']},
  {label:'Hours',items:['1h','2h','4h']},
  {label:'Days',items:['1d','1w']},
];
export const favoriteIntervals:readonly Interval[]=['1m','5m','15m','1h','4h','1d'];
export const engineGroups:readonly {label:string;items:readonly {value:EngineId|'off';label:string;short:string}[]}[]=[
  {label:'Range-owned structure · new experiment',items:[
    {value:'range-pw',label:'Range-owned · PW (Swing + Internal)',short:'Range-owned · PW'},
    {value:'range-minute-pw',label:'Range-owned · Minute PW (Swing + Internal)',short:'Range-owned · Minute PW'}]},
  {label:'Swing Structure · baseline',items:[
    {value:'external-pw',label:'Swing Structure · PW',short:'Swing Structure · PW'},
    {value:'external-minute-pw',label:'Swing Structure · Minute PW',short:'Swing Structure · Minute PW'}]},
  {label:'V12.1.3 reference',items:[
    {value:'reference15-primary4',label:'Full history · 15M + 4H',short:'V12.1.3 · Full history'},
    {value:'reference15-pine',label:'Fixed Pine anchor · 15M + 4H',short:'V12.1.3 · Pine anchor'}]},
  {label:'Visibility',items:[{value:'off',label:'No engine overlay',short:'Engine off'}]},
];
export function engineLabel(id:EngineId|'off'):string{
  return engineGroups.flatMap(g=>g.items).find(e=>e.value===id)?.short??'Engine';
}
export function intervalLabel(t:Interval):string{
  return t==='1d'?'1D':t==='1w'?'1W':t;
}
export function formatReplayStep(step:1|15|240):string{
  return step===240?'4h':step+'m';
}
