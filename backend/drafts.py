"""Private per-account form drafts. No draft content is sent to inference or browser storage."""
import json,re
from typing import Any
from fastapi import APIRouter,Depends,HTTPException
from pydantic import BaseModel,Field,ConfigDict
from .security import actor,role
from .store import state,dumps,now
router=APIRouter(prefix='/api/drafts')
class Draft(BaseModel):
    model_config=ConfigDict(extra='forbid')
    owner:str=Field(max_length=40)
    values:dict[str,Any]=Field(max_length=18)
def authorize(form,a):
    allowed={'plan':('chief_audit_executive',),'engagement':('chief_audit_executive','junior_auditor','lead_auditor'),
             'ticket':('business_manager','lead_auditor'),'review':('business_manager','lead_auditor','compliance_officer'),
             'copilot':('lead_auditor','junior_auditor'),'change':('chief_audit_executive','lead_auditor','junior_auditor')}
    prefix=form.split(':')[0]
    if not re.fullmatch(r'[a-z]+(?::[A-Za-z0-9_-]{1,50}){0,2}',form) or prefix not in allowed:raise HTTPException(422,'Invalid draft form.')
    role(a,*allowed[prefix])
    parts=form.split(':')
    if prefix in ('plan','copilot'):
        if len(parts)!=1:raise HTTPException(422,'Invalid draft form.')
        return prefix
    if len(parts)!=(3 if prefix=='review' else 2):raise HTTPException(422,'Invalid draft form.')
    with state() as d:
        if prefix in ('engagement','change'):
            e=d.execute('SELECT junior,lead FROM engagements WHERE id=?',(parts[1],)).fetchone()
            if not e or (a['role']=='junior_auditor' and e['junior']!=a['id']) or (a['role']=='lead_auditor' and e['lead']!=a['id']):raise HTTPException(404,'Engagement not found.')
        elif prefix=='review' and parts[2]=='waiver':
            role(a,'compliance_officer')
            if not d.execute('SELECT id FROM waivers WHERE id=?',(parts[1],)).fetchone():raise HTTPException(404,'Exception not found.')
        else:
            if prefix=='review' and parts[2] not in ('witness','gate2'):raise HTTPException(422,'Invalid review form.')
            t=d.execute('SELECT t.dept,e.lead FROM tickets t JOIN engagements e ON t.run_id=e.id WHERE t.id=?',(parts[1],)).fetchone()
            if not t or (a['role']=='business_manager' and t['dept']!=a['dept']) or (a['role']=='lead_auditor' and t['lead']!=a['id']):raise HTTPException(404,'Finding not found.')
            if prefix=='review':role(a,'business_manager' if parts[2]=='witness' else 'lead_auditor')
    return prefix

SHAPES={
 'plan':{'title':str,'objective':str,'scope':list,'jr':str,'ld':str,'estimate':int,'cost':int,'showPlan':bool,'topic':str},
 'engagement':{'minutes':int,'description':str,'comment':str,'query':str,'accepted':list},
 'ticket':{'value':str,'summary':str,'expiry':str,'waiver':bool},
 'review':{'comment':str},
 'copilot':{'query':str},
 'change':{'kind':str,'minutes':int,'worked':int,'controls':list,'assignment':str,'reason':str,'key':str,'comment':str,'approved':int,'replacement':str},
}
def check_shape(prefix,values):
    shape=SHAPES[prefix]
    for key,val in values.items():
        if key not in shape or type(val) is not shape[key]:raise HTTPException(422,'Draft contains an invalid field.')
        if isinstance(val,str) and len(val)>2000:raise HTTPException(422,'Draft field is too long.')
        if isinstance(val,list) and (len(val)>500 or any(type(v) is not str or len(v)>120 for v in val)):raise HTTPException(422,'Draft selection is invalid.')
@router.get('/{form}')
def read(form:str,a=Depends(actor)):
    authorize(form,a)
    with state() as d:r=d.execute('SELECT payload,updated FROM drafts WHERE actor=? AND form=?',(a['id'],form)).fetchone()
    return {'owner':a['id'],'values':json.loads(r['payload']) if r else {},'updated':r['updated'] if r else None}
@router.put('/{form}')
def write(form:str,x:Draft,a=Depends(actor)):
    prefix=authorize(form,a)
    check_shape(prefix,x.values)
    if x.owner!=a['id']:raise HTTPException(403,'Sign-in changed; draft was not saved.')
    payload=dumps(x.values)
    if len(payload.encode())>16000:raise HTTPException(422,'Draft is too large.')
    # Form content has bounded size; only the owning user can retrieve it.
    with state(True) as d:
        d.execute('INSERT INTO drafts VALUES(?,?,?,?) ON CONFLICT(actor,form) DO UPDATE SET payload=excluded.payload,updated=excluded.updated',(a['id'],form,payload,now()))
    return {'saved':True}
@router.delete('/{form}')
def clear(form:str,a=Depends(actor)):
    authorize(form,a)
    with state(True) as d:d.execute('DELETE FROM drafts WHERE actor=? AND form=?',(a['id'],form))
    return {'ok':True}
