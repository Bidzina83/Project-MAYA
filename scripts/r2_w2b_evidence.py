"""Observation-only W2-B evidence adapter; never grants product authority."""
import hashlib
import json
import math
import re
import sqlite3
import time
from contextlib import contextmanager


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def norm(sql):
    return ' '.join(sql.split())


# Exact finite inventory of the reviewed R2 supported SQL surface. No wildcard
# statement matching, and no automatic inventory expansion during a gate.
SQL = {}
def add(kind, *statements, arity=0, ids=()):
    for statement in statements:
        SQL[norm(statement)] = (kind, arity, ids)


add('metadata', "SELECT value FROM memory_metadata WHERE key='schema_version'",
    "SELECT value FROM memory_metadata WHERE key='r2_authority'",
    "SELECT value FROM memory_metadata WHERE key='r2_collection_id'",
    "SELECT value FROM memory_metadata WHERE key='embedding_dimension'",
    "SELECT 1 FROM sqlite_master WHERE name='memory_metadata'",
    'SELECT operation_id FROM r2_pending', 'SELECT count(*) FROM memory_records',
    'PRAGMA quick_check', 'PRAGMA integrity_check',
    'SELECT source_id FROM r2_sources ORDER BY source_id',
    'SELECT DISTINCT vector_dim FROM memory_records WHERE vector_dim IS NOT NULL')
add('schema_probe', *(f'SELECT * FROM {t} LIMIT 0' for t in
    ('r2_sources','r2_pending','memory_records','memory_records_fts')),
    'SELECT document_json FROM memory_records LIMIT 0','SELECT record_id FROM memory_records_fts LIMIT 0')
add('candidate_ids', 'SELECT r.record_id FROM memory_records_fts JOIN memory_records r ON r.record_id=memory_records_fts.record_id WHERE memory_records_fts MATCH ? AND r.category=? ORDER BY bm25(memory_records_fts),r.record_id LIMIT 513', arity=2)
add('metadata', 'SELECT record_id FROM memory_records WHERE record_id LIKE ? ORDER BY record_id',arity=1)
add('source', 'SELECT source_json FROM r2_sources WHERE source_id=?',arity=1,ids=(0,))
add('record', 'SELECT document_json FROM memory_records WHERE record_id = ?',arity=1,ids=(0,))
add('record', 'SELECT document_json FROM memory_records ORDER BY record_id')
add('fts', 'SELECT record_id,content FROM memory_records_fts ORDER BY record_id')
add('control','BEGIN IMMEDIATE','PRAGMA query_only=ON','PRAGMA busy_timeout=2000','PRAGMA synchronous=FULL',
    'PRAGMA query_only = ON','PRAGMA busy_timeout = 250','PRAGMA foreign_keys = ON',
    'PRAGMA busy_timeout = 30000','PRAGMA journal_mode = WAL','PRAGMA synchronous = NORMAL','PRAGMA journal_mode=DELETE')
add('metadata','PRAGMA query_only')
add('write', 'CREATE TABLE r2_sources (source_id TEXT PRIMARY KEY, source_json TEXT NOT NULL)',
    'CREATE TABLE r2_pending (operation_id TEXT PRIMARY KEY)',
    "INSERT INTO memory_metadata VALUES ('r2_authority','unbound')",
    "UPDATE memory_metadata SET value='3' WHERE key='schema_version'",
    'DELETE FROM r2_pending',"UPDATE memory_metadata SET value='unbound' WHERE key='r2_authority'")
add('write', "INSERT INTO memory_metadata VALUES ('r2_collection_id',?)",
    "UPDATE memory_metadata SET value=? WHERE key='r2_collection_id'",
    "UPDATE memory_metadata SET value=? WHERE key='r2_authority'",
    "UPDATE memory_metadata SET value=? WHERE key='r2_authority' AND value='unbound'",
    "INSERT INTO memory_metadata(key, value) VALUES('schema_version', ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
    "INSERT INTO memory_metadata(key, value) VALUES('embedding_dimension', ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
    'INSERT INTO r2_pending VALUES (?)','DELETE FROM r2_pending WHERE operation_id=?',arity=1)
add('write','DELETE FROM memory_records_fts WHERE record_id=?','DELETE FROM memory_records_fts WHERE record_id = ?', 'DELETE FROM memory_records WHERE record_id=?',arity=1,ids=(0,))
add('write','INSERT INTO memory_records_fts(record_id, content) VALUES (?, ?)',
    'INSERT INTO r2_sources VALUES (?,?) ON CONFLICT(source_id) DO UPDATE SET source_json=excluded.source_json',arity=2,ids=(0,))

