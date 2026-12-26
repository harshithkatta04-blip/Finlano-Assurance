"""Independent readiness probe; stdout can be collected by a service supervisor."""
import argparse,json,time,urllib.request
def main():
    p=argparse.ArgumentParser();p.add_argument('--url',default='http://127.0.0.1:8000/api/ready');p.add_argument('--interval',type=int,default=15);p.add_argument('--once',action='store_true');a=p.parse_args()
    previous=None
    while True:
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(a.url,timeout=5) as r:ok=r.status==200 and json.load(r).get('status')=='ok'
        except Exception:ok=False
        if a.once or previous!=ok:print(json.dumps({'time':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'event':'readiness_healthy' if ok else 'readiness_unavailable'}),flush=True)
        if a.once:return 0 if ok else 1
        previous=ok;time.sleep(max(5,a.interval))
if __name__=='__main__':raise SystemExit(main())
