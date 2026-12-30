import sqlite3, json, hashlib, os
from contextlib import contextmanager
from datetime import datetime, timezone
from . import config as cfg
def now(): return datetime.now(timezone.utc).isoformat(timespec='seconds')
def dumps(value): return json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':'))
def sha(value): return hashlib.sha256(value.encode() if isinstance(value,str) else value).hexdigest()
@contextmanager
def source(path=None):
    c=sqlite3.connect((path or cfg.SOURCE).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
    c.row_factory=sqlite3.Row
    c.execute('PRAGMA query_only=ON')
    try: yield c
    finally:c.close()
class DB:
    def __init__(self,c,pg):self.c=c;self.pg=pg
    def execute(self,q,args=()):return self.c.execute(q.replace('?','%s') if self.pg else q,args)
@contextmanager
def state(write=False):
    pg=bool(cfg.DATABASE_URL)
    if pg:
        import psycopg
        from psycopg.rows import dict_row
        c=psycopg.connect(cfg.DATABASE_URL,row_factory=dict_row,connect_timeout=8)
    else:
        cfg.STATE.parent.mkdir(parents=True,exist_ok=True)
        c=sqlite3.connect(cfg.STATE,timeout=15)
        c.row_factory=sqlite3.Row;c.execute('PRAGMA foreign_keys=ON');c.execute('PRAGMA busy_timeout=15000')
    d=DB(c,pg)
    try:
        if write:
            if pg:d.execute('SELECT pg_advisory_xact_lock(48329166)')
            else:d.execute('BEGIN IMMEDIATE')
        yield d
        c.commit()
    except:
        c.rollback();raise
    finally:c.close()
SCHEMA=[
"""CREATE TABLE IF NOT EXISTS drafts(actor TEXT NOT NULL REFERENCES users(id), form TEXT NOT NULL, payload TEXT NOT NULL, updated TEXT NOT NULL, PRIMARY KEY(actor,form))""",
"""CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, name TEXT NOT NULL, role TEXT NOT NULL, dept TEXT NOT NULL, password TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1)""",
"""CREATE TABLE IF NOT EXISTS sessions(id TEXT PRIMARY KEY, actor TEXT NOT NULL REFERENCES users(id), expiry BIGINT NOT NULL)""",
"""CREATE TABLE IF NOT EXISTS login_attempts(key TEXT PRIMARY KEY, count INTEGER NOT NULL, until_at BIGINT NOT NULL)""",
"""CREATE TABLE IF NOT EXISTS budget(quarter TEXT PRIMARY KEY, hours INTEGER NOT NULL CHECK(hours BETWEEN 0 AND 600), cost INTEGER NOT NULL CHECK(cost BETWEEN 0 AND 300000))""",
"""CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, request_key TEXT UNIQUE NOT NULL, actor TEXT NOT NULL REFERENCES users(id), controls TEXT NOT NULL, quarter TEXT NOT NULL, hours INTEGER NOT NULL, cost INTEGER NOT NULL, status TEXT NOT NULL, report TEXT NOT NULL, created TEXT NOT NULL)""",
"""CREATE TABLE IF NOT EXISTS tickets(id TEXT PRIMARY KEY, run_id TEXT NOT NULL REFERENCES runs(id), fingerprint TEXT UNIQUE NOT NULL, dept TEXT NOT NULL, finding TEXT NOT NULL, status TEXT NOT NULL, proof TEXT, proof_hash TEXT, submitter TEXT, updated TEXT NOT NULL)""",
"""CREATE TABLE IF NOT EXISTS waivers(id TEXT PRIMARY KEY, ticket_id TEXT NOT NULL REFERENCES tickets(id), actor TEXT NOT NULL, reason TEXT NOT NULL, expires TEXT NOT NULL, status TEXT NOT NULL)""",
"""CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY, actor TEXT NOT NULL, role TEXT NOT NULL, dept TEXT NOT NULL, kind TEXT NOT NULL, target TEXT NOT NULL, detail TEXT NOT NULL, created TEXT NOT NULL, previous TEXT NOT NULL, hash TEXT NOT NULL)""",
"""CREATE TABLE IF NOT EXISTS security_events(id TEXT PRIMARY KEY, actor TEXT NOT NULL, route TEXT NOT NULL, result TEXT NOT NULL, fields TEXT NOT NULL, created TEXT NOT NULL)""",
"""CREATE TABLE IF NOT EXISTS policy_status(doc_id TEXT PRIMARY KEY, status TEXT NOT NULL)""",
]
def initialize():
    with state(True) as d:
        from .engagements import SCHEMA as ENGAGEMENT_SCHEMA
        from .jobs import SCHEMA as JOB_SCHEMA
        from .mfa import SCHEMA as MFA_SCHEMA
        from .change_requests import SCHEMA as REQUEST_SCHEMA
        # Users must precede foreign-key references (PostgreSQL).
        for sql in [SCHEMA[1],SCHEMA[0]]+SCHEMA[2:]+ENGAGEMENT_SCHEMA+JOB_SCHEMA+MFA_SCHEMA+REQUEST_SCHEMA:d.execute(sql)
        d.execute('INSERT INTO budget VALUES(?,?,?) ON CONFLICT(quarter) DO NOTHING',(cfg.QUARTER,576,288000))
        if not d.pg:
            d.execute("CREATE TRIGGER IF NOT EXISTS events_no_update BEFORE UPDATE ON events BEGIN SELECT RAISE(ABORT,'append only'); END")
            d.execute("CREATE TRIGGER IF NOT EXISTS events_no_delete BEFORE DELETE ON events BEGIN SELECT RAISE(ABORT,'append only'); END")
        else:
            d.execute("CREATE OR REPLACE FUNCTION deny_event_change() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'append only'; END; $$")
            d.execute("DROP TRIGGER IF EXISTS events_guard ON events")
            d.execute("CREATE TRIGGER events_guard BEFORE UPDATE OR DELETE ON events FOR EACH ROW EXECUTE FUNCTION deny_event_change()")
def event(d,a,kind,target,detail):
    import uuid
    prev=d.execute('SELECT hash FROM events ORDER BY created DESC,id DESC LIMIT 1').fetchone()
    # Use sortable nanosecond timestamp in the ID to maintain a stable chain within a transaction.
    import time
    eid=f'{time.time_ns():020d}-{uuid.uuid4().hex[:8]}'
    item=dict(id=eid,actor=a['id'],role=a['role'],dept=a['dept'],kind=kind,target=target,detail=dumps(detail),created=now(),previous=prev['hash'] if prev else 'GENESIS')
    d.execute('INSERT INTO events VALUES(?,?,?,?,?,?,?,?,?,?)',(*item.values(),sha(dumps(item))))