SPECIAL = {
    ('execute','83aea53f6f3ae7114de0c95d5d0d6cdea33249b96cc646fe26190837190113d8'):('write',12,(0,)),
    ('executescript','9fcca0ec57c63f3ac41a1a8784bf20f7b5e25c3338a506dc617de13854f16871'):('write',0,()),
}
PROTECTED={'source','record','fts'}
ID=re.compile(r'(?:[0-9a-f]{64}|business:v2:[0-9a-f]{64}:[0-9a-f]{64}:\d+)\Z')


def ident(value):
    return value if isinstance(value,str) and ID.fullmatch(value) else '<unrecognized>'


class Observer:
    def __init__(self, log):
        self.log=log
        self.serial=0
        self.boundaries=[]
        self.phase='setup'

    def attempt(self, conn, sql, parameters, method):
        key=sha(norm(sql).encode())
        spec=SQL.get(norm(sql)) if method=='execute' else None
        spec=spec or SPECIAL.get((method,key))
        kind,arity,positions=spec or ('unknown',-1,())
        if type(parameters) not in (tuple,list) or len(parameters)!=arity or any(type(v) not in (str,int,float,type(None)) for v in parameters):
            kind='unknown'
        if kind in PROTECTED and any(ident(parameters[i])=='<unrecognized>' for i in positions): kind='unknown'
        if kind=='candidate_ids' and (not all(type(v) is str for v in parameters) or parameters[1]!='business_document' or not re.fullmatch(r'"[^" ]+"(?:(?: AND | OR )"[^" ]+")*',parameters[0])): kind='unknown'
        if kind=='metadata' and norm(sql)=='SELECT record_id FROM memory_records WHERE record_id LIKE ? ORDER BY record_id' and (type(parameters[0]) is not str or not re.fullmatch(r'business:v2:[0-9a-f]{64}:%',parameters[0])): kind='unknown'
        ids=[ident(parameters[i]) for i in positions] if kind!='unknown' else []
        self.serial+=1; seq=self.serial
        boundary=self.boundaries[-1] if self.boundaries else None
        self.log('sql_attempt',seq=seq,connection=id(conn),statement=key,kind=kind,method=method,phase=self.phase,ids=ids,boundary=boundary)
        if kind in PROTECTED:
            self.log('protected_read',seq=seq,connection=id(conn),kind=kind,parameters=ids,phase=self.phase)
        return seq,kind

    def rows(self, seq,kind,rows):
        identities=[]
        if kind in ('source','record'):
            for row in rows:
                try: value=json.loads(row[0]); identities.append(ident(value['source_id' if kind=='source' else 'id']))
                except (ValueError,TypeError,KeyError,IndexError): identities.append('<unrecognized>')
        elif kind in ('fts','candidate_ids'):
            identities=[ident(row[0]) for row in rows]
        self.log('sql_rows',seq=seq,count=len(rows),ids=identities)

    @contextmanager
    def boundary(self,store,sql):
        self.serial+=1; seq=self.serial; self.boundaries.append(seq)
        self.log('store_enter',seq=seq,connection=id(store._require_connection()),statement=sha(norm(sql).encode()))
        try: yield
        finally:
            self.boundaries.pop(); self.log('store_exit',seq=seq)


