"""Durable, bounded audit execution. Database lease + idempotent result commit."""
import json, logging, os, threading, time, uuid
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from .store import state, dumps, now, initialize
from .security import actor, role
from .engagements import get, validate_keys, execute, Test
from .agent import candidates, model_plan
SCHEMA=[
"""CREATE TABLE IF NOT EXISTS audit_jobs(id TEXT PRIMARY KEY, request_key TEXT UNIQUE NOT NULL, engagement TEXT NOT NULL REFERENCES engagements(id), actor TEXT NOT NULL REFERENCES users(id), payload TEXT NOT NULL, selected TEXT, status TEXT NOT NULL, attempts INTEGER NOT NULL, owner TEXT, lease_until BIGINT NOT NULL, result_id TEXT, error TEXT, created TEXT NOT NULL, updated TEXT NOT NULL)""",
"""CREATE INDEX IF NOT EXISTS jobs_queue_idx ON audit_jobs(status,lease_until,created)""",
"""CREATE TABLE IF NOT EXISTS worker_status(id TEXT PRIMARY KEY, heartbeat BIGINT NOT NULL)""",
"""CREATE TABLE IF NOT EXISTS backup_history(id TEXT PRIMARY KEY, created TEXT NOT NULL, digest TEXT NOT NULL)"""
]
router=APIRouter(prefix='/api/engagements')
class JobInput(BaseModel):
    model_config=ConfigDict(extra='forbid')
    request_key:str=Field(min_length=12,max_length=80)
    controls:list[str]|None=Field(default=None,min_length=1,max_length=9)
    query:str|None=Field(default=None,min_length=3,max_length=1200)
def public(row):
    return {k:row[k] for k in ('id','status','attempts','result_id','error','created','updated')}
