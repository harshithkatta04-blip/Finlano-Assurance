import os,tempfile,unittest,uuid,json,concurrent.futures
from pathlib import Path
from unittest.mock import patch,MagicMock
from fastapi.testclient import TestClient
from backend import config as cfg
from backend.store import initialize,state,source,sha,dumps
from backend.security import password_hash
from backend.main import app
from backend.controls import CATALOG,run_controls,active_policies
from backend.agent import model_plan
PWD='LocalTest-Account-983!'
class SystemTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.patch=patch.multiple(cfg,STATE=Path(self.temp.name)/'state.db',DATABASE_URL='',SECRET='test-only-secret-long-enough-12345678901',MODE='disabled',SYNTHETIC=True)
        self.patch.start();initialize()
        people=[('E-1304','CAE','chief_audit_executive','D-AUD'),('E-2002','Executive','executive','D-SAL'),('E-JUNIOR2','Other junior','junior_auditor','D-AUD'),('E-LEAD2','Other lead','lead_auditor','D-AUD'),('E-0010','Junior','junior_auditor','D-AUD'),('E-0006','Lead','lead_auditor','D-AUD'),('E-0004','Manager','business_manager','D-PRC'),('E-WITNESS','Witness','business_manager','D-PRC'),('E-0002','Security','business_manager','D-SEC'),('E-0005','Compliance','compliance_officer','D-LGL')]
        with state(True) as d:
            for p in people:d.execute('INSERT INTO users(id,name,role,dept,password) VALUES(?,?,?,?,?)',(*p,password_hash(PWD)))
        self.clients=[]
    def tearDown(self):
        for c in self.clients:c.close()
        self.patch.stop();self.temp.cleanup()
    def client(self,eid=None):
        c=TestClient(app,headers={'X-Finlano':'1'});self.clients.append(c)
        if eid:self.assertEqual(c.post('/api/login',json={'id':eid,'password':PWD}).status_code,200)
        return c
    def run(self,*args,**kwargs):return super().run(*args,**kwargs)
    decision={'approve':True,'comment':'Independent evidence checked.'}
    def plan(self,cae,keys,minutes=360,cost=3500):
        r=cae.post('/api/engagements',json={'title':'Quarterly control review','objective':'Independent audit of selected controls','controls':keys,'junior':'E-0010','lead':'E-0006','estimate_minutes':minutes,'estimate_rupees':cost})
        self.assertEqual(r.status_code,200,r.text);return '/api/engagements/'+r.json()['id']
    def _tested(self,keys):
        cae=self.client('E-1304');jr=self.client('E-0010');lead=self.client('E-0006');p=self.plan(cae,keys)
        self.assertEqual(cae.post(p+'/gate0',json=self.decision).status_code,200)
        self.assertEqual(jr.post(p+'/execute',json={'controls':keys,'request_key':uuid.uuid4().hex}).status_code,200)
        self.assertEqual(jr.post(p+'/effort',json={'minutes':60,'description':'Evidence validation','request_key':uuid.uuid4().hex}).status_code,200)
        self.assertEqual(jr.post(p+'/submit',json=self.decision).status_code,200)
        return cae,jr,lead,p
    def released(self,keys):
        cae,jr,lead,p=self._tested(keys)
        ids=[f['id'] for f in lead.get(p).json()['report']['findings'] if f['policy']]
        self.assertEqual(lead.post(p+'/review',json={**self.decision,'approved_ids':ids}).status_code,200)
        r=cae.post(p+'/release',json=self.decision);self.assertEqual(r.status_code,200,r.text)
        return cae,jr,lead,p,r.json()
    def test_source_isolation_and_counts(self):
        h=sha(cfg.SOURCE.read_bytes())
        with source() as c:
            with self.assertRaises(Exception):c.execute('DELETE FROM employees WHERE 1=0')
        a=run_controls(list(CATALOG));b=run_controls(list(CATALOG));self.assertEqual(a,b);self.assertEqual(a['total'],93)
        self.assertEqual(sha(cfg.SOURCE.read_bytes()),h)
        self.assertEqual(sum(s['violations'] for s in a['stats'] if s['control']=='foreign_keys'),12)
        self.assertEqual(len(active_policies()),180)
        self.assertTrue(all(f['policy']['version']=='V2' and f['policy']['status']=='active' for f in a['findings'] if f['policy']))
    def test_auth_and_csrf(self):
        c=self.client();self.assertEqual(c.get('/api/overview').status_code,401)
        for path in ('/docs','/openapi.json','/backend/main.py','/REVIEWER-GUIDE.md','/.env'):
            self.assertEqual(c.get(path).status_code,404)
        self.assertEqual(c.get('/api/health').json(),{'status':'ok'})
        self.assertEqual(c.post('/api/login',headers={'X-Finlano':''},json={'id':'E-0010','password':PWD}).status_code,403)
        self.assertEqual(c.post('/api/login',json={'id':'E-0010','password':'wrong'}).status_code,401)
        self.assertEqual(c.post('/api/login',json={'id':'E-0010','password':PWD}).status_code,200)
        self.assertEqual(c.get('/api/me').json()['role'],'junior_auditor')
        self.assertEqual(c.post('/api/logout').status_code,200);self.assertEqual(c.get('/api/me').status_code,401)
    def test_requested_role_cannot_elevate_access(self):
        c = self.client()

        data = {
            'id': 'E-0010',
            'password': PWD
        }

        for wrong_role in (
            'chief_audit_executive',
            'platform_admin',
            'lead_auditor'
        ):
            r = c.post(
                '/api/login',
                json={**data, 'role': wrong_role}
            )

            self.assertEqual(r.status_code, 401)

            self.assertNotIn(
                'finlano_session', r.cookies
            )

            self.assertEqual(
                c.get('/api/me').status_code, 401
            )

        self.assertEqual(
            c.post(
                '/api/login',
                json={**data, 'role': 'unknown'}
            ).status_code,
            422
        )

        r = c.post(
            '/api/login',
            json={**data, 'role': 'junior_auditor'}
        )

        self.assertEqual(r.status_code, 200, r.text)

        self.assertEqual(
            c.get('/api/me').json()['role'],
            'junior_auditor'
        )

        self.assertEqual(
            c.get('/api/operations').status_code,
            403
        )
    def test_full_lifecycle_and_scope(self):
        cae=self.client('E-1304');jr=self.client('E-0010');lead=self.client('E-0006');mgr=self.client('E-0004');wit=self.client('E-WITNESS');sec=self.client('E-0002');cco=self.client('E-0005');other=self.client('E-JUNIOR2');otherlead=self.client('E-LEAD2');executive=self.client('E-2002')
        decision=self.decision
        self.assertIsNone(mgr.get('/api/overview').json()['budget'])
        self.assertEqual(mgr.post('/api/copilot',json={'query':'mfa'}).status_code,403)
        self.assertEqual(jr.post('/api/copilot',json={'query':'vendor maker checker'}).json()['report']['total'],6)
        self.assertEqual(jr.post('/api/runs',json={'controls':['vendor_sod'],'request_key':uuid.uuid4().hex}).status_code,409)
        p=self.plan(cae,['vendor_sod']);key=uuid.uuid4().hex;test={'controls':['vendor_sod'],'request_key':key}
        self.assertEqual(jr.post(p+'/execute',json=test).status_code,409)
        self.assertEqual(jr.post(p+'/gate0',json=decision).status_code,403)
        self.assertEqual(other.get(p).status_code,404);self.assertEqual(otherlead.get(p).status_code,404)
        self.assertEqual(cae.post(p+'/gate0',json=decision).status_code,200)
        b=cae.get('/api/engagements').json()['resources'];self.assertEqual(b['actual_minutes'],34560);self.assertEqual(b['reserved_minutes'],360)
        self.assertEqual(jr.post(p+'/execute',json={'controls':['mfa'],'request_key':uuid.uuid4().hex}).status_code,403)
        self.assertEqual(jr.post(p+'/execute-query',json={'query':'mfa','request_key':uuid.uuid4().hex}).status_code,403)
        r=jr.post(p+'/execute-query',json={'query':'vendor maker checker','request_key':key});self.assertEqual(r.status_code,200,r.text);self.assertEqual(jr.post(p+'/execute',json=test).json()['id'],r.json()['id'])
        self.assertEqual(cae.get('/api/engagements').json()['resources']['actual_minutes'],34560)
        self.assertEqual(jr.post(p+'/submit',json=decision).status_code,409)
        effort={'minutes':60,'description':'Evidence analysis','request_key':uuid.uuid4().hex}
        self.assertEqual(jr.post(p+'/effort',json=effort).status_code,200);self.assertEqual(jr.post(p+'/effort',json=effort).status_code,200)
        b=cae.get('/api/engagements').json()['resources'];self.assertEqual(b['actual_minutes'],34620);self.assertEqual(b['reserved_minutes'],300);self.assertEqual(b['available_minutes'],1080)
        self.assertEqual(jr.post(p+'/submit',json=decision).status_code,200)
        self.assertEqual(cae.post(p+'/release',json=decision).status_code,409)
        self.assertEqual(lead.post(p+'/review',json={**decision,'approve':False}).status_code,200)
        self.assertEqual(jr.get(p).json()['actual_minutes'],60)
        self.assertEqual(jr.post(p+'/submit',json=decision).status_code,200)
        fs=lead.get(p).json()['report']['findings'];ids=[f['id'] for f in fs if f['policy']]
        self.assertEqual(jr.post(p+'/review',json={**decision,'approved_ids':ids}).status_code,403)
        self.assertEqual(lead.post(p+'/review',json={**decision,'approved_ids':ids}).status_code,200)
        self.assertEqual(len(mgr.get('/api/tickets').json()),0)
        self.assertEqual(cae.post(p+'/release',json=decision).json()['tickets_opened'],6)
        self.assertEqual(cae.get('/api/engagements').json()['resources']['reserved_minutes'],0)
        self.assertEqual(executive.get(p).status_code,200);self.assertNotIn('report',executive.get(p).json());self.assertEqual(executive.get('/api/tickets').status_code,403)
        self.assertEqual(executive.post(p+'/cancel',json=decision).status_code,403)
        self.assertEqual(len(sec.get('/api/tickets').json()),0)
        t=mgr.get('/api/tickets').json()[0];tid=t['id'];path='/api/tickets/'+tid
        self.assertEqual(sec.post(path+'/proof',json={'corrected':{'approved_by':'E-0004'},'summary':'Corrective evidence for independent check.'}).status_code,404)
        bad=t['finding']['evidence']['created_by']
        self.assertEqual(mgr.post(path+'/proof',json={'corrected':{'approved_by':bad},'summary':'Corrective evidence for independent check.'}).status_code,422)
        with source() as db:newid=db.execute("SELECT emp_id FROM employees WHERE dept_id='D-PRC' AND status='Active' AND emp_id<>? LIMIT 1",(bad,)).fetchone()[0]
        self.assertEqual(mgr.post(path+'/proof',json={'corrected':{'approved_by':newid},'summary':'Corrective evidence for independent check.'}).json()['status'],'awaiting_witness')
        self.assertEqual(lead.post(path+'/gate2',json=decision).status_code,409)
        self.assertEqual(mgr.post(path+'/witness',json=decision).status_code,409)
        self.assertEqual(wit.post(path+'/witness',json=decision).json()['status'],'proof_review')
        self.assertEqual(cco.post(path+'/gate2',json=decision).status_code,403)
        self.assertEqual(lead.post(path+'/gate2',json=decision).json()['status'],'closed')
        self.assertEqual(lead.post(path+'/gate2',json=decision).status_code,409)
        logs=lead.get('/api/events').json();self.assertTrue(any(e['kind']=='gate2_closed' for e in logs))
        with state(True) as d:
            with self.assertRaises(Exception):d.execute("DELETE FROM events")
        self.assertEqual(self.released(['vendor_sod'])[-1]['tickets_opened'],0)
    def test_invalid_input_confirmation_and_draft_isolation(self):
        cae=self.client('E-1304');jr=self.client('E-0010');lead=self.client('E-0006')
        base={'title':'Quarterly vendor review','objective':'Review vendor controls and evidence','controls':['vendor_sod'],'junior':'E-0010','lead':'E-0006','estimate_minutes':360,'estimate_rupees':3000}
        for invalid in ('hhhhhhhh','hbvg hbhbhh','   ','asdf qwer zxcv','hello nice sunny day','test test test'):
            self.assertEqual(cae.post('/api/engagements',json={**base,'objective':invalid}).status_code,422,invalid)
        p=self.plan(cae,['vendor_sod'])
        for invalid in ('hhhhhhhh','hbvg hbhbhh','hello nice sunny day','test test test'):
            self.assertEqual(cae.post(p+'/gate0',json={'approve':True,'comment':invalid}).status_code,422,invalid)
            self.assertEqual(cae.post(p+'/cancel',json={'approve':True,'comment':invalid,'confirm':True}).status_code,422,invalid)
        self.assertEqual(cae.post(p+'/cancel',json=self.decision).status_code,422)
        self.assertEqual(cae.post(p+'/gate0',json={**self.decision,'approve':False}).status_code,422)
        self.assertEqual(cae.get(p).json()['status'],'proposed')
        self.assertEqual(cae.get('/api/engagements').json()['resources']['reserved_minutes'],0)
        self.assertEqual(cae.put('/api/drafts/plan',json={'owner':'E-1304','values':{'title':'Unsaved audit','objective':'Review vendor risk'}}).status_code,200)
        self.assertEqual(cae.get('/api/drafts/plan').json()['values']['title'],'Unsaved audit')
        self.assertEqual(jr.get('/api/drafts/plan').status_code,403)
        self.assertEqual(cae.put('/api/drafts/plan',json={'owner':'E-1304','values':{'scope':'not a list'}}).status_code,422)
        other=self.client('E-JUNIOR2')
        self.assertEqual(other.get('/api/drafts/engagement:'+p.split('/')[-1]).status_code,404)
        key='/api/drafts/engagement:'+p.split('/')[-1]
        self.assertEqual(jr.put(key,json={'owner':'E-0010','values':{'comment':'Review draft for junior'}}).status_code,200)
        self.assertEqual(lead.get(key).json()['values'],{})
        self.assertEqual(lead.put(key,json={'owner':'E-0010','values':{'comment':'Wrong identity'}}).status_code,403)
        self.assertEqual(jr.get(key).json()['values']['comment'],'Review draft for junior')
        self.assertEqual(jr.delete(key).status_code,200)
        self.assertEqual(jr.get(key).json()['values'],{})
        self.assertEqual(jr.post('/api/copilot',json={'query':'hhhhhhhh'}).status_code,422)
        self.assertEqual(cae.post('/api/engagements/suggest',json={'topic':'hhhhhhhh'}).status_code,422)
        rec=cae.post('/api/engagements/suggest',json={'topic':'Vendor maker checker'});self.assertEqual(rec.status_code,200)
        self.assertEqual(rec.json()['controls'],['vendor_sod'])
        self.assertEqual(cae.get(p).json()['status'],'proposed')
        self.assertEqual(jr.post('/api/engagements/suggest',json={'topic':'Vendor maker checker'}).status_code,403)
        self.assertEqual(cae.post(p+'/gate0',json=self.decision).status_code,200)
        self.assertEqual(jr.post(p+'/effort',json={'minutes':20,'description':'hhhhhhhh','request_key':uuid.uuid4().hex}).status_code,422)
        self.assertEqual(cae.get(p).json()['actual_minutes'],0)
    def test_invalid_remediation_notes(self):
        cae,jr,lead,p,_=self.released(['vendor_sod'])
        mgr=self.client('E-0004');witness=self.client('E-WITNESS');cco=self.client('E-0005')
        t=mgr.get('/api/tickets').json()[0];path='/api/tickets/'+t['id']
        self.assertEqual(mgr.post(path+'/proof',json={'corrected':{'approved_by':'E-0004'},'summary':'hhhhhhhhhhhhhhhhhhhhhh'}).status_code,422)
        self.assertEqual(mgr.post(path+'/waivers',json={'reason':'asdf qwer zxcv hhhhhhhhh','expires':'2027-01-31'}).status_code,422)
        self.assertEqual(mgr.get('/api/tickets').json()[0]['status'],'open')
    def test_concurrent_budget(self):
        c=self.client('E-1304');d=self.client('E-1304');p=self.plan(c,list(CATALOG),1000,9000);q=self.plan(d,list(CATALOG),1000,9000)
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:statuses=list(ex.map(lambda pair:pair[0].post(pair[1]+'/gate0',json=self.decision).status_code,[(c,p),(d,q)]))
        self.assertEqual(sorted(statuses),[200,409]);self.assertEqual(c.get('/api/engagements').json()['resources']['reserved_minutes'],1000)
    def test_cancel_and_observation_only(self):
        cae,jr,lead,p=self._tested(['dpa'])
        f=lead.get(p).json()['report']['findings'][0]
        self.assertEqual(lead.post(p+'/review',json={**self.decision,'approved_ids':[f['id']]}).status_code,422)
        self.assertEqual(lead.post(p+'/review',json={**self.decision,'approved_ids':[]}).status_code,200)
        self.assertEqual(cae.post(p+'/release',json=self.decision).json()['tickets_opened'],0)
        p=self.plan(cae,['mfa']);cae.post(p+'/gate0',json=self.decision)
        jr.post(p+'/effort',json={'minutes':30,'description':'Initial planning work','request_key':uuid.uuid4().hex})
        self.assertEqual(cae.post(p+'/cancel',json={**self.decision,'confirm':True}).status_code,200)
        b=cae.get('/api/engagements').json()['resources'];self.assertEqual(b['actual_minutes'],34650);self.assertEqual(b['reserved_minutes'],0)
    def test_zero_findings_and_resource_amendment(self):
        cae=self.client('E-1304');jr=self.client('E-0010');lead=self.client('E-0006')
        p=self.plan(cae,['mfa'],10,100)
        self.assertEqual(cae.post(p+'/gate0',json=self.decision).status_code,200)
        self.assertEqual(jr.post(p+'/effort',json={'minutes':20,'description':'Evidence review','request_key':uuid.uuid4().hex}).status_code,409)
        self.assertEqual(cae.post(p+'/estimate',json={'estimate_minutes':60,'estimate_rupees':700,'comment':'Authorize additional workload.'}).status_code,200)
        self.assertEqual(jr.post(p+'/effort',json={'minutes':20,'description':'Evidence review','request_key':uuid.uuid4().hex}).status_code,200)
        with patch('backend.engagements.run_controls',return_value={'findings':[],'stats':[{'control':'mfa','checks':100,'violations':0}],'total':0,'policy_count':0,'observation_count':0,'as_of':cfg.AS_OF}):
            self.assertEqual(jr.post(p+'/execute',json={'controls':['mfa'],'request_key':uuid.uuid4().hex}).status_code,200)
        self.assertEqual(jr.post(p+'/submit',json=self.decision).status_code,200)
        self.assertEqual(cae.post(p+'/release',json=self.decision).status_code,409)
        self.assertEqual(lead.post(p+'/review',json={**self.decision,'approved_ids':[]}).status_code,200)
        self.assertEqual(cae.post(p+'/release',json=self.decision).json()['tickets_opened'],0)
    def test_policy_lifecycle(self):
        cco=self.client('E-0005');jr=self.client('E-0010')
        self.assertEqual(jr.patch('/api/policies/POL-VRM-001-V2',json={'status':'superseded'}).status_code,403)
        self.assertEqual(cco.patch('/api/policies/POL-VRM-001-V1',json={'status':'active'}).status_code,422)
        self.assertEqual(cco.patch('/api/policies/POL-VRM-001-V2',json={'status':'superseded'}).status_code,200)
        self.assertEqual(run_controls(['vendor_sod'])['policy_count'],0)
    def test_gateway_mocked_outbound(self):
        from backend.education import answer
        with patch.object(cfg,'MODE','hybrid'),patch.dict(os.environ,{'EXTERNAL_LLM_ENABLED':'true','HYBRID_CLOUD_FOR_CATALOG':'true','CLOUD_LLM_KEY':'fake-test-key','CLOUD_LLM_MODEL':'test-model'}):
            with patch('backend.education.httpx.Client') as Client:
                mock=Client.return_value.__enter__.return_value
                mock.post.return_value.json.return_value={'choices':[{'message':{'content':'Multi-factor authentication uses independent factors.'}}]}
                result=answer('What is MFA?','E-0010')
                self.assertEqual(result['route'],'cloud')
                body=mock.post.call_args.kwargs['json']
                self.assertNotIn('E-0010',dumps(body))
                self.assertNotIn('What is MFA?',dumps(body))
                mock.reset_mock()
                self.assertIsNone(answer('What is MFA for employee E-0010?','E-0010'))
                self.assertEqual(model_plan(['mfa'],'Check admin MFA','E-0010')[1],'deterministic')
                mock.post.assert_not_called()
                mock.post.return_value.json.return_value={'choices':[{'message':{'content':'{"tools":["mfa"]}'}}]}
                self.assertEqual(model_plan(['mfa'],'Investigate administrator access','E-0010')[1],'private')
                self.assertIn('127.0.0.1',mock.post.call_args.args[0])
                mock.reset_mock()
                self.assertEqual(model_plan(['mfa'],'admin E-1024 password=confidential','E-0010')[1],'deterministic')
                mock.post.assert_not_called()
                mock.post.side_effect=OSError('offline')
                self.assertEqual(model_plan(['mfa'],'admin access','E-0010')[1],'deterministic')
                self.assertEqual(mock.post.call_count,1)
            with patch.object(cfg,'SYNTHETIC',False),patch('backend.education.httpx.Client') as Client:
                self.assertEqual(answer('What is MFA?','E-0010')['route'],'deterministic')
                Client.assert_not_called()

    def test_change_request_lifecycle(self):
        cae=self.client('E-1304');jr=self.client('E-0010');lead=self.client('E-0006');other=self.client('E-JUNIOR2')
        p=self.plan(cae,['mfa'],minutes=60,cost=500)
        self.assertEqual(cae.post(p+'/gate0',json=self.decision).status_code,200)
        q=p+'/requests'
        payload={'request_key':uuid.uuid4().hex,'kind':'resources','extra_minutes':60,'worked_minutes':10,'reason':'Additional evidence validation requires audit effort.'}
        r=jr.post(q,json=payload);self.assertEqual(r.status_code,200,r.text)
        self.assertEqual(jr.post(q,json=payload).status_code,200)
        self.assertEqual(cae.get(p).json()['actual_minutes'],10)
        form='/api/drafts/change:'+p.rsplit('/',1)[1]
        values={'kind':'resources','minutes':60,'worked':10,'reason':payload['reason']}
        self.assertEqual(jr.put(form,json={'owner':'E-0010','values':values}).status_code,200)
        self.assertEqual(jr.get(form).json()['values'],values)
        self.assertEqual(other.get(form).status_code,404)

        self.assertEqual(other.get(q).status_code,404)
        decision={'approve':True,'comment':'Approve partial allocation for evidence review.','approved_minutes':30}
        url=q+'/'+payload['request_key']+'/decide'
        self.assertEqual(lead.post(url,json=decision).status_code,403)
        r=cae.post(url,json=decision);self.assertEqual(r.status_code,200,r.text);self.assertEqual(r.json()['status'],'partial')
        self.assertEqual(cae.get(p).json()['estimate_minutes'],90)
        self.assertEqual(cae.post(url,json=decision).status_code,409)
        scope={'request_key':uuid.uuid4().hex,'kind':'scope','controls':['vendor_sod'],'reason':'Additional vendor control evidence requires scope extension.'}
        self.assertEqual(jr.post(q,json=scope).status_code,200)
        self.assertEqual(jr.post(p+'/submit',json=self.decision).status_code,409)
        self.assertEqual(cae.post(q+'/'+scope['request_key']+'/decide',json=self.decision).status_code,200)
        self.assertEqual(set(jr.get(p).json()['controls']),{'mfa','vendor_sod'})
        swap={'request_key':uuid.uuid4().hex,'kind':'reassignment','assignment':'junior','reason':'Audit workload requires an independent staffing replacement.'}
        self.assertEqual(jr.post(q,json=swap).status_code,200)
        self.assertEqual(cae.post(q+'/'+swap['request_key']+'/decide',json={**self.decision,'replacement':'E-JUNIOR2'}).status_code,200)
        self.assertEqual(jr.get(p).status_code,404)
        self.assertEqual(other.get(p).json()['status'],'returned')

    def test_policy_query_and_persistence(self):
        jr=self.client('E-0010')
        hit=jr.post('/api/copilot',json={'query':'Explain the admin MFA policy'}).json()
        self.assertEqual(hit['route'],'local-retrieval')
        self.assertTrue(hit['retrieved_policies'])
        self.assertTrue(all(x['version']=='V2' and x['status']=='active' for x in hit['retrieved_policies']))
        _,_,_,p=self._tested(['mfa'])
        # Re-run startup / new client reproduces persisted run by ID.
        jr2=self.client('E-0010');initialize()
        self.assertEqual(jr2.get(p).json()['status'],'pending_review')
        with state() as d:
            rows=d.execute('SELECT * FROM events ORDER BY created,id').fetchall()
            previous='GENESIS'
            for e in rows:
                item={key:e[key] for key in ('id','actor','role','dept','kind','target','detail','created','previous')}
                self.assertEqual(item['previous'],previous);self.assertEqual(sha(dumps(item)),e['hash']);previous=e['hash']
    def test_waiver(self):
        from datetime import date,timedelta
        jr=self.client('E-0010');lead=self.client('E-0006');mgr=self.client('E-0004');cco=self.client('E-0005')
        self.released(['vendor_sod']);decision=self.decision
        tid=mgr.get('/api/tickets').json()[0]['id']
        v=mgr.post('/api/tickets/'+tid+'/waivers',json={'reason':'Temporary synthetic business exception request.','expires':(date.today()+timedelta(days=7)).isoformat()});self.assertEqual(v.status_code,200);wid=v.json()['id']
        self.assertEqual(lead.post('/api/waivers/'+wid,json=decision).status_code,403)
        self.assertEqual(cco.post('/api/waivers/'+wid,json=decision).status_code,200)
        self.assertEqual(next(x for x in mgr.get('/api/tickets').json() if x['id']==tid)['status'],'waived')
        with state(True) as d:d.execute('UPDATE waivers SET expires=? WHERE id=?',((date.today()-timedelta(days=1)).isoformat(),wid))
        self.assertEqual(next(x for x in mgr.get('/api/tickets').json() if x['id']==tid)['status'],'open')
if __name__=='__main__':unittest.main()
