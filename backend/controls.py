"""Synthetic snapshot control rules. No free-form SQL or external transmission."""
from datetime import datetime, timedelta
from . import config as cfg
from .store import source,sha,dumps
import json
from pathlib import Path
# Policies used only when they really state the rule. Other checks are observations.
CATALOG={
 'vendor_sod':('Vendor maker-checker','vendor','D-PRC','High','POL-VRM-001-V2'),
 'soc2':('Expired SOC 2','vendor','D-PRC','High','POL-VRM-001-V2'),
 'dpa':('Missing DPA','vendor','D-PRC','Medium',None),
 'mfa':('Active administrator without MFA','privacy','D-SEC','High','POL-SEC-001-V2'),
 'incident':('Incident reporting delay','privacy','D-SEC','High','POL-SEC-001-V2'),
 'filing_sod':('Regulatory maker-checker','regulatory','D-FIN','High','POL-REG-001-V2'),
 'late_filing':('Late regulatory filing','regulatory','D-FIN','Medium',None),
 'retention':('Missing retention verification','regulatory','D-FIN','High','POL-REG-001-V2'),
 'foreign_keys':('Orphaned references','integrity','D-ENG','Medium',None),
}
KEYWORDS={'vendor_sod':('maker checker','self approval','self approve','segregation','vendor approval','vendor'), 'soc2':('soc 2','soc2','certification','vendor'), 'dpa':('dpa','data processing agreement','vendor'), 'mfa':('mfa','multi factor','admin','access'), 'incident':('incident','cert in','sla','reporting delay'), 'filing_sod':('regulatory maker','filing approval','segregation','regulatory','self approval','self approve'), 'late_filing':('late filing','filing timeliness','regulatory'), 'retention':('retention','pmla','aml','regulatory'), 'foreign_keys':('foreign key','orphan','integrity','data quality')}
FKS=[('employees','dept_id','departments','dept_id'),('employees','manager_id','employees','emp_id'),('departments','head_emp_id','employees','emp_id'),('vendor_approvals','vendor_id','vendors','vendor_id'),('vendor_approvals','created_by','employees','emp_id'),('vendor_approvals','approved_by','employees','emp_id'),('vendor_contracts','vendor_id','vendors','vendor_id'),('access_logs','emp_id','employees','emp_id'),('regulatory_obligations','owner_dept_id','departments','dept_id'),('regulatory_filings','obligation_id','regulatory_obligations','obligation_id'),('regulatory_filings','prepared_by','employees','emp_id'),('regulatory_filings','reviewed_by','employees','emp_id'),('controls','owner_dept_id','departments','dept_id'),('control_tests','control_id','controls','control_id'),('control_tests','auditor_id','employees','emp_id'),('audit_findings','test_id','control_tests','test_id'),('audit_findings','control_id','controls','control_id')]
def date(v):
    if not v:return None
    for fmt in ('%Y-%m-%d','%Y-%m-%d %H:%M','%Y-%m-%d %H:%M:%S','%d/%m/%Y','%d-%m-%Y','%d-%m-%y','%b %d, %Y','%B %d, %Y','%d %b %Y'):
        try:return datetime.strptime(str(v),fmt)
        except ValueError:pass
    return None