@router.post('/{eid}/jobs',status_code=202)
def enqueue(eid:str,x:JobInput,a=Depends(actor)):
    role(a,'junior_auditor')
    if (x.controls is None)==(x.query is None):raise HTTPException(422,'Choose controls or enter one audit query.')
    keys=x.controls if x.controls is not None else candidates(x.query)
    if not keys:raise HTTPException(422,'No supported control matched. Clarify the question or choose controls manually.')
    validate_keys(keys)
    payload=dumps({'controls':sorted(keys),'query':x.query})
    with state(True) as d:
        e=get(d,eid,a)
        old=d.execute('SELECT * FROM audit_jobs WHERE request_key=?',(x.request_key,)).fetchone()
        if old:
            if old['engagement']!=eid or old['actor']!=a['id'] or old['payload']!=payload:raise HTTPException(409,'Request key already used.')
            return public(old)
        if e['status'] not in ('authorized','active','returned'):raise HTTPException(409,'Testing requires an authorized editable engagement.')
        if not set(keys)<=set(json.loads(e['controls'])):raise HTTPException(403,'Query requests controls outside the authorized scope. Narrow the question.' if x.query else 'Outside approved scope. New authorization required.')
        if d.execute("SELECT id FROM audit_jobs WHERE engagement=? AND status IN ('queued','running')",(eid,)).fetchone():raise HTTPException(409,'An execution is already pending. Wait for completion.')
        if d.execute("SELECT COUNT(*) AS n FROM audit_jobs WHERE status IN ('queued','running')").fetchone()['n']>=100:raise HTTPException(503,'Execution queue is full. Retry shortly.')
        jid='JOB-'+uuid.uuid4().hex
        d.execute('INSERT INTO audit_jobs VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(jid,x.request_key,eid,a['id'],payload,None,'queued',0,None,0,None,None,now(),now()))
        return public(d.execute('SELECT * FROM audit_jobs WHERE id=?',(jid,)).fetchone())
@router.get('/{eid}/jobs')
def listing(eid:str,a=Depends(actor)):
    role(a,'junior_auditor','lead_auditor','chief_audit_executive','compliance_officer')
    with state() as d:
        get(d,eid,a)
        return [public(r) for r in d.execute('SELECT * FROM audit_jobs WHERE engagement=? ORDER BY created DESC,id DESC LIMIT 20',(eid,)).fetchall()]
@router.get('/{eid}/jobs/{jid}')
def status(eid:str,jid:str,a=Depends(actor)):
    role(a,'junior_auditor','lead_auditor','chief_audit_executive','compliance_officer')
    with state() as d:
        get(d,eid,a);r=d.execute('SELECT * FROM audit_jobs WHERE id=? AND engagement=?',(jid,eid)).fetchone()
        if not r:raise HTTPException(404,'Execution not found.')
        return public(r)
def claim(worker,lease=90):
    t=int(time.time())
    with state(True) as d:
        d.execute('INSERT INTO worker_status VALUES(?,?) ON CONFLICT(id) DO UPDATE SET heartbeat=excluded.heartbeat',(worker,t))
        d.execute('DELETE FROM worker_status WHERE heartbeat<?',(t-86400,))
        # Expired final lease is reconciled with the committed result, if any.
        for row in d.execute("SELECT * FROM audit_jobs WHERE status='running' AND lease_until<=? AND attempts>=3",(t,)).fetchall():
            committed=d.execute('SELECT id FROM engagement_tests WHERE request_key=? AND engagement=? AND actor=?',(row['request_key'],row['engagement'],row['actor'])).fetchone()
            d.execute('UPDATE audit_jobs SET status=?,result_id=?,error=?,owner=NULL,updated=? WHERE id=?',('succeeded' if committed else 'failed',committed['id'] if committed else None,None if committed else 'Execution interrupted repeatedly. Review and retry.',now(),row['id']))
        r=d.execute("SELECT * FROM audit_jobs WHERE (status='queued' OR (status='running' AND lease_until<=?)) AND attempts<3 ORDER BY created,id LIMIT 1",(t,)).fetchone()
        if not r:return None
        token=worker+':'+uuid.uuid4().hex
        d.execute("UPDATE audit_jobs SET status='running',attempts=attempts+1,owner=?,lease_until=?,updated=? WHERE id=?",(token,t+lease,now(),r['id']))
        return dict(d.execute('SELECT * FROM audit_jobs WHERE id=?',(r['id'],)).fetchone())
def perform(j):
    with state() as d:
        a=d.execute('SELECT id,name,role,dept FROM users WHERE id=? AND active=1',(j['actor'],)).fetchone()
    if not a:raise HTTPException(403,'Assigned account is no longer active.')
    a=dict(a);role(a,'junior_auditor')
    p=json.loads(j['payload'])
    if j['selected']:selected=json.loads(j['selected'])
    else:
        selected=p['controls']
        if p['query']:selected,_,_=model_plan(selected,p['query'],a['id'])
        if not selected:raise HTTPException(422,'No validated control selected.')
        with state(True) as d:
            updated=d.execute("UPDATE audit_jobs SET selected=? WHERE id=? AND owner=? AND lease_until>?",(dumps(selected),j['id'],j['owner'],int(time.time())))
            if not updated.rowcount:return None
    # Stable request key is checked before any new side effects.
    return execute(j['engagement'],Test(controls=selected,request_key=j['request_key']),a)['id']
def run_once(worker,lease=90):
    j=claim(worker,lease)
    if not j:return False
    try:
        result=perform(j)
        if result is None:return True
        status,error='succeeded',None
    except HTTPException as exc:
        result=None;status='failed';error=str(exc.detail)
    except Exception as exc:
        logging.getLogger('finlano.jobs').warning('worker_execution_error type=%s',type(exc).__name__)
        result=None;status='queued' if j['attempts']<3 else 'failed';error='Temporary execution failure. Retry scheduled.' if status=='queued' else 'Execution failed repeatedly. Contact operations.'
    with state(True) as d:
        d.execute('UPDATE audit_jobs SET status=?,result_id=?,error=?,owner=NULL,lease_until=0,updated=? WHERE id=? AND owner=?',(status,result,error,now(),j['id'],j['owner']))
    return True
def worker_loop(stop):
    worker=uuid.uuid4().hex
    while not stop.is_set():
        try:run_once(worker)
        except Exception as exc:logging.getLogger('finlano.jobs').warning('worker_unavailable type=%s',type(exc).__name__)
        stop.wait(1)
def start_embedded():
    stop=threading.Event()
    thread=threading.Thread(target=worker_loop,args=(stop,),daemon=True,name='audit-worker');thread.start()
    return stop,thread
if __name__=='__main__':
    initialize()
    try:worker_loop(threading.Event())
    except KeyboardInterrupt:pass
