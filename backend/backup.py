"""Verified SQLite online snapshot and non-destructive offline restore."""
import argparse, hashlib, json, os, shutil, sqlite3, uuid
from pathlib import Path
from contextlib import closing
from . import config as cfg
from .store import now,state
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()
def integrity(p):
    with closing(sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)) as c:
        if c.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('Integrity check failed.')
        tables={r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not {'users','engagements','audit_jobs','budget'}<=tables:raise ValueError('Unexpected database schema.')
def create(directory):
    if cfg.DATABASE_URL:raise ValueError('Use PostgreSQL native backup/restore tooling for PostgreSQL.')
    if not cfg.STATE.is_file():raise ValueError('State database does not exist.')
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True,mode=0o700)
    name='finlano-'+now().replace(':','')+'-'+uuid.uuid4().hex[:8]+'.db';p=directory/name
    fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
    try:
        with closing(sqlite3.connect(cfg.STATE.resolve().as_uri()+'?mode=ro',uri=True)) as src,closing(sqlite3.connect(p)) as dst:src.backup(dst)
        integrity(p);h=digest(p)
        manifest=p.with_suffix('.json')
        with manifest.open('x') as f:json.dump({'sha256':h,'created':now(),'file':p.name},f)
        os.chmod(manifest,0o600)
        with state(True) as d:d.execute('INSERT INTO backup_history VALUES(?,?,?)',(name,now(),h))
        return p
    except Exception:
        p.unlink(missing_ok=True);p.with_suffix('.json').unlink(missing_ok=True);raise
def verify(p):
    p=Path(p);m=json.loads(p.with_suffix('.json').read_text())
    if m['file']!=p.name or m['sha256']!=digest(p):raise ValueError('Backup checksum mismatch.')
    integrity(p);return True
def restore(p,destination):
    p=Path(p);dest=Path(destination);verify(p)
    if dest.resolve()==cfg.STATE.resolve():raise ValueError('Restore to a new path; never overwrite configured state.')
    dest.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    with dest.open('xb') as f:
        os.chmod(dest,0o600)
        with p.open('rb') as src:shutil.copyfileobj(src,f)
    try:
        integrity(dest)
        # Never resurrect previously valid browser sessions from a snapshot.
        with closing(sqlite3.connect(dest)) as c:
            c.execute('DELETE FROM sessions');c.commit()
    except Exception:dest.unlink(missing_ok=True);raise
    return dest
def main():
    parser=argparse.ArgumentParser();sub=parser.add_subparsers(dest='command',required=True)
    c=sub.add_parser('create');c.add_argument('--directory',required=True)
    v=sub.add_parser('verify');v.add_argument('--file',required=True)
    r=sub.add_parser('restore');r.add_argument('--file',required=True);r.add_argument('--destination',required=True)
    a=parser.parse_args()
    if a.command=='create':print(create(a.directory))
    elif a.command=='verify':verify(a.file);print('Verified snapshot.')
    else:print('Restored to new path:',restore(a.file,a.destination))
if __name__=='__main__':main()