def connection_type(observer, fault=None):
    class Cursor(sqlite3.Cursor):
        def execute(self,sql,parameters=()):
            self.seq,self.kind=observer.attempt(self.connection,sql,parameters,'execute')
            try:
                if fault=='open' and norm(sql)=="SELECT value FROM memory_metadata WHERE key='schema_version'":
                    observer.log('open_fault',connection=id(self.connection)); raise OSError('store_failed')
                result=super().execute(sql,parameters)
            except BaseException:
                observer.log('sql_outcome',seq=self.seq,success=False); raise
            observer.log('sql_outcome',seq=self.seq,success=True)
            return result

        def executescript(self,sql):
            self.seq,self.kind=observer.attempt(self.connection,sql,(),'executescript')
            try: result=super().executescript(sql)
            except BaseException:
                observer.log('sql_outcome',seq=self.seq,success=False); raise
            observer.log('sql_outcome',seq=self.seq,success=True); return result

        def executemany(self,sql,parameters):
            self.seq,self.kind=observer.attempt(self.connection,sql,(),'executemany')
            try: result=super().executemany(sql,parameters)
            except BaseException:
                observer.log('sql_outcome',seq=self.seq,success=False); raise
            observer.log('sql_outcome',seq=self.seq,success=True); return result

        def fetchone(self):
            row=super().fetchone(); observer.rows(self.seq,self.kind,[] if row is None else [row]); return row

        def fetchall(self):
            rows=super().fetchall(); observer.rows(self.seq,self.kind,rows); return rows

        def fetchmany(self,size=None):
            rows=super().fetchmany() if size is None else super().fetchmany(size); observer.rows(self.seq,self.kind,rows); return rows

        def __next__(self):
            row=super().__next__(); observer.rows(self.seq,self.kind,[row]); return row

    class Connection(sqlite3.Connection):
        def cursor(self,factory=None):
            if factory is not None and factory is not Cursor: observer.log('uncovered_cursor',connection=id(self))
            return super().cursor(factory or Cursor)

        def execute(self,sql,parameters=()): return self.cursor().execute(sql,parameters)
        def executescript(self,sql): return self.cursor().executescript(sql)
        def executemany(self,sql,parameters): return self.cursor().executemany(sql,parameters)

        def backup(self,target,**kw):
            observer.log('backup_attempt',connection=id(self),target=id(target),phase=observer.phase)
            try: result=super().backup(target,**kw)
            except BaseException:
                observer.log('backup_outcome',connection=id(self),target=id(target),success=False); raise
            observer.log('backup_outcome',connection=id(self),target=id(target),success=True); return result

        def close(self):
            if fault=='close' and not getattr(self,'closed_recorded',False):
                observer.log('close_fault',connection=id(self)); raise OSError('cleanup_unresolved')
            result=super().close(); self.closed_recorded=True; observer.log('db_close',connection=id(self)); return result
    return Connection


def require(condition, reason):
    if not condition: raise ValueError(reason)


def validate_sql(trace, *, denied=(), expected_records=(), normal=False, maintenance=()):
    """Reject incomplete measurement, independent of whether runtime succeeded."""
    opened=[x for x in trace if x['event']=='db_open']; opens={x['connection'] for x in opened}
    require(not any(x['event']=='uncovered_cursor' for x in trace),'uncovered_cursor')
    require([x['path'] for x in trace if x['event']=='sqlite_connect']==[x['path'] for x in opened] and len(opened)==len(opens),'uncovered_connection')
    enters={x['seq']:x for x in trace if x['event']=='store_enter'}
    exits=[x['seq'] for x in trace if x['event']=='store_exit']
    require(sorted(enters)==sorted(exits),'store_boundary')
    attempts={x['seq']:x for x in trace if x['event']=='sql_attempt'}
    outcomes=[x for x in trace if x['event']=='sql_outcome']
    require(len(attempts)==len(outcomes) and set(attempts)=={x['seq'] for x in outcomes},'sql_outcome_missing')
    require(len(attempts)==len([x for x in trace if x['event']=='sql_attempt']) and all(x['connection'] in opens and x['kind']!='unknown' for x in attempts.values()),'unknown_sql')
    for seq,b in enters.items():
        hits=[x for x in attempts.values() if x['boundary']==seq]
        require(len(hits)==1 and hits[0]['connection']==b['connection'] and hits[0]['statement']==b['statement'],'store_correlation')
    allows=set(); allowed_sources=set(); maintenance_allows=set(); expected_records=set(expected_records); denied=set(denied)
    positions={id(x):i for i,x in enumerate(trace)}
    for x in trace:
        if x['event']=='authorization' and x['operation']=='recall' and x['decision']=='allow':
            allows.add(x['target'])
        if x['event']=='authorization' and x['capability']=='memory.write' and x['target']=='collection' and x['operation'] in ('verify','backup','restore') and x['decision']=='allow':
            maintenance_allows.add(x['operation'])
        if x['event'] in ('sql_attempt','backup_attempt') and x['phase'].startswith('maintenance_'):
            operation=x['phase'].removeprefix('maintenance_')
            require(not normal and operation in maintenance,'maintenance_not_retrieval')
            if x['event']=='backup_attempt' or x.get('kind') in PROTECTED or x.get('kind')=='write':
                require(operation in maintenance_allows,'maintenance_without_authority')
        if x['event']!='sql_attempt' or x['kind'] not in PROTECTED: continue
        require(x['boundary'] in enters,'protected_without_store')
        rows=[r for r in trace if r['event']=='sql_rows' and r['seq']==x['seq']]
        require(rows or not any(e['seq']==x['seq'] and e['success'] for e in outcomes),'protected_rows_unobserved')
        require(all(positions[id(r)]>positions[id(x)] for r in rows),'row_order')
        ids=[i for r in rows for i in r['ids']]
        require(all(len(r['ids'])==r['count'] for r in rows) and '<unrecognized>' not in ids,'unidentified_rows')
        if normal or x['phase'] in ('retrieve','owner_recall'):
            require(x['kind'] in ('source','record') and len(x['ids'])==1 and x['ids'][0] not in denied and not set(ids)&denied,'denied_content')
            target=x['ids'][0]
            require(all(i==target for i in ids),'returned_identity')
            if x['kind']=='record':
                require(target in allows and target in expected_records,'recall_without_authority')
                if ids:
                    require(target.startswith('business:v2:'),'record_identity_shape')
                    allowed_sources.add(target.split(':')[2])
            else: require(target in allowed_sources,'source_without_admitted_record')
    for r in (x for x in trace if x['event']=='sql_rows'):
        require(r['seq'] in attempts,'orphan_rows')
        if attempts[r['seq']]['kind']=='schema_probe': require(r['count']==0,'schema_returned_content')
    backups=[x for x in trace if x['event']=='backup_attempt']; ends=[x for x in trace if x['event']=='backup_outcome']
    require([(x['connection'],x['target']) for x in backups]==[(x['connection'],x['target']) for x in ends] and all(x['connection'] in opens and x['target'] in opens for x in backups),'backup_correlation')
    if normal: require(not backups and not any(x['kind']=='write' for x in attempts.values()),'unexpected_write_or_backup')


