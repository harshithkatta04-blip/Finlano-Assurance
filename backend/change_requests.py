"""Auditable resource, scope and staffing amendments. No implicit approvals."""
import json
from typing import Literal
from fastapi import APIRouter, Depends
from pydantic import Field
from .security import actor, role
from .store import state, now, dumps, event
from .engagements import Input, ACTIVE, RATES, get, usage, resources, fail, validate_keys
from .validation import DecisionText
from . import config as cfg

router = APIRouter(prefix='/api/engagements')
SCHEMA = ["""CREATE TABLE IF NOT EXISTS engagement_requests(
 id TEXT PRIMARY KEY, engagement TEXT NOT NULL REFERENCES engagements(id),
 requester TEXT NOT NULL REFERENCES users(id), requester_role TEXT NOT NULL,
 kind TEXT NOT NULL, payload TEXT NOT NULL, reason TEXT NOT NULL,
 status TEXT NOT NULL, decision TEXT, decided_by TEXT, approved TEXT,
 created TEXT NOT NULL, updated TEXT NOT NULL)"""]

class Request(Input):
    request_key: str = Field(min_length=12, max_length=80, pattern=r'^[a-zA-Z0-9_-]+$')
    kind: Literal['resources','scope','reassignment']
    reason: DecisionText = Field(min_length=12,max_length=1000)
    extra_minutes: int = Field(default=0,ge=0,le=36000)
    worked_minutes: int = Field(default=0,ge=0,le=720)
    controls: list[str] = Field(default_factory=list,max_length=9)
    assignment: Literal['junior','lead'] | None = None

class Resolution(Input):
    approve: bool
    comment: DecisionText = Field(min_length=12,max_length=1000)
    approved_minutes: int = Field(default=0,ge=0,le=36000)
    replacement: str | None = Field(default=None,max_length=80)

def cost(minutes, role_name):
    return (minutes * RATES[role_name] * 100 + 30)//60

def serialize(row):
    r=dict(row)
    r['payload']=json.loads(r['payload'])
    r['approved']=json.loads(r['approved']) if r['approved'] else None
    return r

def pending(d,eid):
    return d.execute("SELECT id FROM engagement_requests WHERE engagement=? AND status='pending'",(eid,)).fetchone()

def clear_for_handoff(d,e):
    if pending(d,e['id']): fail('Resolve pending change requests before handoff or release.')
    m,p=usage(d,e['id'])
    if m>e['estimate_minutes'] or p>e['estimate_paise']:
        fail('Actual effort exceeds authorization. Reconcile the allocation before handoff or release.')

def no_jobs(d,eid):
    if d.execute("SELECT id FROM audit_jobs WHERE engagement=? AND status IN ('queued','running')",(eid,)).fetchone():
        fail('Wait for running or queued tests before changing scope or staffing.')

@router.get('/{eid}/requests')
def list_requests(eid:str,a=Depends(actor)):
    role(a,'chief_audit_executive','junior_auditor','lead_auditor')
    with state() as d:
        get(d,eid,a)
        return [serialize(r) for r in d.execute('SELECT * FROM engagement_requests WHERE engagement=? ORDER BY created DESC,id DESC',(eid,)).fetchall()]

@router.post('/{eid}/requests')
def create_request(eid:str,x:Request,a=Depends(actor)):
    role(a,'junior_auditor','lead_auditor')
    with state(True) as d:
        e=get(d,eid,a)
        payload=x.model_dump(exclude={'request_key','kind','reason'})
        old=d.execute('SELECT * FROM engagement_requests WHERE id=?',(x.request_key,)).fetchone()
        if old:
            if (old['engagement'],old['requester'],old['kind'],old['payload'],old['reason'])!=(eid,a['id'],x.kind,dumps(payload),x.reason):fail('Request key already used.')
            return serialize(old)
        if e['status'] not in ACTIVE or e['quarter']!=cfg.QUARTER:fail('Changes require an open engagement in the active quarter.')
        if pending(d,eid):fail('Resolve the existing change request first.')
        if x.kind=='resources':
            if not x.extra_minutes or x.worked_minutes>x.extra_minutes or x.controls or x.assignment:fail('Enter additional time and any time already worked (within the requested minutes).',422)
            if x.worked_minutes:
                # Actual time is a fact, not an approval. Preserve it even if the request is rejected.
                effort_id='overrun:'+x.request_key
                d.execute('INSERT INTO effort VALUES(?,?,?,?,?,?,?)',(effort_id,eid,a['id'],x.worked_minutes,cost(x.worked_minutes,a['role']),x.reason,now()))
                event(d,a,'unplanned_effort_recorded',eid,{'minutes':x.worked_minutes,'paise':cost(x.worked_minutes,a['role']),'request':x.request_key})
        elif x.kind=='scope':
            validate_keys(x.controls)
            if not x.controls or set(x.controls)&set(json.loads(e['controls'])) or x.extra_minutes or x.worked_minutes or x.assignment:fail('Select new catalog controls only.',422)
            no_jobs(d,eid)
        else:
            if not x.assignment or x.extra_minutes or x.worked_minutes or x.controls:fail('Choose the assignment that needs replacement.',422)
            no_jobs(d,eid)
        t=now()
        d.execute('INSERT INTO engagement_requests VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',(x.request_key,eid,a['id'],a['role'],x.kind,dumps(payload),x.reason,'pending',None,None,None,t,t))
        event(d,a,'engagement_change_requested',eid,{'request':x.request_key,'kind':x.kind,'payload':payload,'reason':x.reason})
        return serialize(d.execute('SELECT * FROM engagement_requests WHERE id=?',(x.request_key,)).fetchone())

