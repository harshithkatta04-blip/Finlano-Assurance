"""Disposable real-process crash drill + small HTTP latency smoke test."""
import os,sys,tempfile,subprocess,time,uuid,json,concurrent.futures,statistics
from pathlib import Path
import httpx
from contextlib import closing
ROOT=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix='finlano-drill-') as tmp:
    env={**os.environ,'FINLANO_TEST_ISOLATION':'true','NEXAPAY_STATE':str(Path(tmp)/'state.db'),'JWT_SECRET':uuid.uuid4().hex+uuid.uuid4().hex,'DEMO_PASSWORD':uuid.uuid4().hex,'FINLANO_EMBEDDED_WORKER':'false','SECURE_COOKIE':'false'}
    subprocess.run([sys.executable,'-m','backend.bootstrap'],cwd=ROOT,env=env,check=True,stdout=subprocess.DEVNULL)
    # Bind a free port, then use it for the disposable server.
    import socket
    with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
    url=f'http://127.0.0.1:{port}';log=open(Path(tmp)/'server.log','w')
    def start():
        process=subprocess.Popen([sys.executable,'-m','uvicorn','backend.main:app','--host','127.0.0.1','--port',str(port),'--no-access-log'],cwd=ROOT,env=env,stdout=log,stderr=log)
        for _ in range(100):
            try:
                if httpx.get(url+'/api/ready',timeout=.5,trust_env=False).status_code==200:return process
            except httpx.HTTPError:pass
            if process.poll() is not None:break
            time.sleep(.1)
        process.kill();process.wait();raise RuntimeError('Drill server did not start.')
    def client(eid):
        c=httpx.Client(base_url=url,headers={'X-Finlano':'1'},timeout=30,trust_env=False)
        r=c.post('/api/login',json={'id':eid,'password':env['DEMO_PASSWORD']});r.raise_for_status();return c
    server=start()
    try:
        with closing(client('E-1304')) as cae,closing(client('E-0010')) as jr:
            x=cae.post('/api/engagements',json={'title':'Operational recovery review','objective':'Test vendor segregation of duties controls','controls':['vendor_sod'],'junior':'E-0010','lead':'E-0006','estimate_minutes':360,'estimate_rupees':3500});x.raise_for_status()
            path='/api/engagements/'+x.json()['id'];cae.post(path+'/gate0',json={'approve':True,'comment':'Authorize the scoped vendor evidence test.'}).raise_for_status()
            j=jr.post(path+'/jobs',json={'controls':['vendor_sod'],'request_key':uuid.uuid4().hex});j.raise_for_status();jid=j.json()['id']
            # Crash the worker after commit and before it can acknowledge the job.
            child=subprocess.run([sys.executable,'-c','from backend.jobs import claim,perform; import os; j=claim("drill-worker",2); assert perform(j); os._exit(77)'],cwd=ROOT,env=env)
            assert child.returncode==77,child.returncode
            assert jr.get(path+'/jobs/'+jid).json()['status']=='running'
            assert jr.get(path).json()['test_count']==1
            server.kill();server.wait();t=time.perf_counter()
            server=start();restart_ms=round((time.perf_counter()-t)*1000)
            time.sleep(2.1)
            subprocess.run([sys.executable,'-c','from backend.jobs import run_once; assert run_once("recovered-worker")'],cwd=ROOT,env=env,check=True)
            j=jr.get(path+'/jobs/'+jid).json();assert j['status']=='succeeded' and j['attempts']==2,j
            d=jr.get(path).json();assert d['test_count']==1 and d['actual_minutes']==0
            def request(i):
                t=time.perf_counter();r=cae.get('/api/engagements');return r.status_code,(time.perf_counter()-t)*1000
            with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:res=list(pool.map(request,range(100)))
            assert all(x[0]==200 for x in res),res
            lat=sorted(x[1] for x in res)
            print(json.dumps({'forced_worker_exit_after_commit':True,'forced_web_restart':True,'restart_probe_ms':restart_ms,'job_attempts':j['attempts'],'committed_tests':d['test_count'],'actual_human_minutes':d['actual_minutes'],'http_requests_successful':len(res),'concurrency':10,'p95_ms':round(lat[94],1),'scope':'one local process, disposable SQLite state, one authorized account'},indent=2))
    finally:
        server.kill();server.wait();log.close()
