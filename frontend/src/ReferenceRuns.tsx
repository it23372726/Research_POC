import {useEffect,useState} from 'react';
import type {FormEvent} from 'react';
import {utc} from './model';
import {WorkspaceDialog} from './WorkspaceControls';

type Profile='pine_reference'|'research_full_candidate';
type Params=Record<string,number>;
type Primary=Record<string,number|boolean>;
type Run={run_fingerprint:string;profile:Profile;start_ms:number;end_ms:number;settings:Params;
  primary_settings:Primary;totals:Record<string,number>};
type Inventory={runs:Run[];selected:Partial<Record<Profile,string>>;skipped:number;
  defaults:{settings:Params;primary_settings:Primary}};
const names:Record<string,string>={tick_units:'Instrument tick (stored cents)',noise_length:'Directional-evidence noise length',
 atr15_length:'15M structure ATR length',atr4_length:'4H structure-volatility length',swing_k:'15M swing reversal × scale',
 break_k:'15M close-break buffer × scale',candidate_evidence:'Counter-trend candidate evidence',
 confirm_evidence:'Counter-trend confirmation evidence',candidate_depth:'4H candidate depth × volatility',
 confirmed_depth:'4H confirmed depth × volatility'};
const limits:Record<string,[number,number,number]>={tick_units:[1,Number.MAX_SAFE_INTEGER,1],noise_length:[8,128,1],
 atr15_length:[5,50,1],atr4_length:[5,50,1],swing_k:[.5,4,.05],break_k:[0,.75,.01],
 candidate_evidence:[.5,5,.05],confirm_evidence:[1,8,.05],candidate_depth:[.05,1.5,.05],confirmed_depth:[.1,2,.05]};