def snapshot():
    with source() as c:
        tables=[r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        return {'tables':len(tables),'records':sum(c.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for t in tables),'employees':c.execute('SELECT COUNT(*) FROM employees').fetchone()[0],'departments':[dict(r) for r in c.execute('SELECT dept_id,name FROM departments ORDER BY name')],'as_of':cfg.AS_OF}
def policies():
    from .store import state
    with state() as d:overrides={r['doc_id']:r['status'] for r in d.execute('SELECT * FROM policy_status').fetchall()}
    out=[]
    for p in sorted((cfg.ROOT/'data/policies').glob('*.json')):
        doc=json.loads(p.read_text());doc['status']=overrides.get(doc['doc_id'],doc['status']);out.append(doc)
    return out
def active_policies():
    return {p['doc_id']:p for p in policies() if p['version']=='V2' and p['status']=='active' and p['effective_date']<=cfg.AS_OF}
def run_controls(keys,path=None, policy_docs=None):
    findings=[]; stats=[]; today=date(cfg.AS_OF)
    docs=active_policies() if policy_docs is None else policy_docs
    def add(key,table,pk,row,backed=True,reason=''):
        title,domain,dept,severity,pid=CATALOG[key]
        record=dict(row);ref=str(record[pk]);pid=pid if backed and pid in docs else None
        fingerprint=sha(dumps([key,table,ref,reason]));findings.append({'id':fingerprint[:16],'fingerprint':fingerprint,'control':key,'title':title,'domain':domain,'dept':dept,'severity':severity,'table':table,'record_id':ref,'evidence':record,'policy':docs[pid] if pid else None,'kind':'policy_finding' if pid else 'observation','reason':reason,'evidence_hash':sha(dumps(record))})
    with source(path) as c:
        for k in keys:
            start=len(findings); scanned=0
            if k in ('vendor_sod','filing_sod'):
                t,pk,m,a=('vendor_approvals','approval_id','created_by','approved_by') if k=='vendor_sod' else ('regulatory_filings','filing_id','prepared_by','reviewed_by')
                rows=c.execute(f'SELECT {pk},{m},{a} FROM {t}').fetchall();scanned=len(rows)
                for r in rows:
                    if r[m] and r[m]==r[a]:add(k,t,pk,r,reason='Maker equals checker')
            elif k in ('soc2','dpa'):
                rows=c.execute('SELECT c.contract_id,c.vendor_id,c.soc2_expiry_date,c.dpa_signed,c.status,v.risk_tier FROM vendor_contracts c LEFT JOIN vendors v ON v.vendor_id=c.vendor_id').fetchall();scanned=len(rows)
                for r in rows:
                    if k=='soc2':
                        dt=date(r['soc2_expiry_date'])
                        if dt is None:add(k,'vendor_contracts','contract_id',r,False,'Unparseable expiry')
                        elif dt.date()<today.date():add(k,'vendor_contracts','contract_id',r,r['risk_tier']=='Critical','Expired on snapshot date')
                    elif r['dpa_signed']!=1:add(k,'vendor_contracts','contract_id',r,False,'DPA not confirmed; supplied policy lacks DPA clause')
            elif k=='mfa':
                rows=c.execute('SELECT log_id,emp_id,system_name,access_level,mfa_enabled,revoked_date FROM access_logs').fetchall();scanned=len(rows)
                for r in rows:
                    if r['access_level'].lower()=='admin' and not r['revoked_date'] and r['mfa_enabled']!=1:add(k,'access_logs','log_id',r,reason='Active administrator without MFA')
            elif k=='incident':
                rows=c.execute('SELECT incident_id,system_name,severity,detected_at,reported_to_reg_at FROM security_incidents').fetchall();scanned=len(rows)
                cutoff=today+timedelta(days=1)
                for r in rows:
                    det,rep=date(r['detected_at']),date(r['reported_to_reg_at'])
                    if not det or (r['reported_to_reg_at'] and not rep) or (rep and rep<det):add(k,'security_incidents','incident_id',r,False,'Unusable incident timestamps')
                    elif (rep or cutoff)-det>timedelta(hours=6):add(k,'security_incidents','incident_id',r,r['severity'] in ('Critical','High'),'Reporting time exceeds 6 hours')
            elif k=='late_filing':
                rows=c.execute('SELECT filing_id,obligation_id,period,filed_date,status FROM regulatory_filings').fetchall();scanned=len(rows)
                for r in rows:
                    if 'late' in r['status'].lower():add(k,'regulatory_filings','filing_id',r,False,'Source status reports late filing')
            elif k=='retention':
                rows=c.execute('SELECT txn_id,aml_flagged,retention_verified FROM transactions_sample').fetchall();scanned=len(rows)
                for r in rows:
                    if r['retention_verified']!=1:add(k,'transactions_sample','txn_id',r,r['aml_flagged']==1,'Retention verification missing')
            elif k=='foreign_keys':
                for t,col,parent,pcol in FKS:
                    scanned+=c.execute(f'SELECT COUNT(*) FROM {t} WHERE {col} IS NOT NULL').fetchone()[0]
                    for r in c.execute(f'SELECT c.rowid AS record_row,c.{col} AS invalid_value FROM {t} c LEFT JOIN {parent} p ON c.{col}=p.{pcol} WHERE c.{col} IS NOT NULL AND p.{pcol} IS NULL'):
                        add(k,t,'record_row',r,False,f'{col} references missing {parent}.{pcol}')
            stats.append({'control':k,'checks':scanned,'violations':len(findings)-start})
    return {'findings':findings,'stats':stats,'total':len(findings),'policy_count':sum(f['kind']=='policy_finding' for f in findings),'observation_count':sum(f['kind']=='observation' for f in findings),'as_of':cfg.AS_OF}
