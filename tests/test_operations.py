import unittest,uuid,sqlite3
from pathlib import Path
from unittest.mock import patch
import test_system as base
from test_system import PWD
from backend import config as cfg
from backend.store import state
from backend.security import password_hash
from backend.jobs import claim,perform,run_once
from backend.backup import create,verify,restore
class OperationsTests(unittest.TestCase):
    setUp=base.SystemTests.setUp
    tearDown=base.SystemTests.tearDown
    client=base.SystemTests.client
    plan=base.SystemTests.plan
    decision=base.SystemTests.decision
    def setup_job(self):
        cae=self.client('E-1304');jr=self.client('E-0010');p=self.plan(cae,['vendor_sod'])
        self.assertEqual(cae.post(p+'/gate0',json=self.decision).status_code,200)
        payload={'query':'vendor maker checker','request_key':uuid.uuid4().hex}
        r=jr.post(p+'/jobs',json=payload)
        self.assertEqual(r.status_code,202,r.text)
        return cae,jr,p,payload,r.json()
    def test_admin_isolation(self):
        with state(True) as d:d.execute('INSERT INTO users(id,name,role,dept,password) VALUES(?,?,?,?,?)',('E-9000','Ops','platform_admin','OPS',password_hash(PWD)))
        admin=self.client('E-9000');jr=self.client('E-0010')
        for path in ('/api/overview','/api/engagements','/api/catalog','/api/tickets','/api/runs','/api/events','/api/security','/api/policies','/api/waivers','/api/drafts/plan'):
            self.assertEqual(admin.get(path).status_code,403,path)
        self.assertEqual(jr.get('/api/operations').status_code,403)
        r=admin.get('/api/operations');self.assertEqual(r.status_code,200,r.text);self.assertEqual(r.json()['checks']['database'],'healthy')
    def test_unavailable_state_and_source(self):
        c=self.client('E-1304')
        with patch.object(cfg,'STATE',Path(self.temp.name)):
            self.assertEqual(c.get('/api/live').status_code,200)
            self.assertEqual(c.get('/api/health').status_code,503)
            r=c.get('/api/overview');self.assertEqual(r.status_code,503);self.assertIn('X-Request-ID',r.headers)
        with patch.object(cfg,'SOURCE',Path(self.temp.name)/'nonexistent.db'):
            self.assertEqual(c.get('/api/ready').status_code,503)
        self.assertEqual(c.get('/api/ready').status_code,200)
    def test_queue_crash_before_and_after_commit(self):
        cae,jr,p,payload,j=self.setup_job()
        self.assertEqual(jr.post(p+'/jobs',json=payload).json()['id'],j['id'])
        self.assertEqual(jr.post(p+'/jobs',json={**payload,'request_key':uuid.uuid4().hex}).status_code,409)
        other=self.client('E-JUNIOR2');self.assertEqual(other.get(p+'/jobs').status_code,404)
        self.assertEqual(cae.post(p+'/jobs',json=payload).status_code,403)
        first=claim('crashed-before');self.assertEqual(first['id'],j['id'])
        with state(True) as d:d.execute('UPDATE audit_jobs SET lease_until=0 WHERE id=?',(j['id'],))
        second=claim('crashed-after');tid=perform(second);self.assertTrue(tid)
        self.assertEqual(jr.post(p+'/submit',json=self.decision).status_code,409)
        with state(True) as d:d.execute('UPDATE audit_jobs SET lease_until=0 WHERE id=?',(j['id'],))
        self.assertTrue(run_once('recovered'))
        status=jr.get(p+'/jobs/'+j['id']).json();self.assertEqual(status['status'],'succeeded');self.assertEqual(status['result_id'],tid);self.assertEqual(status['attempts'],3)
        detail=jr.get(p).json();self.assertEqual(detail['test_count'],1);self.assertEqual(detail['actual_minutes'],0)
    def test_worker_retry_and_scope(self):
        cae,jr,p,payload,j=self.setup_job()
        with patch('backend.jobs.perform',side_effect=RuntimeError('simulated')):
            for _ in range(3):self.assertTrue(run_once('worker'))
        r=jr.get(p+'/jobs/'+j['id']).json();self.assertEqual(r['status'],'failed');self.assertEqual(r['attempts'],3)
        self.assertEqual(jr.post(p+'/jobs',json={'controls':['mfa'],'request_key':uuid.uuid4().hex}).status_code,403)
        self.assertEqual(jr.post(p+'/jobs',json={**payload,'query':'hhhh','request_key':uuid.uuid4().hex}).status_code,422)
        self.assertEqual(jr.post(p+'/jobs',json={**payload,'request_key':uuid.uuid4().hex}).status_code,202)
        self.assertTrue(run_once('worker'));self.assertEqual(jr.get(p).json()['test_count'],1)
    def test_mfa_enrollment_and_replay(self):
        import time
        from backend.mfa import enroll,confirm,code
        previous=self.client('E-0010');seed=enroll('E-0010')
        base=int(time.time())//30
        with patch('backend.mfa.time.time',return_value=base*30):
            confirm('E-0010',code(seed,base))
            self.assertEqual(previous.get('/api/me').status_code,401)
            c=self.client();payload={'id':'E-0010','password':PWD}
            self.assertEqual(c.post('/api/login',json=payload).json()['detail'],'Verification code required.')
            self.assertEqual(c.post('/api/login',json={**payload,'otp':code(seed,base)}).status_code,401)
        with patch('backend.mfa.time.time',return_value=(base+1)*30):
            otp=code(seed,base+1)
            self.assertEqual(c.post('/api/login',json={**payload,'otp':otp}).status_code,200)
            self.assertEqual(c.post('/api/login',json={**payload,'otp':otp}).status_code,401)
        with state() as d:self.assertNotIn(seed,d.execute('SELECT seed FROM mfa WHERE actor=?',('E-0010',)).fetchone()['seed'])
    def test_backup_restore(self):
        cae,jr,p,payload,j=self.setup_job();run_once('worker')
        target=create(Path(self.temp.name)/'backups');self.assertTrue(verify(target));dest=Path(self.temp.name)/'recovered.db'
        restore(target,dest)
        with patch.object(cfg,'STATE',dest):
            with state() as d:
                self.assertEqual(d.execute('SELECT COUNT(*) AS n FROM sessions').fetchone()['n'],0)
                self.assertEqual(d.execute('SELECT COUNT(*) AS n FROM engagement_tests').fetchone()['n'],1)
                self.assertEqual(d.execute('SELECT status FROM audit_jobs').fetchone()['status'],'succeeded')
        with self.assertRaises(FileExistsError):restore(target,dest)
        with target.open('ab') as f:f.write(b'corrupt')
        with self.assertRaises(ValueError):verify(target)
if __name__=='__main__':unittest.main()
