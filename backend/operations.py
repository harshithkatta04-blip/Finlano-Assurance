"""Minimal operational telemetry. No audit payloads, identities or credentials."""
import logging, time, threading, uuid, math
from collections import deque
from fastapi import APIRouter,Depends
from .store import state,source
from .security import actor,role
from . import config as cfg
router=APIRouter(prefix='/api')
samples=deque(maxlen=2000); incidents=deque(maxlen=30); lock=threading.Lock()
started=time.monotonic()
def readiness():
    checks={}
    try:
        with state() as d:
            for table in ('users','engagements','audit_jobs','budget'):
                d.execute('SELECT 1 FROM '+table+' LIMIT 1').fetchone()
        checks['database']='healthy'
    except Exception:checks['database']='unavailable'
    try:
        with source() as d:d.execute('SELECT 1 FROM employees LIMIT 1').fetchone()
        checks['source']='healthy'
    except Exception:checks['source']='unavailable'
    return checks
def record(route,method,status,ms,rid,error=None):
    if not route.startswith('/api/'):return
    with lock:
        samples.append((status,ms))
        if status>=500:incidents.append({'request_id':rid,'route':route,'status':status,'at':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'category':error or 'service_error'})
    logging.getLogger('finlano.http').info('request_id=%s method=%s route=%s status=%s duration_ms=%.1f',rid,method,route,status,ms)
@router.get('/operations')
def operations(a=Depends(actor)):
    role(a,'platform_admin')
    checks=readiness();counts={};workers=[];backup=None
    with state() as d:
        counts={r['status']:r['n'] for r in d.execute('SELECT status,COUNT(*) AS n FROM audit_jobs GROUP BY status').fetchall()}
        workers=[int(r['heartbeat']) for r in d.execute('SELECT heartbeat FROM worker_status WHERE heartbeat>?',(int(time.time())-120,)).fetchall()]
        b=d.execute('SELECT created,digest FROM backup_history ORDER BY created DESC LIMIT 1').fetchone()
        backup=dict(b) if b else None
    with lock:
        values=list(samples);recent=list(reversed(incidents))
    lat=sorted(v[1] for v in values)
    return {'checks':checks,'worker':{'active':sum(time.time()-t<100 for t in workers),'last_seen_seconds':round(time.time()-max(workers)) if workers else None},'jobs':{k:counts.get(k,0) for k in ('queued','running','succeeded','failed')},'requests':{'sample_count':len(values),'errors':sum(v[0]>=500 for v in values),'p95_ms':round(lat[max(0,math.ceil(len(lat)*.95)-1)],1) if lat else None},'uptime_seconds':round(time.monotonic()-started),'model':{'mode':cfg.MODE,'connectivity':'not_probed'},'last_verified_backup':backup,'incidents':recent}
