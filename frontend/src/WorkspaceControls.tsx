import {useEffect,useId,useRef} from 'react';
import type {ReactNode} from 'react';
import type {Interval} from './model';
import type {EngineId} from './replay';
import {intervalGroups,favoriteIntervals,intervalLabel,engineGroups,engineLabel} from './workspaceLayout';

type IconName='settings'|'layers'|'replay'|'panel'|'maximize'|'minimize'|'reset'|'close'|'play'|'pause'|'previous'|'next'|'target'|'calendar'|'chevron'|'sun'|'moon';
const paths:Record<IconName,ReactNode>={
 settings:<><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06-1.9 1.9-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.5V20h-2.7v-.08a1.65 1.65 0 0 0-1-1.5 1.65 1.65 0 0 0-1.82.33l-.06.06-1.9-1.9.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.5-1H6v-2.7h.08a1.65 1.65 0 0 0 1.5-1 1.65 1.65 0 0 0-.33-1.82l-.06-.06 1.9-1.9.06.06a1.65 1.65 0 0 0 1.82.33 1.65 1.65 0 0 0 1-1.5V5h2.7v.08a1.65 1.65 0 0 0 1 1.5 1.65 1.65 0 0 0 1.82-.33l.06-.06 1.9 1.9-.06.06a1.65 1.65 0 0 0-.33 1.82 1.65 1.65 0 0 0 1.5 1H21v2.7h-.08a1.65 1.65 0 0 0-1.52 1.33Z" transform="translate(-1 -1)"/></>,
 layers:<><path d="m12 3 9 5-9 5-9-5 9-5Z"/><path d="m3 12 9 5 9-5M3 16l9 5 9-5"/></>,
 replay:<><path d="M5 5v14M19 5 8 12l11 7V5Z"/></>,
 panel:<><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M15 4v16"/></>,
 maximize:<path d="M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6"/>,
 minimize:<path d="M9 3v6H3m18 0h-6V3m0 18v-6h6M3 15h6v6"/>,
 reset:<><path d="M3 11a9 9 0 1 1 3 7M3 4v7h7"/></>,
 close:<path d="m6 6 12 12M18 6 6 18"/>,
 play:<path d="m8 5 12 7-12 7V5Z" fill="currentColor" stroke="none"/>,
 pause:<><path d="M8 5v14M16 5v14" strokeWidth="3"/></>,
 previous:<><path d="M5 5v14m14-14L8 12l11 7V5Z"/></>,
 next:<><path d="M19 5v14M5 5l11 7-11 7V5Z"/></>,
 target:<><circle cx="12" cy="12" r="7"/><circle cx="12" cy="12" r="2"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3"/></>,
 calendar:<><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v4m10-4v4M3 10h18"/></>,
 chevron:<path d="m6 9 6 6 6-6"/>,
 sun:<><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l2 2m10 10 2 2M5 19l2-2M17 7l2-2"/></>,
 moon:<path d="M20 15A9 9 0 0 1 9 4a9 9 0 1 0 11 11Z"/>,
};
export function UiIcon({name}:{name:IconName}){
 return <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{paths[name]}</svg>;
}
export function ToolButton({icon,label,onClick,pressed,disabled,text=false}:{icon:IconName;label:string;onClick:()=>void;pressed?:boolean;disabled?:boolean;text?:boolean}){
 return <button type="button" className={'tool-button'+(text?' with-text':'')} title={label} aria-label={label} aria-pressed={pressed} disabled={disabled} onClick={onClick}><UiIcon name={icon}/>{text&&<span>{label}</span>}</button>;
}
export function TimeframePicker({value,onChange}:{value:Interval;onChange:(t:Interval)=>void}){
 return <div className="timeframe-picker" aria-label="Display timeframe">
   <div className="favorite-intervals">{favoriteIntervals.map(t=><button type="button" key={t} aria-pressed={value===t} onClick={()=>onChange(t)}>{intervalLabel(t)}</button>)}</div>
   <select aria-label="All display timeframes" title="All display timeframes" value={value} onChange={e=>onChange(e.target.value as Interval)}>
     {intervalGroups.map(g=><optgroup key={g.label} label={g.label}>{g.items.map(t=><option key={t} value={t}>{intervalLabel(t)}</option>)}</optgroup>)}
   </select>
 </div>;
}
export function EnginePicker({value,onChange}:{value:EngineId|'off';onChange:(id:EngineId|'off')=>void}){
 return <div className="engine-picker"><UiIcon name="layers"/><select aria-label="SMC engine selection" title={engineLabel(value)} value={value} onChange={e=>onChange(e.target.value as EngineId|'off')}>
   {engineGroups.map(g=><optgroup key={g.label} label={g.label}>{g.items.map(e=><option key={e.value} value={e.value}>{e.label}</option>)}</optgroup>)}
 </select></div>;
}
/** Native modal supplies focus trapping and returns focus to the opener.
 * Busy engine builds cannot be dismissed, including by Escape. */
export function WorkspaceDialog({title,subtitle,onClose,busy=false,children,wide=false}:{title:string;subtitle?:string;onClose:()=>void;busy?:boolean;children:ReactNode;wide?:boolean}){
 const dialog=useRef<HTMLDialogElement>(null);
 const id=useId();
 useEffect(()=>{const d=dialog.current;if(d&&!d.open)d.showModal();return ()=>{if(d?.open)d.close();};},[]);
 return <dialog ref={dialog} className={'workspace-dialog'+(wide?' wide':'')} aria-labelledby={id}
   onCancel={e=>{e.preventDefault();if(!busy)onClose();}}>
   <header className="dialog-header"><div><h2 id={id}>{title}</h2>{subtitle&&<p>{subtitle}</p>}</div><ToolButton icon="close" label="Close settings" disabled={busy} onClick={onClose}/></header>
   {children}
 </dialog>;
}
