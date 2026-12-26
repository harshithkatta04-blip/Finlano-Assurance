"""Operator-enrolled TOTP with encrypted seed and monotonic anti-replay counter."""
import argparse,base64,hashlib,hmac,secrets,struct,time
from getpass import getpass
from urllib.parse import quote
from cryptography.fernet import Fernet
from . import config as cfg
from .store import state,initialize
SCHEMA=["CREATE TABLE IF NOT EXISTS mfa(actor TEXT PRIMARY KEY REFERENCES users(id), seed TEXT NOT NULL, last_counter BIGINT NOT NULL, enabled INTEGER NOT NULL)"]
def cipher():
    if len(cfg.SECRET)<32:raise ValueError('Configure the signing secret first.')
    return Fernet(base64.urlsafe_b64encode(hashlib.sha256(('finlano-mfa-v1:'+cfg.SECRET).encode()).digest()))
def code(secret,counter):
    digest=hmac.new(base64.b32decode(secret),struct.pack('>Q',counter),hashlib.sha1).digest()
    offset=digest[-1]&15
    return f'{(struct.unpack(">I",digest[offset:offset+4])[0]&0x7fffffff)%1000000:06d}'
def counter_for(secret,otp,last=-1):
    if not otp or len(otp)!=6 or not otp.isascii() or not otp.isdigit():return None
    c=int(time.time())//30
    for i in (c,c-1,c+1):
        if i>last and hmac.compare_digest(code(secret,i),otp):return i
    return None
def check(d,eid,otp):
    r=d.execute('SELECT * FROM mfa WHERE actor=? AND enabled=1',(eid,)).fetchone()
    if not r:return True,''
    if not otp:return False,'Verification code required.'
    try:seed=cipher().decrypt(r['seed'].encode()).decode()
    except Exception:return False,'Verification unavailable. Contact your administrator.'
    c=counter_for(seed,otp,r['last_counter'])
    if c is None:return False,'Invalid or already used verification code.'
    d.execute('UPDATE mfa SET last_counter=? WHERE actor=?',(c,eid));return True,''
def enroll(eid):
    seed=base64.b32encode(secrets.token_bytes(20)).decode()
    with state(True) as d:
        if not d.execute('SELECT id FROM users WHERE id=? AND active=1',(eid,)).fetchone():raise ValueError('Account not found.')
        if d.execute('SELECT actor FROM mfa WHERE actor=? AND enabled=1',(eid,)).fetchone():raise ValueError('Already enrolled; reset requires an authorized offline identity recovery procedure.')
        d.execute('INSERT INTO mfa VALUES(?,?,?,0) ON CONFLICT(actor) DO UPDATE SET seed=excluded.seed,last_counter=-1,enabled=0',(eid,cipher().encrypt(seed.encode()).decode(),-1))
    return seed
def confirm(eid,otp):
    with state(True) as d:
        r=d.execute('SELECT * FROM mfa WHERE actor=? AND enabled=0',(eid,)).fetchone()
        if not r:raise ValueError('No pending enrollment.')
        c=counter_for(cipher().decrypt(r['seed'].encode()).decode(),otp)
        if c is None:raise ValueError('Invalid confirmation code.')
        d.execute('UPDATE mfa SET enabled=1,last_counter=? WHERE actor=?',(c,eid))
        d.execute('DELETE FROM sessions WHERE actor=?',(eid,))
def main():
    p=argparse.ArgumentParser();p.add_argument('command',choices=['enroll','confirm']);p.add_argument('employee');a=p.parse_args();eid=a.employee.upper();initialize()
    if a.command=='enroll':
        seed=enroll(eid);print('Private authenticator setup key:',seed);print('URI: otpauth://totp/'+quote('Finlano:'+eid)+'?secret='+seed+'&issuer=Finlano')
        print('Do not share or log this key. Confirm enrollment with the next command.')
    else:
        confirm(eid,getpass('Authenticator verification code: '));print('MFA enabled; previous sessions revoked. Use the next fresh code to sign in.')
if __name__=='__main__':main()
