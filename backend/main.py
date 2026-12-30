import json, uuid, time, re, os, logging, sqlite3
try:
    import psycopg
    DB_ERRORS=(sqlite3.Error,psycopg.Error)
except ImportError:
    DB_ERRORS=(sqlite3.Error,)
from datetime import date
from typing import Literal
from contextlib import asynccontextmanager
from fastapi import FastAPI,HTTPException,Depends,Request,Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,Field,ConfigDict
from . import config as cfg
from .store import state,source,initialize,now,sha,dumps,event
from .security import actor,role,password_ok,issue,password_hash
from .controls import CATALOG,run_controls,policies,active_policies,snapshot,date as parse_date
from .agent import GRAPH
from .validation import DecisionText
@asynccontextmanager
async def lifespan(app):
    if not cfg.SYNTHETIC:raise RuntimeError('This release is synthetic-only. Customer-data deployment requires approved onboarding and validation.')
    initialize()
    from .jobs import start_embedded
    worker=start_embedded() if os.getenv('FINLANO_EMBEDDED_WORKER','true').lower()=='true' else None
    try:yield
    finally:
        if worker:worker[0].set();worker[1].join(timeout=5)
app=FastAPI(title='Finlano Assurance',version='0.7.0',lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
from .engagements import router as engagement_router,resources
app.include_router(engagement_router)
from .change_requests import router as request_router
app.include_router(request_router)
from .drafts import router as draft_router
app.include_router(draft_router)
from .jobs import router as jobs_router
from .operations import router as ops_router,readiness,record
app.include_router(jobs_router)
app.include_router(ops_router)
logging.getLogger('finlano.http').setLevel(logging.INFO)
logging.getLogger('finlano.http').addHandler(logging.StreamHandler())
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
@app.exception_handler(RequestValidationError)
async def validated_error(request,exc):
    errors=exc.errors(); first=errors[0] if errors else {}
    field=str(first.get('loc',('input',))[-1]).replace('_',' ').capitalize()
    msg=first.get('msg','Check the value.').replace('Value error, ','')
    return JSONResponse({'detail':f'{field}: {msg}'},422)
@app.middleware('http')
async def protect(request:Request,call_next):
    if request.url.path.startswith('/api/') and request.method not in ('GET','HEAD','OPTIONS') and request.headers.get('x-finlano')!='1':
        return JSONResponse({'detail':'Missing request security header.'},403)
    if request.url.path.startswith('/api/') and request.method not in ('GET','HEAD','OPTIONS'):
        origin=request.headers.get('origin')
        if origin:
            from urllib.parse import urlsplit
            if urlsplit(origin).netloc!=request.headers.get('host'):
                return JSONResponse({'detail':'Cross-origin mutations denied.'},403)
        length=request.headers.get('content-length')
        if length and length.isdigit() and int(length)>32_768:
            return JSONResponse({'detail':'Request exceeds size limit.'},413)
    start=time.perf_counter();rid=uuid.uuid4().hex;error=None
    try:result=await call_next(request)
    except DB_ERRORS as exc:
        error=type(exc).__name__
        result=JSONResponse({'detail':'Data service temporarily unavailable. Retry shortly.','request_id':rid},503)
    except Exception as exc:
        error=type(exc).__name__
        result=JSONResponse({'detail':'Unexpected service error. Contact operations with the request ID.','request_id':rid},500)
    route=getattr(request.scope.get('route'),'path','/api/unknown' if request.url.path.startswith('/api/') else '/')
    record(route,request.method,result.status_code,(time.perf_counter()-start)*1000,rid,error)
    result.headers['X-Request-ID']=rid
    result.headers['X-Content-Type-Options']='nosniff';result.headers['Referrer-Policy']='no-referrer';result.headers['X-Frame-Options']='DENY'
    if request.url.path.startswith('/api'):result.headers['Cache-Control']='no-store'
    return result
class Input(BaseModel):model_config=ConfigDict(extra='forbid')
class Login(Input):
    id:str=Field(max_length=40);password:str=Field(min_length=1,max_length=128)
    otp:str|None=Field(default=None,max_length=6)
    role:Literal["chief_audit_executive","junior_auditor","lead_auditor","business_manager","platform_admin","compliance_officer","executive"]|None=None
class Query(Input):query:str=Field(min_length=3,max_length=1200)
class Run(Input):
    controls:list[str]=Field(min_length=1,max_length=9)
    request_key:str=Field(min_length=12,max_length=80)
class Decision(Input):approve:bool;comment:DecisionText=Field(min_length=12,max_length=1000)
class Proof(Input):
    corrected:dict[str,str|int|bool|None]=Field(max_length=4)
    summary:DecisionText=Field(min_length=20,max_length=2000)
class Waiver(Input):reason:DecisionText=Field(min_length=20,max_length=1000);expires:date
class PolicyChange(Input):status:str
@app.get('/api/live')
def live():return {'status':'ok'}
@app.get('/api/health')
@app.get('/api/ready')
def health():
    checks=readiness()
    return {'status':'ok'} if all(v=='healthy' for v in checks.values()) else JSONResponse({'status':'unavailable'},503)
@app.post('/api/login')
def login(x:Login,request:Request,response:Response):
    nid=x.id.strip().upper()
    key=sha(nid);ts=int(time.time());valid=False;limited=False;message="Invalid credentials or selected role."
    with state(True) as d:
        row=d.execute('SELECT * FROM login_attempts WHERE key=?',(key,)).fetchone()
        count=row['count'] if row and row['until_at']>ts else 0
        if count>=8:limited=True
        else:
            u=d.execute('SELECT * FROM users WHERE id=? AND active=1',(nid,)).fetchone()
            # Equivalent workload for unknown identities.
            valid=password_ok(x.password,u['password'] if u else '00000000000000000000000000000000:'+('0'*128)) and bool(u)
            # The requested workspace is only an assertion, never a role assignment.
            if valid and x.role is not None and x.role != u['role']:valid=False
            if valid:
                from .mfa import check
                valid,mfa_message=check(d,nid,x.otp)
                if not valid:message=mfa_message
            if valid:d.execute('DELETE FROM login_attempts WHERE key=?',(key,))
            else:d.execute('INSERT INTO login_attempts VALUES(?,?,?) ON CONFLICT(key) DO UPDATE SET count=excluded.count,until_at=excluded.until_at',(key,count+1,ts+300))
    if limited:raise HTTPException(429,'Too many attempts. Retry in five minutes.')
    if not valid:raise HTTPException(401,message)
    token=issue(u);response.set_cookie('finlano_session',token,httponly=True,secure=cfg.SECURE_COOKIE,samesite='strict',max_age=1800,path='/')
    return {k:u[k] for k in ('id','name','role','dept')}
@app.post('/api/logout')
def logout(response:Response,a=Depends(actor)):
    with state(True) as d:d.execute('DELETE FROM sessions WHERE id=?',(a['session'],))
    response.delete_cookie('finlano_session',path='/');return {'ok':True}
@app.get('/api/me')
def me(a=Depends(actor)):return {k:v for k,v in a.items() if k!='session'}
@app.get('/api/catalog')
def catalog(a=Depends(actor)):
    role(a,'junior_auditor','lead_auditor','compliance_officer','chief_audit_executive')
    return [{'id':k,'title':v[0],'domain':v[1],'severity':v[3]} for k,v in CATALOG.items()]
def budget(d):
    return resources(d)
def expire_waivers():
    with state(True) as d:
        rows=d.execute("SELECT w.id,w.ticket_id FROM waivers w JOIN tickets t ON w.ticket_id=t.id WHERE w.status='approved' AND t.status='waived' AND w.expires<=?",(date.today().isoformat(),)).fetchall()
        for r in rows:
            d.execute("UPDATE waivers SET status='expired' WHERE id=?",(r['id'],))
            d.execute("UPDATE tickets SET status='open',updated=? WHERE id=?",(now(),r['ticket_id']))
            event(d,{'id':'system','role':'system','dept':'system'},'waiver_expired',r['ticket_id'],{'waiver':r['id']})
def visible_tickets(d,a):
    if a['role']=='business_manager':rows=d.execute('SELECT * FROM tickets WHERE dept=? ORDER BY updated DESC',(a['dept'],)).fetchall()
    elif a['role'] in ('junior_auditor','lead_auditor'):
        col='junior' if a['role']=='junior_auditor' else 'lead'
        rows=d.execute(f'SELECT t.* FROM tickets t JOIN engagements e ON t.run_id=e.id WHERE e.{col}=? ORDER BY t.updated DESC',(a['id'],)).fetchall()
    else:rows=d.execute('SELECT * FROM tickets ORDER BY updated DESC').fetchall()
    return [{**dict(r),'finding':json.loads(r['finding']),'proof':json.loads(r['proof']) if r['proof'] else None} for r in rows]
@app.get('/api/overview')
def overview(a=Depends(actor)):
    role(a,'junior_auditor','lead_auditor','business_manager','compliance_officer','chief_audit_executive','executive')
    expire_waivers()
    with state() as d:
        ts=visible_tickets(d,a);manager=a['role']=='business_manager'
        runs=[] if manager else d.execute('SELECT id,actor,status,created,hours,cost FROM runs ORDER BY created DESC').fetchall()
        if a['role']=='junior_auditor':runs=[r for r in runs if r['actor']==a['id']]
        elif a['role']=='lead_auditor':
            assigned={r['id'] for r in d.execute('SELECT id FROM engagements WHERE lead=?',(a['id'],)).fetchall()}
            runs=[r for r in runs if r['id'] in assigned]
        return {'snapshot':{'as_of':cfg.AS_OF} if manager else snapshot(),'budget':None if manager else budget(d),'tickets':len(ts),'open':sum(t['status'] not in ('closed','waived') for t in ts),'closed':sum(t['status']=='closed' for t in ts),'awaiting_review':sum(t['status']=='proof_review' for t in ts),'runs':len(runs),'recent':[] if a['role']=='executive' else ts[:6],'ai_mode':cfg.MODE,'severity_counts':{level:sum(t['finding']['severity']==level and t['status'] not in ('closed','waived') for t in ts) for level in ('Critical','High','Medium','Low')},'status_counts':{status:sum(t['status']==status for t in ts) for status in ('open','returned','awaiting_witness','proof_review','waiver_pending','waived','closed')}}
@app.post('/api/copilot')
def investigate(x:Query,a=Depends(actor)):
    role(a,'junior_auditor','lead_auditor')
    from .agent import candidates
    from .education import answer
    education=answer(x.query,a['id'])
    if education is not None:return education
    from .validation import meaningful
    if not candidates(x.query):
        try:meaningful(x.query,3)
        except ValueError:raise HTTPException(422,'Enter a supported audit question or use a suggested query.')
    out=GRAPH.invoke({'query':x.query.strip(),'actor':a['id']})
    out.pop('query',None);out.pop('actor',None)
    return out
@app.post('/api/runs')
def run(x:Run,a=Depends(actor)):
    role(a,'junior_auditor')
    raise HTTPException(409,'Create or open an authorized engagement before executing formal tests.')
@app.get('/api/runs')
def runs(a=Depends(actor)):
    role(a,'junior_auditor','lead_auditor','compliance_officer')
    with state() as d:
        if a['role']=='compliance_officer':rows=d.execute('SELECT id,actor,status,created,hours,cost,controls FROM runs ORDER BY created DESC').fetchall()
        else:
            col='junior' if a['role']=='junior_auditor' else 'lead'
            rows=d.execute(f'SELECT r.id,r.actor,r.status,r.created,r.hours,r.cost,r.controls FROM runs r JOIN engagements e ON r.id=e.id WHERE e.{col}=? ORDER BY r.created DESC',(a['id'],)).fetchall()
    return [dict(r) for r in rows]
@app.get('/api/runs/{rid}')
def run_detail(rid:str,a=Depends(actor)):
    role(a,'junior_auditor','lead_auditor','compliance_officer')
    with state() as d:
        r=d.execute('SELECT * FROM runs WHERE id=?',(rid,)).fetchone()
        e=d.execute('SELECT junior,lead FROM engagements WHERE id=?',(rid,)).fetchone()
        if not r or (a['role']!='compliance_officer' and (not e or e['junior' if a['role']=='junior_auditor' else 'lead']!=a['id'])):raise HTTPException(404,'Audit not found.')
    return {**dict(r),'report':json.loads(r['report'])}
@app.post('/api/runs/{rid}/gate1')
def gate1(rid:str,x:Decision,a=Depends(actor)):
    role(a,'lead_auditor')
    raise HTTPException(409,'Use consolidated engagement review and CAE release.')
@app.get('/api/tickets')
def tickets(a=Depends(actor)):
    role(a,'junior_auditor','lead_auditor','compliance_officer','business_manager','chief_audit_executive')
    expire_waivers()
    with state() as d:return visible_tickets(d,a)
def ticket(d,tid,a):
    t=d.execute('SELECT * FROM tickets WHERE id=?',(tid,)).fetchone()
    if not t or (a['role']=='business_manager' and t['dept']!=a['dept']):raise HTTPException(404,'Finding not found.')
    return t
def verify_proof(f,corrected):
    key=f['control'];old=f['evidence'];expected={}
    if key in ('vendor_sod','filing_sod'):
        m,c=('created_by','approved_by') if key=='vendor_sod' else ('prepared_by','reviewed_by')
        if set(corrected)!={c} or not isinstance(corrected[c],str) or corrected[c]==old[m]:return False
        with source() as db:return db.execute("SELECT 1 FROM employees WHERE emp_id=? AND status='Active' AND dept_id=?",(corrected[c],f['dept'])).fetchone() is not None
    if key=='soc2':
        dt=parse_date(corrected.get('soc2_expiry_date'));return set(corrected)=={'soc2_expiry_date'} and bool(dt and dt.date()>=parse_date(cfg.AS_OF).date())
    if key=='mfa':return set(corrected)=={'mfa_enabled'} and corrected['mfa_enabled'] in (1,True)
    if key=='retention':return set(corrected)=={'retention_verified'} and corrected['retention_verified'] in (1,True)
    # Historical timing violations cannot be undone by editing historical timestamps.
    if key=='incident':return set(corrected)=={'preventive_control'} and corrected['preventive_control']=='reporting_reviewed'
    return False
@app.post('/api/tickets/{tid}/proof')
def proof(tid:str,x:Proof,a=Depends(actor)):
    role(a,'business_manager')
    with state(True) as d:
        t=ticket(d,tid,a);f=json.loads(t['finding'])
        if t['status'] not in ('open','returned'):raise HTTPException(409,'Ticket is not awaiting remediation.')
        if not verify_proof(f,x.corrected):raise HTTPException(422,'Proof does not satisfy the required corrected-field validation.')
        payload=dumps({'corrected':x.corrected,'summary':x.summary,'source':'Synthetic proposed correction; not verified in operational system.'})
        d.execute("UPDATE tickets SET status='awaiting_witness',proof=?,proof_hash=?,submitter=?,updated=? WHERE id=?",(payload,sha(payload),a['id'],now(),tid));event(d,a,'proof_submitted',tid,{'proof_hash':sha(payload)})
    return {'status':'awaiting_witness'}
@app.post('/api/tickets/{tid}/witness')
def witness(tid:str,x:Decision,a=Depends(actor)):
    role(a,'business_manager')
    with state(True) as d:
        t=ticket(d,tid,a)
        if t['status']!='awaiting_witness' or t['submitter']==a['id']:raise HTTPException(409,'A distinct department manager must witness the correction.')
        status='proof_review' if x.approve else 'returned'
        d.execute('UPDATE tickets SET status=?,updated=? WHERE id=?',(status,now(),tid))
        event(d,a,'proof_witnessed' if x.approve else 'proof_witness_rejected',tid,{'comment':x.comment,'proof_hash':t['proof_hash']})
    return {'status':status}
@app.post('/api/tickets/{tid}/gate2')
def gate2(tid:str,x:Decision,a=Depends(actor)):
    role(a,'lead_auditor')
    with state(True) as d:
        t=ticket(d,tid,a)
        eng=d.execute('SELECT lead FROM engagements WHERE id=?',(t['run_id'],)).fetchone()
        if not eng or eng['lead']!=a['id']:raise HTTPException(403,'Assigned lead must verify remediation.')
        if t['status']!='proof_review' or t['submitter']==a['id']:raise HTTPException(409,'Independent proof review required.')
        f=json.loads(t['finding']);p=json.loads(t['proof'])
        if sha(t['proof'])!=t['proof_hash'] or not verify_proof(f,p['corrected']):raise HTTPException(409,'Evidence validation failed.')
        status='closed' if x.approve else 'returned'
        d.execute('UPDATE tickets SET status=?,updated=? WHERE id=?',(status,now(),tid));event(d,a,'gate2_'+status,tid,{'comment':x.comment,'proof_hash':t['proof_hash'],'assurance':'simulation only'})
    return {'status':status}
@app.post('/api/tickets/{tid}/waivers')
def request_waiver(tid:str,x:Waiver,a=Depends(actor)):
    role(a,'business_manager')
    from datetime import timedelta
    if not date.today()<x.expires<=date.today()+timedelta(days=365):raise HTTPException(422,'Expiry must follow snapshot date and be within one year.')
    with state(True) as d:
        t=ticket(d,tid,a)
        if t['status'] not in ('open','returned'):raise HTTPException(409,'Ticket not eligible.')
        wid='WVR-'+uuid.uuid4().hex[:10].upper();d.execute('INSERT INTO waivers VALUES(?,?,?,?,?,?)',(wid,tid,a['id'],x.reason,x.expires.isoformat(),'pending'));d.execute("UPDATE tickets SET status='waiver_pending',updated=? WHERE id=?",(now(),tid));event(d,a,'waiver_requested',tid,{'waiver':wid})
    return {'id':wid}
@app.get('/api/waivers')
def waivers(a=Depends(actor)):
    expire_waivers()
    role(a,'compliance_officer','lead_auditor','business_manager')
    with state() as d:
        rows=d.execute('SELECT w.* FROM waivers w JOIN tickets t ON t.id=w.ticket_id WHERE t.dept=? ORDER BY w.id',(a['dept'],)).fetchall() if a['role']=='business_manager' else d.execute('SELECT w.* FROM waivers w JOIN tickets t ON t.id=w.ticket_id JOIN engagements e ON e.id=t.run_id WHERE e.lead=? ORDER BY w.id',(a['id'],)).fetchall() if a['role']=='lead_auditor' else d.execute('SELECT * FROM waivers').fetchall()
    return [dict(r) for r in rows]
@app.post('/api/waivers/{wid}')
def decide_waiver(wid:str,x:Decision,a=Depends(actor)):
    role(a,'compliance_officer')
    with state(True) as d:
        w=d.execute('SELECT * FROM waivers WHERE id=?',(wid,)).fetchone()
        if not w:raise HTTPException(404,'Waiver not found.')
        t=ticket(d,w['ticket_id'],a)
        if w['status']!='pending' or t['status']!='waiver_pending':raise HTTPException(409,'Waiver no longer pending.')
        if x.approve and w['expires']<=date.today().isoformat():raise HTTPException(409,'Waiver expired.')
        d.execute('UPDATE waivers SET status=? WHERE id=?',('approved' if x.approve else 'rejected',wid))
        d.execute('UPDATE tickets SET status=?,updated=? WHERE id=?',('waived' if x.approve else 'open',now(),t['id']));event(d,a,'waiver_decided',t['id'],{'approved':x.approve,'comment':x.comment,'expires':w['expires']})
    return {'ok':True}
@app.get('/api/policies')
def policy_list(a=Depends(actor)):
    role(a,'junior_auditor','lead_auditor','compliance_officer')
    return policies()
@app.patch('/api/policies/{pid}')
def set_policy(pid:str,x:PolicyChange,a=Depends(actor)):
    role(a,'compliance_officer')
    p=next((p for p in policies() if p['doc_id']==pid),None)
    if not p:raise HTTPException(404,'Policy missing.')
    if p['version']!='V2' or x.status not in ('active','superseded'):raise HTTPException(422,'Only V2 lifecycle changes are supported.')
    with state(True) as d:
        d.execute('INSERT INTO policy_status VALUES(?,?) ON CONFLICT(doc_id) DO UPDATE SET status=excluded.status',(pid,x.status));event(d,a,'policy_status',pid,{'status':x.status})
    return {'ok':True}
@app.get('/api/events')
def events(a=Depends(actor)):
    role(a,'lead_auditor','compliance_officer','junior_auditor','chief_audit_executive')
    with state() as d:
        if a['role'] in ('junior_auditor','lead_auditor'):
            col='junior' if a['role']=='junior_auditor' else 'lead'
            rows=d.execute(f'SELECT * FROM events WHERE actor=? OR target IN (SELECT id FROM engagements WHERE {col}=?) OR target IN (SELECT t.id FROM tickets t JOIN engagements e ON t.run_id=e.id WHERE e.{col}=?) ORDER BY id DESC LIMIT 200',(a['id'],a['id'],a['id'])).fetchall()
        else:rows=d.execute('SELECT * FROM events ORDER BY id DESC LIMIT 200').fetchall()
    return [dict(r) for r in rows]
@app.get('/api/security')
def security_log(a=Depends(actor)):
    role(a,'compliance_officer','lead_auditor')
    with state() as d:
        rows=d.execute('SELECT * FROM security_events WHERE actor=? ORDER BY created DESC LIMIT 200',(a['id'],)).fetchall() if a['role']=='lead_auditor' else d.execute('SELECT * FROM security_events ORDER BY created DESC LIMIT 200').fetchall()
        return [dict(r) for r in rows]
dist=cfg.ROOT/'frontend/dist'
if dist.exists():
    app.mount('/assets',StaticFiles(directory=dist/'assets'),name='assets')
    @app.get('/')
    def index():return FileResponse(dist/'index.html')
