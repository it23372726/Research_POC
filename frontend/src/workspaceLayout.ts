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
  {label:'Adaptive SMC V2 · lifecycle',items:[
    {value:'adaptive-smc-v2-fine',label:'Adaptive SMC V2 · Fine (1.5×)',short:'Adaptive V2 · Fine'},
    {value:'adaptive-smc-v2-medium',label:'Adaptive SMC V2 · Medium (2.5×)',short:'Adaptive V2 · Medium'},
    {value:'adaptive-smc-v2-coarse',label:'Adaptive SMC V2 · Coarse (4×)',short:'Adaptive V2 · Coarse'}]},
  {label:'Adaptive SMC V1 · experimental',items:[
    {value:'adaptive-smc-fine',label:'Adaptive SMC · Fine (1.5×)',short:'Adaptive SMC · Fine'},
    {value:'adaptive-smc-medium',label:'Adaptive SMC · Medium (2.5×)',short:'Adaptive SMC · Medium'},
    {value:'adaptive-smc-coarse',label:'Adaptive SMC · Coarse (4×)',short:'Adaptive SMC · Coarse'}]},
  {label:'Adaptive Legs · selection only',items:[
    {value:'adaptive-pw-fine',label:'Adaptive Legs · Fine (1.5×)',short:'Adaptive Legs · Fine'},
    {value:'adaptive-pw-medium',label:'Adaptive Legs · Medium (2.5×)',short:'Adaptive Legs · Medium'},
    {value:'adaptive-pw-coarse',label:'Adaptive Legs · Coarse (4×)',short:'Adaptive Legs · Coarse'}]},
  {label:'Nested Cycles · experimental',items:[
    {value:'cycle-pw',label:'Nested Cycles · PW (15M + 4H)',short:'Nested Cycles · PW'},
    {value:'cycle-minute-pw',label:'Nested Cycles · Minute PW (15M + 4H)',short:'Nested Cycles · Minute PW'}]},
  {label:'Hierarchy Swing Structure · experimental',items:[
    {value:'hierarchy-external-geometric-it',label:'Geometric · Intermediate · Swing Structure (15M + 4H)',short:'Geometric · Intermediate · Swing'},
    {value:'hierarchy-external-geometric-lt',label:'Geometric · Long-term · Swing Structure (15M + 4H)',short:'Geometric · Long-term · Swing'},
    {value:'hierarchy-external-pw-it',label:'PW · Intermediate · Swing Structure (15M + 4H)',short:'PW · Intermediate · Swing'},
    {value:'hierarchy-external-pw-lt',label:'PW · Long-term · Swing Structure (15M + 4H)',short:'PW · Long-term · Swing'},
    {value:'hierarchy-external-minute-pw-it',label:'Minute PW · Intermediate · Swing Structure (15M + 4H)',short:'Minute PW · Intermediate · Swing'},
    {value:'hierarchy-external-minute-pw-lt',label:'Minute PW · Long-term · Swing Structure (15M + 4H)',short:'Minute PW · Long-term · Swing'}]},
  {label:'Swing hierarchy · selection only',items:[
    {value:'hierarchy-geometric-it',label:'Geometric · Intermediate (15M + 4H)',short:'Geometric · IT'},
    {value:'hierarchy-geometric-lt',label:'Geometric · Long-term (15M + 4H)',short:'Geometric · LT'},
    {value:'hierarchy-pw-it',label:'PW · Intermediate (15M + 4H)',short:'PW · IT'},
    {value:'hierarchy-pw-lt',label:'PW · Long-term (15M + 4H)',short:'PW · LT'},
    {value:'hierarchy-minute-pw-it',label:'Minute PW · Intermediate (15M + 4H)',short:'Minute PW · IT'},
    {value:'hierarchy-minute-pw-lt',label:'Minute PW · Long-term (15M + 4H)',short:'Minute PW · LT'}]},
  {label:'Experimental Swing Structure',items:[
    {value:'external-pw',label:'Swing Structure · PW (15M + 4H)',short:'Swing Structure · PW'},
    {value:'external-minute-pw',label:'Swing Structure · Minute-informed PW (15M + 4H)',short:'Swing Structure · Minute PW'}]},
  {label:'V12.1.3 combined',items:[
    {value:'reference15-primary4',label:'Full history · 15M + 4H',short:'V12.1.3 · Full history'},
    {value:'reference15-pine',label:'Fixed Pine anchor · 15M + 4H',short:'V12.1.3 · Pine anchor'}]},
  {label:'15M reference candidates',items:[
    {value:'reference15-history',label:'Full-history 15M',short:'15M · Full history'},
    {value:'reference15-candidate',label:'May 2024 15M',short:'15M · Pine anchor'}]},
  {label:'Diagnostics (not SMC)',items:[
    {value:'diagnostic-range',label:'Diagnostic range',short:'Diagnostic range'},
    {value:'diagnostic-close',label:'Diagnostic close',short:'Diagnostic close'}]},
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
