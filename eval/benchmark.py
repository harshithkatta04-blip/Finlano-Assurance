"""Offline synthetic-trap benchmark. Never deploy clean_grc.db in the runtime container."""
import json,time
from pathlib import Path
from backend.controls import CATALOG,run_controls,active_policies
from backend.store import source,initialize,sha
from backend import config as cfg
def evaluate():
    # Independent oracle from the documented planted row positions; confirm paired clean IDs.
    clean=Path(__file__).with_name('clean_grc.db');expected=set()
    specifications=[
        ('vendor_sod','vendor_approvals','approval_id',[1,5,19,44,88,120],'approved_by'),
        ('filing_sod','regulatory_filings','filing_id',[0,12,35,96],'reviewed_by'),
        ('soc2','vendor_contracts','contract_id',[1,14,33,72],'soc2_expiry_date'),
        ('dpa','vendor_contracts','contract_id',[4,21,50,99],'dpa_signed'),
        ('incident','security_incidents','incident_id',[1,15,42,77,110,4,63,140],'reported_to_reg_at'),
        ('mfa','access_logs','log_id',range(0,10000,400),'mfa_enabled'),
        ('late_filing','regulatory_filings','filing_id',[2,18,47,102,119],'status'),
        ('retention','transactions_sample','txn_id',range(9,15000,600),'retention_verified')]
    with source(clean) as c,source() as m:
        for rule,table,pk,positions,field in specifications:
            cr=c.execute(f'SELECT {pk},{field} FROM {table} ORDER BY rowid').fetchall()
            mr=m.execute(f'SELECT {pk},{field} FROM {table} ORDER BY rowid').fetchall()
            for i in positions:
                assert cr[i][pk]==mr[i][pk] and cr[i][field]!=mr[i][field],(table,i)
                expected.add((rule,table,str(cr[i][pk])))
        for table,start in [('vendor_approvals',200),('vendor_contracts',200),('control_tests',170),('audit_findings',100)]:
            ids=m.execute(f'SELECT rowid FROM {table} ORDER BY rowid').fetchall()
            for i in range(start,start+3):expected.add(('foreign_keys',table,str(ids[i][0])))
    before=sha(cfg.SOURCE.read_bytes());start=time.perf_counter()
    out=run_controls(list(CATALOG),policy_docs=active_policies());elapsed=(time.perf_counter()-start)*1000
    predicted={(f['control'],f['table'],f['record_id']) for f in out['findings']}
    baseline=run_controls(list(CATALOG),path=clean,policy_docs=active_policies())
    tp=len(predicted&expected);fp=len(predicted-expected);fn=len(expected-predicted)
    precision=tp/(tp+fp);recall=tp/(tp+fn)
    return {'scope':'Seeded synthetic anomaly detection, not real-world compliance accuracy','expected':len(expected),'predicted':len(predicted),'tp':tp,'fp':fp,'fn':fn,'precision':precision,'recall':recall,'f1':2*precision*recall/(precision+recall),'clean_twin_detections':baseline['total'],'policy_backed':out['policy_count'],'observations':out['observation_count'],'active_v2_documents':len(active_policies()),'invalid_policy_citations':sum(f['policy']['doc_id'] not in active_policies() for f in out['findings'] if f['policy']),'source_unchanged':before==sha(cfg.SOURCE.read_bytes()),'elapsed_ms':round(elapsed,2),'false_positive_keys':sorted(predicted-expected),'false_negative_keys':sorted(expected-predicted),'control_counts':out['stats']}
if __name__=='__main__':
    initialize();print(json.dumps(evaluate(),indent=2))
