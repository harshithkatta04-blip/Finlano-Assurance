import {useEffect,useState} from 'react';
import {Activity,Database,ShieldCheck,Server,Clock3,CheckCircle2,AlertTriangle} from 'lucide-react';
import {api} from './api';
export default function Operations({rev}:{rev:number}){
 const [data,setData]=useState<any>(null),[error,setError]=useState(''),[updated,setUpdated]=useState('');
 useEffect(()=>{let live=true;const load=()=>api('/operations').then(x=>{if(live){setData(x);setError('');setUpdated(new Date().toLocaleTimeString())}}).catch(e=>{if(live)setError(e.message)});load();const t=setInterval(load,5000);return()=>{live=false;clearInterval(t)}},[rev]);
 const status=(ok:boolean)=> <span className={'pill '+(ok?'green':'red')}>{ok?'Healthy':'Unavailable'}</span>;
 return <div className="ops-layout">
 <div className="eng-summary"><div><h2>Platform reliability</h2><p>Operational signals only. Audit evidence and decisions are restricted to assurance roles.</p></div><span className="pill neutral">{error?'Connection interrupted':updated?'Last updated '+updated:'Connecting'}</span></div>
 {error&&<div role="alert" className="error"><AlertTriangle size={18}/> {error} · Displayed metrics may be stale.</div>}
 {!data?<section className="card">Waiting for operational data…</section>:<>
 <div className="ops-grid">
 {[[Database,'State database',data.checks.database==='healthy'],[ShieldCheck,'Source snapshot',data.checks.source==='healthy'],[Server,'Audit worker',data.worker.active>0]].map(([I,title,ok]:any)=><section className="card" key={title}><div className="ops-top"><I size={23}/>{status(ok)}</div><h3>{title}</h3><p>{title==='Audit worker'?(data.worker.last_seen_seconds===null?'No heartbeat received':data.worker.active+' active · heartbeat '+data.worker.last_seen_seconds+'s ago'):'Last check completed'}</p></section>)}
 <section className="card"><div className="ops-top"><Activity size={23}/><span className="pill neutral">{data.model.mode}</span></div><h3>Model routing</h3><p>Connectivity not probed; inference status recorded separately.</p></section>
 </div>
 <div className="ops-grid">
 {Object.entries(data.jobs).map(([key,n])=><section className="card" key={key}><p>{key[0].toUpperCase()+key.slice(1)} jobs</p><strong className="ops-value">{String(n)}</strong></section>)}
 </div>
 <div className="ops-split">
 <section className="card"><h3>Request performance</h3><p>Rolling process-local sample · latest 2,000 API requests</p><div className="ops-grid metrics"><div><small>Requests</small><h2>{data.requests.sample_count}</h2></div><div><small>p95 latency</small><h2>{data.requests.p95_ms??'—'} ms</h2></div><div><small>Server errors</small><h2>{data.requests.errors}</h2></div></div><p><Clock3 size={15}/> Process uptime: {Math.floor(data.uptime_seconds/60)} min {data.uptime_seconds%60}s</p></section>
 <section className="card"><h3>Recovery readiness</h3>{data.last_verified_backup?<><p><CheckCircle2 size={16}/> Verified snapshot created</p><b>{new Date(data.last_verified_backup.created).toLocaleString()}</b><p>Digest: {data.last_verified_backup.digest.slice(0,16)}…</p></>:<><p><AlertTriangle size={17}/> No verified backup recorded.</p><p>Run the documented backup procedure and verify recovery before any pilot.</p></>}<p>Backup status is not a guarantee of disaster recovery.</p></section>
 </div>
 <section className="card"><h3>Recent service errors</h3><p>Sanitized operational incidents from this process, reset on restart.</p>{data.incidents.length?<div className="table-wrap"><table><thead><tr><th>Time (UTC)</th><th>Endpoint</th><th>Status</th><th>Request ID</th></tr></thead><tbody>{data.incidents.map((x:any)=><tr key={x.request_id}><td>{x.at}</td><td>{x.route}</td><td>{x.status}</td><td>{x.request_id}</td></tr>)}</tbody></table></div>:<div className="empty"><CheckCircle2 size={24}/><p>No service errors in this process sample.</p></div>}</section>
 </>}
 </div>
}
