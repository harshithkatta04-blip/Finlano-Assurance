"""Engagement state machine and resource ledger; all changes serialized by store.state."""
import json,time,uuid
from fastapi import APIRouter,Depends,HTTPException
from pydantic import BaseModel,Field,ConfigDict
from . import config as cfg
from .store import state,dumps,now,sha,event
from .security import actor,role
from .controls import CATALOG,run_controls
from .validation import ShortText,DecisionText
router=APIRouter(prefix='/api/engagements')
RATES={'junior_auditor':500,'lead_auditor':600,'chief_audit_executive':750}
ACTIVE=('authorized','active','returned','pending_review','reviewed')
SCHEMA=[
'''CREATE TABLE IF NOT EXISTS engagements(id TEXT PRIMARY KEY,title TEXT NOT NULL,objective TEXT NOT NULL,controls TEXT NOT NULL,junior TEXT NOT NULL REFERENCES users(id),lead TEXT NOT NULL REFERENCES users(id),quarter TEXT NOT NULL,status TEXT NOT NULL,estimate_minutes INTEGER NOT NULL,estimate_paise INTEGER NOT NULL,created TEXT NOT NULL,comment TEXT NOT NULL,report TEXT,approved_ids TEXT NOT NULL)''',
'''CREATE TABLE IF NOT EXISTS engagement_tests(id TEXT PRIMARY KEY,engagement TEXT NOT NULL REFERENCES engagements(id),request_key TEXT UNIQUE NOT NULL,actor TEXT NOT NULL,controls TEXT NOT NULL,report TEXT NOT NULL,compute_ms INTEGER NOT NULL,created TEXT NOT NULL)''',
'''CREATE TABLE IF NOT EXISTS effort(id TEXT PRIMARY KEY,engagement TEXT NOT NULL REFERENCES engagements(id),actor TEXT NOT NULL,minutes INTEGER NOT NULL,paise INTEGER NOT NULL,description TEXT NOT NULL,created TEXT NOT NULL)''',
'''CREATE TABLE IF NOT EXISTS audit_alerts(id TEXT PRIMARY KEY,engagement TEXT NOT NULL REFERENCES engagements(id),fingerprint TEXT NOT NULL,control TEXT NOT NULL,created TEXT NOT NULL,UNIQUE(engagement,fingerprint))'''
]
class Input(BaseModel):model_config=ConfigDict(extra='forbid')
class Plan(Input):
    title:ShortText=Field(min_length=5,max_length=120)
    objective:DecisionText=Field(min_length=10,max_length=1000)
    controls:list[str]=Field(min_length=1,max_length=9)
    junior:str;lead:str
    estimate_minutes:int=Field(gt=0,le=36000)
    estimate_rupees:int=Field(gt=0,le=300000)
class Decision(Input):
    approve:bool
    comment:DecisionText=Field(min_length=12,max_length=1000)
class Cancel(Decision):
    confirm:bool=False
class Suggest(Input):
    topic:str=Field(min_length=2,max_length=500)
class Review(Decision):
    approved_ids:list[str]=Field(default_factory=list,max_length=500)
class Test(Input):
    controls:list[str]=Field(min_length=1,max_length=9)
    request_key:str=Field(min_length=12,max_length=80)
class QueryTest(Input):
    query:str=Field(min_length=3,max_length=1200)
    request_key:str=Field(min_length=12,max_length=80)
class Effort(Input):
    minutes:int=Field(gt=0,le=720)
    description:ShortText=Field(min_length=5,max_length=300)
    request_key:str=Field(min_length=12,max_length=80)
class Estimate(Input):
    estimate_minutes:int=Field(gt=0,le=36000)
    estimate_rupees:int=Field(gt=0,le=300000)
    comment:DecisionText=Field(min_length=12,max_length=1000)
def fail(msg,code=409):raise HTTPException(code,msg)
def uid(prefix):return prefix+uuid.uuid4().hex[:12].upper()
def usage(d,eid):
    r=d.execute('SELECT COALESCE(SUM(minutes),0) AS m,COALESCE(SUM(paise),0) AS p FROM effort WHERE engagement=?',(eid,)).fetchone()
    return int(r['m']),int(r['p'])