@router.post('/{eid}/requests/{rid}/decide')
def decide(eid:str,rid:str,x:Resolution,a=Depends(actor)):
    role(a,'chief_audit_executive')
    with state(True) as d:
        e=get(d,eid,a)
        row=d.execute('SELECT * FROM engagement_requests WHERE id=? AND engagement=?',(rid,eid)).fetchone()
        if not row:fail('Change request not found.',404)
        r=serialize(row)
        if r['status']!='pending':fail('Request already resolved.')
        if e['status'] not in ACTIVE or e['quarter']!=cfg.QUARTER:fail('Engagement is no longer eligible for amendments.')
        p=r['payload']; approved={}
        if x.approve:
            if r['kind']=='resources':
                n=x.approved_minutes
                if not 0<n<=p['extra_minutes'] or x.replacement:fail('Approve a positive amount at or below the requested time.',422)
                m,c=usage(d,eid); extra=cost(n,r['requester_role'])
                # Capacity changes by the incremental *unspent* reservation, not already recorded actual.
                dm=max(0,e['estimate_minutes']+n-m)-max(0,e['estimate_minutes']-m)
                dp=max(0,e['estimate_paise']+extra-c)-max(0,e['estimate_paise']-c)
                b=resources(d)
                if dm>max(0,b['available_minutes']) or dp>max(0,b['available_paise']):fail('Insufficient unallocated quarterly capacity.')
                d.execute('UPDATE engagements SET estimate_minutes=estimate_minutes+?,estimate_paise=estimate_paise+? WHERE id=?',(n,extra,eid))
                approved={'minutes':n,'paise':extra}
            elif r['kind']=='scope':
                if x.approved_minutes or x.replacement:fail('Unexpected approval fields.',422)
                no_jobs(d,eid); keys=sorted(set(json.loads(e['controls']))|set(p['controls']));validate_keys(keys)
                d.execute("UPDATE engagements SET controls=?,status='returned',report=NULL,approved_ids='[]' WHERE id=?",(dumps(keys),eid))
                approved={'controls':p['controls']}
            else:
                no_jobs(d,eid)
                col=p['assignment']; target_role={'junior':'junior_auditor','lead':'lead_auditor'}[col]
                if x.approved_minutes or not x.replacement or x.replacement in (e['junior'],e['lead']) or not d.execute('SELECT id FROM users WHERE id=? AND role=? AND active=1',(x.replacement,target_role)).fetchone():fail('Choose a different active auditor with the required role.',422)
                d.execute(f"UPDATE engagements SET {col}=?,status='returned',report=NULL,approved_ids='[]' WHERE id=?",(x.replacement,eid))
                approved={'assignment':col,'replacement':x.replacement}
        elif x.approved_minutes or x.replacement:
            fail('Do not provide approval fields when declining.',422)
        status='rejected' if not x.approve else ('partial' if r['kind']=='resources' and x.approved_minutes<p['extra_minutes'] else 'approved')
        d.execute('UPDATE engagement_requests SET status=?,decision=?,decided_by=?,approved=?,updated=? WHERE id=?',(status,x.comment,a['id'],dumps(approved),now(),rid))
        event(d,a,'engagement_change_'+status,eid,{'request':rid,'approved':approved,'comment':x.comment})
        return serialize(d.execute('SELECT * FROM engagement_requests WHERE id=?',(rid,)).fetchone())
