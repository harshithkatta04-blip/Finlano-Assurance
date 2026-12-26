import os,secrets,argparse
from . import config as cfg
from .store import initialize, state, source
from .security import password_hash
def main():
    parser=argparse.ArgumentParser(description='Provision local synthetic reviewer accounts.')
    parser.add_argument('--reset-passwords',action='store_true',help='Rotate the synthetic reviewer credentials and revoke their sessions.')
    parser.add_argument('--unique-passwords',action='store_true',help='Generate separate private passwords for each provisioned identity.')
    args=parser.parse_args()
    if not cfg.SYNTHETIC:raise SystemExit('Demo provisioning only works with SYNTHETIC_DEMO=true.')
    env=cfg.ROOT/'.env'
    if not cfg.SECRET:
        with env.open('a') as f:f.write('\nJWT_SECRET='+secrets.token_urlsafe(48)+'\n')
        os.chmod(env,0o600)
        print('Created local signing secret in .env; restart application after setup.')
    initialize()
    pwd=secrets.token_urlsafe(16) if args.reset_passwords else (os.getenv('DEMO_PASSWORD') or secrets.token_urlsafe(16))
    if len(pwd)<12:raise SystemExit('DEMO_PASSWORD must be at least 12 characters.')
    roles={'E-9000':'platform_admin','E-1304':'chief_audit_executive','E-2002':'executive','E-0010':'junior_auditor','E-0006':'lead_auditor','E-0005':'compliance_officer',**{k:'business_manager' for k in ['E-0001','E-0002','E-0003','E-0004','E-0007','E-0008']}}
    new=[];unique={}
    with source() as s,state(True) as d:
        # Provision one distinct department manager for proof witnessing where available.
        for dep,pattern in [('D-PRC','%Procurement Manager%'),('D-SEC','%DevSecOps Lead%'),('D-FIN','%Finance Manager%')]:
            second=s.execute("SELECT emp_id FROM employees WHERE dept_id=? AND role LIKE ? AND status='Active' ORDER BY emp_id LIMIT 1",(dep,pattern)).fetchone()
            if second:roles[second['emp_id']]='business_manager'
        for eid,r in roles.items():
            u={'name':'Platform Administrator','dept_id':'D-PLATFORM','status':'Active'} if eid=='E-9000' else s.execute('SELECT emp_id,name,dept_id,status FROM employees WHERE emp_id=?',(eid,)).fetchone()
            if not u or u['status']!='Active':continue
            account_pwd=secrets.token_urlsafe(20) if args.unique_passwords else pwd
            if d.execute('SELECT id FROM users WHERE id=?',(eid,)).fetchone():
                if args.reset_passwords:
                    d.execute('UPDATE users SET password=? WHERE id=?',(password_hash(account_pwd),eid))
                    d.execute('DELETE FROM sessions WHERE actor=?',(eid,))
                    d.execute('DELETE FROM login_attempts WHERE key=?',(__import__('hashlib').sha256(eid.encode()).hexdigest(),))
                    new.append((eid,r,u['dept_id']));unique[eid]=account_pwd
                continue
            d.execute('INSERT INTO users(id,name,role,dept,password) VALUES(?,?,?,?,?)',(eid,u['name'],r,u['dept_id'],password_hash(account_pwd)));new.append((eid,r,u['dept_id']));unique[eid]=account_pwd
    for u in new:print(*u)
    if new and args.unique_passwords:
        print('Private per-account passwords (save securely; never show in UI):')
        for eid,secret in unique.items():print(eid,secret)
    elif new:print('New demo account password (keep private):',pwd)
    else:print('Accounts already provisioned; passwords unchanged.')
if __name__=='__main__':main()