function title(p:Profile){return p==='pine_reference'?'Fixed Pine anchor (May 2024)':'Full usable history (September 2019)';}
async function inventory(signal?:AbortSignal):Promise<Inventory>{
 const r=await fetch('/api/reference-runs',{signal,cache:'no-store'});
 if(!r.ok)throw Error('Unable to load saved runs ('+r.status+')');
 return r.json();
}
export function ReferenceRuns({onClose,onApplied,initialProfile}:{onClose:()=>void;onApplied:(profile:Profile)=>void;initialProfile:Profile}){
 const [data,setData]=useState<Inventory>();
 const [profile,setProfile]=useState<Profile>(initialProfile);
 const [settings,setSettings]=useState<Params>({});
 const [primary,setPrimary]=useState<Primary>({});
 const [saved,setSaved]=useState('');
 const [busy,setBusy]=useState(false);
 const [error,setError]=useState('');
 const [message,setMessage]=useState('');
 function apply(r:Run|undefined,d:Inventory){
   setSettings({... (r?.settings??d.defaults.settings)});
   setPrimary({... (r?.primary_settings??d.defaults.primary_settings)});
   setSaved(r?.run_fingerprint??'');
 }
 useEffect(()=>{
   const c=new AbortController();
   inventory(c.signal).then(d=>{if(c.signal.aborted)return;setData(d);
     apply(d.runs.find(r=>r.run_fingerprint===d.selected[initialProfile]),d);
   }).catch(e=>{if(!c.signal.aborted)setError(String(e.message??e));});
   return ()=>c.abort();
 },[initialProfile]);
 function chooseProfile(p:Profile){
   setProfile(p);setMessage('');setError('');
   if(data)apply(data.runs.find(r=>r.run_fingerprint===data.selected[p]),data);
 }
 function chooseSaved(key:string){
   setSaved(key);setMessage('');setError('');
   if(data&&key)apply(data.runs.find(r=>r.run_fingerprint===key),data);
 }
 async function operation(action:'build'|'select'){
   setBusy(true);setError('');setMessage('');
   try{
     const payload=action==='build'?{profile,settings,primary_settings:primary}:{run_fingerprint:saved};
     const response=await fetch('/api/reference-runs/'+action,{method:'POST',headers:{'Content-Type':'application/json',
       'X-Research-Local':'reference'},body:JSON.stringify(payload)});
     if(!response.ok){
       const value=await response.json().catch(()=>({}));
       throw Error(typeof value.detail==='string'?value.detail:'Run operation failed ('+response.status+')');
     }
     const r=await response.json() as Run;
     onApplied(r.profile);
     setMessage('Selected '+r.run_fingerprint.slice(0,12)+' · '+r.totals.states.toLocaleString()+' states.');
     setSaved(r.run_fingerprint);
     setData(await inventory());
   }catch(e){setError(e instanceof Error?e.message:String(e));}
   finally{setBusy(false);}
 }
 function numberField(key:string,value:number,external:boolean){
   const [min,max,step]=external&&key==='break_k'?[0,1,.01]:limits[key];
   return <label key={(external?'primary-':'internal-')+key}>{external&&key==='break_k'?'4H close-break buffer × volatility':names[key]??key}
     <input required type="number" min={min} max={max} step={step} value={Number.isFinite(value)?value:''}
       onChange={e=>{const n=e.target.valueAsNumber;
         if(external)setPrimary(p=>({...p,[key]:n}));else setSettings(p=>({...p,[key]:n}));
         setSaved('');}}/></label>;
 }
 return <WorkspaceDialog title="V12.1.3 settings / runs" subtitle="Original reference algorithm · immutable candidate runs" onClose={onClose} busy={busy} wide>
   <div className="run-feedback">
   {error&&<p className="error" role="alert">{error}</p>}
   {message&&<p className="run-success">{message}</p>}
   {busy&&<p className="warning">Local run operation in progress. The previous selection remains active until successful publication. Keep this workspace open.</p>}
   </div>
   {!data?<div className="settings-content"><p>Loading run inventory…</p></div>:<form className="engine-settings-form" onSubmit={(e:FormEvent)=>{e.preventDefault();void operation('build');}}>
    <div className="settings-layout">
      <nav className="settings-nav" aria-label="Engine settings sections">
        {[["run-profile","Run selection"],["run-internal","15M / volatility"],["run-primary","4H Primary"]].map(([id,label])=><button key={id} type="button" onClick={()=>document.getElementById(id)?.scrollIntoView({block:'start'})}>{label}</button>)}
      </nav>
      <div className="settings-content"><fieldset disabled={busy}>
     <section id="run-profile" className="engine-section"><h3>Initialization & saved runs</h3>
     <label>Initialization profile <select value={profile} onChange={e=>chooseProfile(e.target.value as Profile)}>
       <option value="research_full_candidate">{title('research_full_candidate')}</option>
       <option value="pine_reference">{title('pine_reference')}</option>
     </select></label>
     <label>Saved compatible runs <select value={saved} onChange={e=>chooseSaved(e.target.value)}>
       <option value="">Custom settings / choose saved run</option>
       {data.runs.filter(r=>r.profile===profile).map(r=><option key={r.run_fingerprint} value={r.run_fingerprint}>
         {r.run_fingerprint.slice(0,12)} · {r.primary_settings.hybrid?'Hybrid':'CHoCH-only'} · {utc(r.end_ms)}{data.selected[profile]===r.run_fingerprint?' · selected':''}
       </option>)}
     </select></label>
     <div className="run-actions"><button type="button" disabled={!saved} onClick={()=>void operation('select')}>Select saved run</button>
       <button type="button" onClick={()=>apply(undefined,data)}>Restore Pine defaults</button></div>
     {data.skipped>0&&<p className="muted small">{data.skipped} incompatible or invalid artifact(s) omitted.</p>}
     </section><section id="run-internal" className="engine-section"><h3>Original 15M / volatility inputs</h3>
     <div className="run-grid">{Object.entries(settings).map(([k,v])=>numberField(k,v,false))}</div>
     <p className="muted small">Tick is instrument metadata, not a Pine input. 10 cents = 0.10 USDT (provisional until verified).</p>
     </section><section id="run-primary" className="engine-section"><h3>Original 4H inputs</h3>
     <label><input type="checkbox" checked={primary.hybrid===true} onChange={e=>{setPrimary(p=>({...p,hybrid:e.target.checked}));setSaved('');}}/> Use volatility/evidence with 15M CHoCH</label>
     <div className="run-grid">{Object.entries(primary).filter(([k])=>k!=='hybrid').map(([k,v])=>numberField(k,Number(v),true))}</div>
     </section></fieldset></div></div>
     <footer className="dialog-footer"><span className="muted small">Build through dataset end. Previous artifacts are retained.</span><button type="button" disabled={busy} onClick={onClose}>Close</button><button className="primary-action" type="submit" disabled={busy}>{busy?'Working…':'Build and select run'}</button></footer>
   </form>}
 </WorkspaceDialog>;
}