def resources(d):
    b=d.execute('SELECT * FROM budget WHERE quarter=?',(cfg.QUARTER,)).fetchone()
    m,p=b['hours']*60,b['cost']*100;rm=rp=0
    for e in d.execute('SELECT * FROM engagements WHERE quarter=?',(cfg.QUARTER,)).fetchall():
        em,ep=usage(d,e['id']);m+=em;p+=ep
        if e['status'] in ACTIVE:rm+=max(0,e['estimate_minutes']-em);rp+=max(0,e['estimate_paise']-ep)
    return dict(quarter=cfg.QUARTER,actual_minutes=m,actual_paise=p,reserved_minutes=rm,reserved_paise=rp,available_minutes=36000-m-rm,available_paise=30000000-p-rp,cap_minutes=36000,cap_paise=30000000,used_hours=round(m/60,2),used_cost=p/100,remaining_hours=round((36000-m-rm)/60,2),remaining_cost=(30000000-p-rp)/100,cap_hours=600,cap_cost=300000,baseline_hours=b['hours'])
def get(d,eid,a):
    e=d.execute('SELECT * FROM engagements WHERE id=?',(eid,)).fetchone()
    if not e or (a['role']=='junior_auditor' and e['junior']!=a['id']) or (a['role']=='lead_auditor' and e['lead']!=a['id']):fail('Engagement not found.',404)
    role(a,'chief_audit_executive','junior_auditor','lead_auditor','compliance_officer','executive')
    return dict(e)
def data(d,e,summary=False):
    m,p=usage(d,e['id']);out={k:v for k,v in e.items() if k not in ('report','approved_ids','comment')}
    out.update(junior_name=d.execute('SELECT name FROM users WHERE id=?',(e['junior'],)).fetchone()['name'],lead_name=d.execute('SELECT name FROM users WHERE id=?',(e['lead'],)).fetchone()['name'],controls=json.loads(e['controls']),actual_minutes=m,actual_paise=p,reserved_minutes=max(0,e['estimate_minutes']-m) if e['status'] in ACTIVE else 0,reserved_paise=max(0,e['estimate_paise']-p) if e['status'] in ACTIVE else 0)
    tests=d.execute('SELECT * FROM engagement_tests WHERE engagement=? ORDER BY created,id',(e['id'],)).fetchall()
    out['pending_requests']=d.execute("SELECT COUNT(*) AS n FROM engagement_requests WHERE engagement=? AND status='pending'",(e['id'],)).fetchone()['n']
    out.update(completed_controls=sorted({k for t in tests for k in json.loads(t['controls'])}),compute_ms=sum(t['compute_ms'] for t in tests),test_count=len(tests),priority_alerts=d.execute('SELECT COUNT(*) AS n FROM audit_alerts WHERE engagement=?',(e['id'],)).fetchone()['n'])
    if not summary:
        out.update(report=json.loads(e['report']) if e['report'] else None,approved_ids=json.loads(e['approved_ids']),comment=e['comment'],tests=[{**dict(t),'controls':json.loads(t['controls']),'report':json.loads(t['report'])} for t in tests],effort=[dict(t) for t in d.execute('SELECT * FROM effort WHERE engagement=? ORDER BY created,id',(e['id'],)).fetchall()],alerts=[dict(t) for t in d.execute('SELECT * FROM audit_alerts WHERE engagement=? ORDER BY created',(e['id'],)).fetchall()])
    return out
def validate_keys(keys):
    if len(set(keys))!=len(keys) or not set(keys)<=set(CATALOG):fail('Unknown or duplicate controls.',422)
def docs(d):
    overrides={r['doc_id']:r['status'] for r in d.execute('SELECT * FROM policy_status').fetchall()}
    out={}
    for f in (cfg.ROOT/'data/policies').glob('*.json'):
        p=json.loads(f.read_text())
        if p['version']=='V2' and overrides.get(p['doc_id'],p['status'])=='active' and p['effective_date']<=cfg.AS_OF:out[p['doc_id']]=p
    return out
@router.get('')
def listing(a=Depends(actor)):
    role(a,'chief_audit_executive','junior_auditor','lead_auditor','compliance_officer','executive')
    with state() as d:
        rows=d.execute('SELECT * FROM engagements ORDER BY created DESC,id DESC').fetchall()
        return {'resources':resources(d),'engagements':[data(d,dict(e),True) for e in rows if (a['role']!='junior_auditor' or e['junior']==a['id']) and (a['role']!='lead_auditor' or e['lead']==a['id'])]}
@router.get('/staff')
def staff(a=Depends(actor)):
    role(a,'chief_audit_executive')
    with state() as d:return [dict(r) for r in d.execute("SELECT id,name,role FROM users WHERE active=1 AND role IN ('junior_auditor','lead_auditor')").fetchall()]