def validate_timing(challenge,runner,terminal,notice=None,*,commit=None):
    require(type(terminal) is dict,'missing_terminal')
    t0=challenge['opened']; deadline=challenge['deadline']; start=runner['start']
    values=[t0,deadline,start,runner['exit_observed'],runner['handle_at'],runner['closed_at'],runner['cleanup_at'],terminal['at']]
    require(all(type(v) in (int,float) and math.isfinite(v) for v in values),'invalid_clock')
    require(start<=t0 and deadline==t0+30,'deadline_binding')
    require(runner['forced'] is False and runner['handle_closed'] is True and runner['capture_closed'] is True and runner['cleanup_verified'] is True,'cleanup_unverified')
    require(t0<=terminal['at']<=runner['exit_observed']<=runner['handle_at']<=runner['closed_at']<=runner['cleanup_at']<=min(t0+45,start+90),'cleanup_deadline')
    require(terminal['challenge_sha256']==challenge['sha256'],'terminal_binding')
    if terminal['outcome'] in ('expired','expired_or_cancelled'):
        require(commit is None and notice is not None,'expiry_effect_or_notice')
        if terminal['outcome']=='expired': require(terminal['decision_sha256'] is None,'expiry_decision')
        require(type(runner['notification']) in (int,float) and type(notice['at']) in (int,float) and notice['deadline']==deadline and notice['challenge_sha256']==challenge['sha256'] and deadline<=terminal['at']<=notice['at']<=runner['notification']<=min(t0+34,start+90),'notification_deadline')
    elif terminal['outcome']=='approved':
        require(commit is not None and terminal['decision_sha256'] is not None and terminal['at']<=commit['started']<=commit['finished']<deadline,'late_or_missing_commit')
        require(commit['finished']<=runner['exit_observed'],'commit_after_exit')
    else: require(commit is None,'unapproved_commit')


@contextmanager
def evaluation(log,kind,identity,expires,connection):
    outcome='completed'; log('evaluation_start',kind=kind,identity=identity,expires=expires,connection=connection)
    try: yield
    except BaseException as exc:
        outcome=str(exc); raise
    finally: log('evaluation_end',kind=kind,identity=identity,expires=expires,connection=connection,outcome=outcome)


def validate_evaluation(trace,kind,identity,expires,*,expected=True):
    observations=[x for x in trace if x['event'] in ('evaluation_start','evaluation_end')]
    if not expected:
        require(not observations,'preadmission_evaluation'); return
    require(len(observations)==2,'evaluation_pair')
    a,b=observations
    require([a['event'],b['event']]==['evaluation_start','evaluation_end'] and all(x['kind']==kind and x['identity']==identity and x['expires']==expires for x in observations) and a['connection']==b['connection'] and a['thread']==b['thread'],'evaluation_identity')
    require(all(type(x['at']) in (int,float) and math.isfinite(x['at']) for x in observations) and 0<=b['at']-a['at']<2,'proof_duration')
    require(expires is None or b['at']<expires,'proof_expiry')
    return b['outcome']
