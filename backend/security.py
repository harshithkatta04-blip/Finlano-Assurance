import hashlib, secrets, hmac, time, jwt, os
from fastapi import HTTPException, Request
from . import config as cfg
from .store import state
def password_hash(password):
    salt=secrets.token_hex(16)
    return salt+':'+hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex()
def password_ok(password,stored):
    salt,value=stored.split(':')
    actual=hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex()
    return hmac.compare_digest(actual,value)
def issue(user):
    if len(cfg.SECRET)<32:raise HTTPException(503,'Sign-in is temporarily unavailable. Contact your workspace administrator.')
    jti=secrets.token_urlsafe(24);expiry=int(time.time())+1800
    with state(True) as d:
        d.execute('DELETE FROM sessions WHERE expiry < ?',(int(time.time()),))
        d.execute('INSERT INTO sessions VALUES(?,?,?)',(jti,user['id'],expiry))
    return jwt.encode({'sub':user['id'],'jti':jti,'iat':int(time.time()),'exp':expiry,'iss':'nexapay','aud':'nexapay-web'},cfg.SECRET,algorithm='HS256')
def actor(request:Request):
    token=request.cookies.get('finlano_session')
    if not token or len(cfg.SECRET)<32:raise HTTPException(401,'Sign in required.')
    try:p=jwt.decode(token,cfg.SECRET,algorithms=['HS256'],issuer='nexapay',audience='nexapay-web',options={'require':['sub','jti','exp','iat']})
    except jwt.PyJWTError:raise HTTPException(401,'Session expired.')
    with state() as d:
        r=d.execute('SELECT u.id,u.name,u.role,u.dept FROM users u JOIN sessions s ON u.id=s.actor WHERE u.id=? AND s.id=? AND s.expiry>? AND u.active=1',(p['sub'],p['jti'],int(time.time()))).fetchone()
    if not r:raise HTTPException(401,'Session expired.')
    return {**dict(r),'session':p['jti']}
def role(a,*roles):
    if a['role'] not in roles:raise HTTPException(403,'Your role cannot perform this action.')