@router.post('/suggest')
def suggest(x:Suggest,a=Depends(actor)):
    role(a,'chief_audit_executive')
    from .agent import candidates,model_plan,sensitive
    keys=candidates(x.topic)
    if not keys:fail('Choose a supported audit topic, such as vendor maker-checker or administrator MFA.',422)
    if sensitive(x.topic):fail('Remove confidential identifiers or secrets from the planning prompt.',422)
    selected,route,message=model_plan(keys,x.topic,a['id'])
    if not selected:fail('No supported controls found.',422)
    titles=[CATALOG[k][0] for k in selected]
    # Illustrative planning allowance, not a learned time forecast.
    junior_minutes=60*len(selected)+60
    lead_minutes=30*len(selected)+30
    cae_minutes=30
    minutes=junior_minutes+lead_minutes+cae_minutes
    cost=(junior_minutes*RATES['junior_auditor']+lead_minutes*RATES['lead_auditor']+cae_minutes*RATES['chief_audit_executive']+59)//60
    return {'title':('Control review: '+', '.join(titles))[:120],'objective':'Test '+', '.join(titles)+' against active corporate policy, document exceptions and supporting evidence, and submit for independent review.','controls':selected,'estimate_minutes':minutes,'estimate_rupees':cost,'route':route,'message':message,'breakdown':{'junior':junior_minutes,'lead':lead_minutes,'cae':cae_minutes}}
