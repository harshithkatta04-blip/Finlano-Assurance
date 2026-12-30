import React,{useEffect,useState} from 'react';
import {api} from './api';
import {useDraft,DraftStatus,useful,TextHint} from './drafts';

const labels:Record<string,string>={resources:'Additional time & budget',scope:'Extend audit scope',reassignment:'Change assigned auditor'};
const money=(n:number)=>'₹'+(n/100).toLocaleString('en-IN',{maximumFractionDigits:2});
export default function ChangeRequests({detail:d,role,rev,refresh,catalog,staff}:{detail:any;role:string;rev:number;refresh:()=>void;catalog:any[];staff:any[]}){
 const cae=role==='chief_audit_executive', open=['authorized','active','returned','pending_review','reviewed'].includes(d.status);
 const draft=useDraft('change:'+d.id,{kind:'resources',minutes:60,worked:0,controls:[] as string[],assignment:'junior',reason:'',key:'',comment:'',approved:0,replacement:''});
 const v=draft.value;
 const [rows,setRows]=useState<any[]>([]),[error,setError]=useState(''),[busy,setBusy]=useState(false),[loaded,setLoaded]=useState(false);
 useEffect(()=>{let live=true;setLoaded(false);api('/engagements/'+d.id+'/requests').then(r=>{if(live){setRows(r);setLoaded(true)}}).catch(e=>{if(live)setError(e.message)});return()=>{live=false}},[d.id,rev]);
 const pending=rows.find(r=>r.status==='pending');
 const invalidApproval=pending?.kind==='resources'&&(!Number.isInteger(v.approved)||v.approved<1||v.approved>pending.payload.extra_minutes);
 const ratio=Math.max(d.actual_minutes/d.estimate_minutes,d.actual_paise/d.estimate_paise);
 const rate=role==='lead_auditor'?600:500;
 async function submit(){
  if(busy||!draft.ready||!useful(v.reason,3))return;
  if(v.kind==='resources'&&v.worked>0&&!window.confirm('Record only time actually worked and not previously logged. It will count as actual effort immediately, even if the extension is declined. Continue?'))return;
  setBusy(true);setError('');
  const key=v.key||crypto.randomUUID();
  draft.field('key',key);
  try{
   await api('/engagements/'+d.id+'/requests','POST',{request_key:key,kind:v.kind,reason:v.reason,extra_minutes:v.kind==='resources'?v.minutes:0,worked_minutes:v.kind==='resources'?v.worked:0,controls:v.kind==='scope'?v.controls:[],assignment:v.kind==='reassignment'?v.assignment:null});
   draft.save({...v,reason:'',key:'',worked:0,controls:[]});refresh();
  }catch(e:any){setError(e.message)}finally{setBusy(false)}
 }
 async function decide(approve:boolean){
  if(!pending||busy||!draft.ready||!useful(v.comment,3)||(approve&&(invalidApproval||(pending.kind==='reassignment'&&!v.replacement))))return;
  setBusy(true);setError('');
  try{
   await api('/engagements/'+d.id+'/requests/'+pending.id+'/decide','POST',{approve,comment:v.comment,approved_minutes:approve&&pending.kind==='resources'?v.approved:0,replacement:approve&&pending.kind==='reassignment'?v.replacement:null});
   draft.save({...v,comment:'',approved:0,replacement:''});refresh();
  }catch(e:any){setError(e.message)}finally{setBusy(false)}
 }
 return <section className="eng-section" aria-label="Engagement change requests">
 <h3>Capacity & change requests {d.pending_requests>0&&<span className="pill neutral">{d.pending_requests} pending</span>}</h3>
 {open&&<><div className="eng-bar" aria-label="Allocation utilization"><div style={{width:Math.min(100,ratio*100)+'%',background:ratio>=1?'#bb374b':ratio>=.75?'#d69c36':'#625ad8'}}/></div><p className={ratio>=1?'error':ratio>=.75?'notice':'eng-muted'}>{Math.round(ratio*100)}% of time or labor allocation consumed. {ratio>=1?'Allocation exhausted. Request or reconcile additional resources before handoff.':ratio>=.9?'Near limit. Request additional resources before continuing.':ratio>=.75?'Approaching the allocation limit.':'Within allocation.'}</p></>}
 {error&&<div className="error" role="alert">{error}</div>}
 {!loaded&&<p>Loading requests…</p>}
 {pending&&<div className="notice">A change request is awaiting Chief Audit Executive approval. Formal handoff is paused.</div>}
 {rows.map(r=><details key={r.id} open={r.status==='pending'} className="eng-section"><summary><b>{labels[r.kind]} · {r.status}</b> — {r.requester}</summary><p>{r.reason}</p>{r.kind==='resources'&&<p>Requested: {r.payload.extra_minutes} min · {r.payload.worked_minutes} min already worked (recorded). {r.approved?.minutes&&<> Approved: {r.approved.minutes} min · {money(r.approved.paise)}</>}</p>}{r.kind==='scope'&&<p>{r.payload.controls.map((k:string)=>catalog.find(c=>c.id===k)?.title||k).join(', ')}</p>}{r.kind==='reassignment'&&<p>Replace {r.payload.assignment} auditor {r.approved?.replacement&&'with '+r.approved.replacement}</p>}{r.decision&&<p>Decision: {r.decision}</p>}</details>)}
 {cae&&pending&&open&&<div className="guided-panel"><h4>Resolve change request</h4><DraftStatus draft={draft}/>{pending.kind==='resources'&&<label>Minutes to approve (full or partial)<input type="number" min={1} max={pending.payload.extra_minutes} aria-label="Minutes to approve (full or partial)" placeholder={String(pending.payload.extra_minutes)} disabled={!draft.ready||busy} value={v.approved||''} onChange={e=>draft.field('approved',+e.target.value)}/></label>}{pending.kind==='reassignment'&&<label>Replacement auditor<select disabled={!draft.ready||busy} value={v.replacement} onChange={e=>draft.field('replacement',e.target.value)}><option value="">Choose auditor</option>{staff.filter(s=>s.role===pending.payload.assignment+'_auditor'&&s.id!==d.junior&&s.id!==d.lead).map(s=><option key={s.id} value={s.id}>{s.name}</option>)}</select></label>}<label>Decision reason<textarea aria-label="Decision reason" disabled={!draft.ready||busy} value={v.comment} onChange={e=>draft.field('comment',e.target.value)} maxLength={1000}/></label><TextHint value={v.comment}/><div className="suggestion-chips"><button className="primary" disabled={busy||!draft.ready||!useful(v.comment,3)||invalidApproval||(pending.kind==='reassignment'&&!v.replacement)} onClick={()=>decide(true)}>Approve change</button><button className="secondary" disabled={busy||!draft.ready||!useful(v.comment,3)} onClick={()=>decide(false)}>Decline request</button></div></div>}
 {!cae&&open&&loaded&&!pending&&<details className="guided-panel"><summary><b>Request a change</b></summary><DraftStatus draft={draft}/><label>Request type<select disabled={!draft.ready||busy} value={v.kind} onChange={e=>draft.save({...v,kind:e.target.value,key:''})}>{Object.entries(labels).map(([k,l])=><option key={k} value={k}>{l}</option>)}</select></label>{v.kind==='resources'&&<><div className="eng-fields"><label>Additional minutes requested<input type="number" min={1} max={36000} disabled={!draft.ready||busy} value={v.minutes} onChange={e=>draft.field('minutes',+e.target.value)}/></label><label>Unlogged minutes already worked (optional)<input type="number" min={0} max={Math.min(720,v.minutes)} disabled={!draft.ready||busy} value={v.worked} onChange={e=>draft.field('worked',+e.target.value)}/></label></div><p>Estimated additional labor: {money(Math.round(v.minutes*rate*100/60))}. Approved time is reserved; only actual logged effort is expenditure.</p></>}{v.kind==='scope'&&<div className="eng-checks">{catalog.filter(c=>!d.controls.includes(c.id)).map(c=><label key={c.id}><input type="checkbox" disabled={!draft.ready||busy} checked={v.controls.includes(c.id)} onChange={e=>draft.field('controls',e.target.checked?[...v.controls,c.id]:v.controls.filter(k=>k!==c.id))}/>{c.title}</label>)}</div>}{v.kind==='reassignment'&&<label>Assignment to change<select disabled={!draft.ready||busy} value={v.assignment} onChange={e=>draft.field('assignment',e.target.value)}><option value="junior">Junior auditor</option><option value="lead">Lead auditor</option></select></label>}<label>Reason<textarea aria-label="Reason" disabled={!draft.ready||busy} value={v.reason} onChange={e=>draft.field('reason',e.target.value)} placeholder="Explain the extra evidence, scope or staffing requirement." maxLength={1000}/></label><TextHint value={v.reason}/><button type="button" className="secondary" disabled={!draft.ready||busy} onClick={()=>draft.field('reason',v.kind==='resources'?'Additional evidence validation requires more audit effort and independent review.':v.kind==='scope'?'Related control evidence indicates a need to extend the authorized audit scope.':'Audit workload requires an eligible replacement to preserve independent review.')}>Suggest reason</button> <button className="primary" disabled={busy||!draft.ready||!useful(v.reason,3)||(v.kind==='resources'&&(v.minutes<=0||v.worked>v.minutes||v.worked<0))||(v.kind==='scope'&&!v.controls.length)} onClick={submit}>{busy?'Submitting…':'Send to Chief Audit Executive'}</button></details>}
 </section>
}