@router.post('')
def create(x:Plan,a=Depends(actor)):
    role(a,'chief_audit_executive');validate_keys(x.controls)
    with state(True) as d:
        for identity,r in [(x.junior,'junior_auditor'),(x.lead,'lead_auditor')]:
            if not d.execute('SELECT id FROM users WHERE id=? AND role=? AND active=1',(identity,r)).fetchone():fail('Choose active assigned staff.',422)
        eid=uid('ENG-')
        d.execute('INSERT INTO engagements VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(eid,x.title,x.objective,dumps(sorted(x.controls)),x.junior,x.lead,cfg.QUARTER,'proposed',x.estimate_minutes,x.estimate_rupees*100,now(),'Awaiting Gate 0',None,'[]'))
        event(d,a,'engagement_proposed',eid,x.model_dump())
    return {'id':eid}
@router.get('/{eid}')
def detail(eid:str,a=Depends(actor)):
    with state() as d:return data(d,get(d,eid,a),a['role']=='executive')
@router.post('/{eid}/gate0')
def gate0(eid:str,x:Decision,a=Depends(actor)):
    role(a,'chief_audit_executive')
    with state(True) as d:
        e=get(d,eid,a)
        if e['status']!='proposed':fail('Only proposed engagements can be authorized.')
        b=resources(d)
        if x.approve and (e['estimate_minutes']>b['available_minutes'] or e['estimate_paise']>b['available_paise']):fail('Insufficient unallocated quarterly resources.')
        if not x.approve:fail('Use the confirmed cancellation action to cancel a proposal.',422)
        status='authorized'
        d.execute('UPDATE engagements SET status=?,comment=? WHERE id=?',(status,x.comment,eid));event(d,a,'gate0_'+status,eid,x.model_dump())
    return {'status':status}
@router.post('/{eid}/estimate')
def estimate(eid:str,x:Estimate,a=Depends(actor)):
    role(a,'chief_audit_executive')
    with state(True) as d:
        e=get(d,eid,a);m,p=usage(d,eid);b=resources(d)
        if e['status'] not in ACTIVE:fail('Only authorized open engagements can be amended.')
        if x.estimate_minutes<m or x.estimate_rupees*100<p:fail('Estimate cannot be lower than actual effort.')
        if max(0,x.estimate_minutes-m)-max(0,e['estimate_minutes']-m)>max(0,b['available_minutes']) or max(0,x.estimate_rupees*100-p)-max(0,e['estimate_paise']-p)>max(0,b['available_paise']):fail('Insufficient unallocated resources.')
        d.execute('UPDATE engagements SET estimate_minutes=?,estimate_paise=? WHERE id=?',(x.estimate_minutes,x.estimate_rupees*100,eid));event(d,a,'resource_amended',eid,x.model_dump())
    return {'ok':True}
@router.post('/{eid}/effort')
def effort(eid:str,x:Effort,a=Depends(actor)):
    role(a,*RATES)
    with state(True) as d:
        e=get(d,eid,a)
        old=d.execute('SELECT * FROM effort WHERE id=?',(x.request_key,)).fetchone()
        if old:
            if old['engagement']!=eid or old['actor']!=a['id'] or old['minutes']!=x.minutes or old['description']!=x.description:fail('Request key already used.')
            return {'ok':True}
        if e['status'] not in ACTIVE and e['status']!='released':fail('Time can only be recorded on authorized or released work.')
        m,p=usage(d,eid);cost=(x.minutes*RATES[a['role']]*100+30)//60
        if e['status'] in ACTIVE and (m+x.minutes>e['estimate_minutes'] or p+cost>e['estimate_paise']):fail('Actual effort exceeds allocation; CAE must amend the budget.')
        b=resources(d)
        if e['status']=='released' and (x.minutes>b['available_minutes'] or cost>b['available_paise']):fail('Insufficient unallocated follow-up resources.')
        d.execute('INSERT INTO effort VALUES(?,?,?,?,?,?,?)',(x.request_key,eid,a['id'],x.minutes,cost,x.description,now()));event(d,a,'effort_recorded',eid,{'minutes':x.minutes,'paise':cost,'description':x.description})
    return {'ok':True}
@router.post('/{eid}/execute')
def execute(eid:str,x:Test,a=Depends(actor)):
    role(a,'junior_auditor');validate_keys(x.controls)
    keys=sorted(x.controls)
    with state(True) as d:
        e=get(d,eid,a);old=d.execute('SELECT * FROM engagement_tests WHERE request_key=?',(x.request_key,)).fetchone()
        if old:
            if old['engagement']!=eid or old['actor']!=a['id'] or json.loads(old['controls'])!=keys:fail('Request key already used.')
            return {'id':old['id'],'report':json.loads(old['report'])}
        if e['status'] not in ('authorized','active','returned'):fail('Testing requires an authorized editable engagement.')
        if not set(keys)<=set(json.loads(e['controls'])):fail('Outside approved scope. New authorization required.',403)
        start=time.perf_counter();report=run_controls(keys,policy_docs=docs(d));ms=round((time.perf_counter()-start)*1000)
        tid='TST-'+str(time.time_ns())+'-'+uuid.uuid4().hex[:6];d.execute('INSERT INTO engagement_tests VALUES(?,?,?,?,?,?,?,?)',(tid,eid,x.request_key,a['id'],dumps(keys),dumps(report),ms,now()))
        d.execute("UPDATE engagements SET status='active' WHERE id=?",(eid,))
        for f in report['findings']:
            if f['control']=='incident' and f['evidence'].get('severity')=='Critical' and f['policy']:
                cur=d.execute('INSERT INTO audit_alerts VALUES(?,?,?,?,?) ON CONFLICT(engagement,fingerprint) DO NOTHING',(uid('ALT-'),eid,f['fingerprint'],f['control'],now()))
                if cur.rowcount:event(d,a,'priority_candidate_alert',eid,{'fingerprint':f['fingerprint'],'control':f['control']})
        event(d,a,'test_executed',eid,{'test':tid,'controls':keys,'compute_ms':ms,'report_hash':sha(dumps(report))})
    return {'id':tid,'report':report}
@router.post('/{eid}/execute-query')
def execute_query(eid:str,x:QueryTest,a=Depends(actor)):
    role(a,'junior_auditor')
    from .agent import candidates,model_plan
    with state() as d:
        e=get(d,eid,a)
        if e['status'] not in ('authorized','active','returned'):fail('Testing requires an authorized editable engagement.')
    keys=candidates(x.query)
    if not keys:fail('No supported control matched. Clarify the question or choose controls manually.',422)
    if not set(keys)<=set(json.loads(e['controls'])):fail('Query requests controls outside the authorized scope. Narrow the question.',403)
    selected,route,message=model_plan(keys,x.query,a['id'])
    if not selected:fail('No validated control selected.',422)
    result=execute(eid,Test(controls=selected,request_key=x.request_key),a)
    return {**result,'route':route,'message':message}
@router.post('/{eid}/submit')
def submit(eid:str,x:Decision,a=Depends(actor)):
    role(a,'junior_auditor')
    with state(True) as d:
        e=get(d,eid,a)
        if d.execute("SELECT id FROM audit_jobs WHERE engagement=? AND status IN ('queued','running')",(eid,)).fetchone():fail("Wait for pending tests before submitting.")
        if not x.approve or e['status'] not in ('active','returned'):fail('Only editable tested engagements can be submitted.')
        from .change_requests import clear_for_handoff
        clear_for_handoff(d,e)
        latest={}
        for t in d.execute('SELECT * FROM engagement_tests WHERE engagement=? ORDER BY created,id',(eid,)).fetchall():
            report=json.loads(t['report'])
            for k in json.loads(t['controls']):latest[k]={'findings':[f for f in report['findings'] if f['control']==k],'stats':[s for s in report['stats'] if s['control']==k]}
        if set(latest)!=set(json.loads(e['controls'])):fail('Run every authorized control, including tests with zero findings.')
        if not d.execute('SELECT id FROM effort WHERE engagement=? AND actor=?',(eid,a['id'])).fetchone():fail('Record actual junior effort before submitting.')
        fs=[f for v in latest.values() for f in v['findings']]
        report={'findings':fs,'stats':[s for v in latest.values() for s in v['stats']],'total':len(fs),'policy_count':sum(bool(f['policy']) for f in fs),'observation_count':sum(not f['policy'] for f in fs),'as_of':cfg.AS_OF}
        d.execute("UPDATE engagements SET status='pending_review',report=?,approved_ids='[]',comment=? WHERE id=?",(dumps(report),x.comment,eid));event(d,a,'report_submitted',eid,{'report_hash':sha(dumps(report)),'comment':x.comment})
    return {'status':'pending_review'}
@router.post('/{eid}/review')
def review(eid:str,x:Review,a=Depends(actor)):
    role(a,'lead_auditor')
    with state(True) as d:
        e=get(d,eid,a)
        if e['status']!='pending_review' or a['id']==e['junior']:fail('Independent review of submitted report required.')
        from .change_requests import clear_for_handoff
        if x.approve:clear_for_handoff(d,e)
        report=json.loads(e['report']);eligible={f['id'] for f in report['findings'] if f['policy']}
        if len(set(x.approved_ids))!=len(x.approved_ids) or not set(x.approved_ids)<=eligible:fail('Only policy-backed candidates can be accepted.',422)
        status='reviewed' if x.approve else 'returned'
        d.execute('UPDATE engagements SET status=?,approved_ids=?,comment=? WHERE id=?',(status,dumps(x.approved_ids if x.approve else []),x.comment,eid));event(d,a,'gate1_'+status,eid,{'accepted':x.approved_ids if x.approve else [],'excluded':sorted(eligible-set(x.approved_ids)),'comment':x.comment,'report_hash':sha(e['report'])})
    return {'status':status}
@router.post('/{eid}/release')
def release(eid:str,x:Decision,a=Depends(actor)):
    role(a,'chief_audit_executive')
    with state(True) as d:
        e=get(d,eid,a)
        if e['status']!='reviewed':fail('Lead review required before release.')
        if not x.approve:
            d.execute("UPDATE engagements SET status='returned',comment=? WHERE id=?",(x.comment,eid));event(d,a,'gate1_release_returned',eid,x.model_dump());return {'status':'returned'}
        from .change_requests import clear_for_handoff
        clear_for_handoff(d,e)
        fs=json.loads(e['report'])['findings'];selected=set(json.loads(e['approved_ids']));current=docs(d)
        for f in fs:
            if f['id'] in selected and f['policy']['doc_id'] not in current:fail('Policy status changed. Return and rerun the affected control.')
        rid=eid;m,p=usage(d,eid)
        d.execute('INSERT INTO runs VALUES(?,?,?,?,?,?,?,?,?,?)',(rid,eid,e['junior'],e['controls'],e['quarter'],m//60,p//100,'approved',e['report'],now()))
        opened=0
        for f in fs:
            if f['id'] not in selected:continue
            tid='FND-'+f['fingerprint'][:12].upper()
            cur=d.execute('INSERT INTO tickets(id,run_id,fingerprint,dept,finding,status,updated) VALUES(?,?,?,?,?,?,?) ON CONFLICT(fingerprint) DO NOTHING',(tid,rid,f['fingerprint'],f['dept'],dumps(f),'open',now()))
            if cur.rowcount:opened+=1;event(d,a,'ticket_opened',tid,{'run':rid})
        d.execute("UPDATE engagements SET status='released',comment=? WHERE id=?",(x.comment,eid));event(d,a,'gate1_released',eid,{'comment':x.comment,'tickets_opened':opened,'released_minutes':e['estimate_minutes']-m,'released_paise':e['estimate_paise']-p,'accepted_ids':sorted(selected)})
    return {'status':'released','tickets_opened':opened}
@router.post('/{eid}/cancel')
def cancel(eid:str,x:Cancel,a=Depends(actor)):
    role(a,'chief_audit_executive')
    if not x.confirm:fail('Explicit cancellation confirmation is required.',422)
    with state(True) as d:
        e=get(d,eid,a)
        if not x.approve or e['status'] not in ('proposed',*ACTIVE):fail('Only unreleased engagements can be cancelled.')
        from .change_requests import pending
        if pending(d,eid):fail('Resolve pending change requests before cancelling.')
        d.execute("UPDATE engagements SET status='cancelled',comment=? WHERE id=?",(x.comment,eid));event(d,a,'engagement_cancelled',eid,x.model_dump())
    return {'status':'cancelled'}
