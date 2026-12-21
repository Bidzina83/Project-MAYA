"""Bound W2-C ordinary host command and deterministic fault entry points."""
from contextlib import contextmanager
from dataclasses import asdict, replace
import json
import os
import msvcrt
from pathlib import Path
import sqlite3
import sys
import threading
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src')); sys.path.insert(0,str(ROOT/'scripts'))
from project_maya.governance import ActionDeniedError
from project_maya.memory.r2_snapshot_owner import SnapshotHost, Ownership, FrozenContext, provision_collection, enroll_collection, enroll_restored_collection, encoded
from project_maya.memory.r2_recovery import CommandAuthority, RecoverySession, History, facts, reconcile, read, publish, digest
from project_maya.memory.r2_business import R2BusinessMemory
from project_maya.memory.r2_store import R2Store
from project_maya.pilot_model_gate import DurablePilotAudit
import r2_w1_approval_file as approval
from r2_w1_manual_input import prompt_info
from r2_w2b_evidence import Observer, connection_type

OUT=approval.W2C_OUT


def execute(root,pin,run_root=None):
    global OUT
    if run_root is not None:
        requested=Path(run_root)
        if requested!=OUT:
            from check_r2_w2c_readonly import OUT as QUAL, APPROVAL, FREEZE
            if requested!=QUAL/'R3-Q08'/'admission' or not APPROVAL.is_file() or read(APPROVAL)!={'approved':True,'source_freeze_sha256':digest(FREEZE.read_bytes())}:
                raise ActionDeniedError('qualification_scope')
            if not all(digest((ROOT/p).read_bytes())==h for p,h in read(FREEZE)['files'].items()):
                raise ActionDeniedError('qualification_source_binding')
            OUT=requested
    root=Path(root); authority=CommandAuthority(OUT,root/'startup-authority.json',pin)
    spec,req=authority.load(); f=spec['fixture']; action=req['action']; fault=req.get('fault')
    if OUT!=approval.W2C_OUT:
        base=OUT/'Q08-admission-fixture'
        allowed={str(base/'collections'/('a-live')/'business.sqlite3'),str(base/'collections'/('b-live')/'business.sqlite3')}
        if action not in ('initialize','enroll','bind') or fault is not None or req['approval_file'] or f['target'] not in allowed or Path(f['parent'])!=base/'collections' or Path(f['state'])!=base/'state':
            raise ActionDeniedError('qualification_scope')
    trace=[]; owners=[]; connections=[]; prohibited=[]; hits=[]; cancelled=threading.Event()
    audit=DurablePilotAudit(root/'audit.jsonl')
    def log(event,**fields): trace.append({'event':event,'at':time.monotonic(),'thread':threading.get_ident(),**fields})
    def hit(name):
        if fault==name:
            hits.append(name); log('fault',name=name); return True
        return False
    def step(name):
        if hit(name):
            if name.startswith('close_drop_') or name.endswith('_short'): return False
            raise OSError(name)
    session=RecoverySession(authority,audit=audit,step=step,inspection_observe=lambda event,value:log('inspection_'+event,value=value),inspection_deadline=spec['inspection_deadline'])
    observer=Observer(log)
    if action in ('backup','restore','reconcile','initialize','enroll','enroll_restore'):
        observer.phase='maintenance_'+action
    originals={}
    def patch(obj,name,fn): originals[(obj,name)]=getattr(obj,name); setattr(obj,name,fn)
    def guard(event,args):
        if event.startswith('socket.') or event in ('subprocess.Popen','os.system','os.startfile'):
            prohibited.append(event); raise PermissionError('host_only')
        if event=='sqlite3.connect': log('sqlite_connect',path=str(args[0]))
        if event=='open' and isinstance(args[0],(str,bytes)):
            path=os.path.normcase(os.path.abspath(os.fsdecode(args[0])))
            parent=os.path.normcase(str(Path(f['parent'])))+os.sep
            if path.startswith(parent) and Path(path).name in ('business.sqlite3','business.sqlite3-wal','business.sqlite3-shm','business.sqlite3-journal'):
                log('original_file_access',path=path,flags=args[2])
        if event=='os.rename' and Path(args[0]).name.startswith('.r2-stage-'): log('publication_attempt',source=str(args[0]),destination=str(args[1]))
    sys.addaudithook(guard)
    old_write=audit.write; old_read=audit.read_operation
    def write(record):
        phase=record.event_type.rsplit('.',1)[-1]
        if record.event_type=='authorization.memory':
            log('authorization',actor=record.actor_id,capability=record.capability,target=record.target,operation=record.operation,decision=record.decision)
            if hit('inspection_audit'): raise OSError('inspection_audit')
        if record.event_type.startswith('r2.memory.'):
            if hit(phase+'_raise'): raise OSError(phase+'_raise')
            if hit(phase+'_drop'): return
            if phase=='decision' and hit('decision_foreign'): record=replace(record,actor_id='foreign-actor')
            old_write(record)
            if phase=='decision' and hit('decision_duplicate'): old_write(record)
            return
        old_write(record)
    def read_events(oid):
        rows=old_read(oid)
        phase=rows[-1]['event_type'] if rows else ''
        if phase=='r2.memory.decision':
            if hit('pre_read_missing'): return rows[:-1]
            if hit('pre_read_raise'): raise OSError('pre_read_raise')
        if phase=='r2.memory.terminal' and hit('terminal_read_raise'): raise OSError('terminal_read_raise')
        return rows
    audit.write=write; audit.read_operation=read_events
    old_lock=Ownership._lock; old_locking=msvcrt.locking; old_connect=sqlite3.connect
    old_execute=R2Store._execute; old_pending=R2Store.begin_operation; old_binding=R2Store.commit_binding
    old_replace=R2Store.replace_source; old_ack=R2Store.acknowledge; old_authority=R2Store.authority
    old_path_open=Path.open; old_read_bytes=Path.read_bytes
    committed=False
    def lock(owner,key):
        if owner not in owners: owners.append(owner)
        try: old_lock(owner,key)
        except ActionDeniedError: log('lock_refused',key=key); raise
        log('lock',key=key)
    def locking(fd,mode,n):
        result=old_locking(fd,mode,n)
        if mode==msvcrt.LK_UNLCK:
            for owner in owners:
                for key,handle in owner._held.items():
                    if handle.fileno()==fd: log('unlock',key=key)
        return result
    Connection=connection_type(observer,None)
    def connect(*args,**kw):
        kw['factory']=Connection; db=old_connect(*args,**kw); connections.append(db); log('db_open',connection=id(db),path=str(args[0])); return db
    def execute_sql(store,sql,parameters=()):
        if action=='reconcile' and 'source_json' in sql and hit('inspection_read'): raise OSError('inspection_read')
        with observer.boundary(store,sql): return old_execute(store,sql,parameters)
    def pending(store,oid):
        if hit('pending_abort'):
            with store._require_connection() as db:
                db.execute('BEGIN IMMEDIATE'); db.execute('INSERT INTO r2_pending VALUES (?)',(oid,)); raise OSError('pending_abort')
        return old_pending(store,oid)
    def barrier(name,store):
        if not hit(name): return
        oid=session.manifest['id']; rows=audit.read_operation(oid)
        publish(root/'barrier.json',{'pid':os.getpid(),'name':name,'state':facts(store),'catalog':store.logical(),'operation_id':oid,'at':time.monotonic(),
                                    'audit_events':rows,'trace':trace[:],'wal_sha256':digest(Path(str(store.path)+'-wal').read_bytes())})
        end=time.monotonic()+15
        while not (root/'release.json').exists():
            if time.monotonic()>=end: raise TimeoutError('barrier_timeout')
            time.sleep(.01)
        raise OSError('released_interruption')
    def binding(store,value,oid):
        nonlocal committed
        barrier('kill_before',store)
        log('bind_commit_attempt',operation_id=oid)
        if hit('marker_abort'):
            with store._require_connection() as db:
                db.execute('BEGIN IMMEDIATE'); db.execute("UPDATE memory_metadata SET value=? WHERE key='r2_authority' AND value='unbound'",(value,)); raise OSError('marker_abort')
        result=old_binding(store,value,oid); committed=True; log('bind_commit')
        if hit('marker_after'): raise OSError('marker_after')
        return result
    def replacement(store,*a,**kw):
        nonlocal committed
        log('mutation_commit_attempt',operation_id=kw['operation_id'])
        if hit('mutation_abort'):
            with store._require_connection() as db:
                db.execute('BEGIN IMMEDIATE'); raise OSError('mutation_abort')
        result=old_replace(store,*a,**kw); committed=True; log('mutation_commit'); barrier('kill_after',store); return result
    def ack(store,oid):
        if hit('ack_abort'):
            with store._require_connection() as db:
                db.execute('BEGIN IMMEDIATE'); db.execute('DELETE FROM r2_pending WHERE operation_id=?',(oid,)); raise OSError('ack_abort')
        if hit('report_before_ack'):
            try:
                # Exercise the actual report publication boundary, not an
                # acknowledged mutation disguised as report failure.
                def report_step(name):
                    if name=='write': raise OSError('report_before_ack')
                publish(root/'effect-report.json',{'operation_id':oid,'outcome':'committed'},step=report_step)
            except OSError: raise
        return old_ack(store,oid)
    def marker(store):
        if committed and hit('marker_read_raise'): raise OSError('marker_read_raise')
        return old_authority(store)
    def open_path(path,*a,**kw):
        if path.name.endswith('-receipt') and a and a[0]=='xb' and hit('receipt_create'): raise OSError('receipt_create')
        return old_path_open(path,*a,**kw)
    def read_bytes(path):
        if path.name.endswith('-receipt') and hit('receipt_read'): raise OSError('receipt_read')
        return old_read_bytes(path)
    patch(Ownership,'_lock',lock); patch(msvcrt,'locking',locking); patch(sqlite3,'connect',connect); patch(R2Store,'_execute',execute_sql)
    patch(R2Store,'begin_operation',pending); patch(R2Store,'commit_binding',binding); patch(R2Store,'replace_source',replacement); patch(R2Store,'acknowledge',ack); patch(R2Store,'authority',marker)
    patch(Path,'open',open_path); patch(Path,'read_bytes',read_bytes)
    report={}; result=None
    kw=dict(state_root=Path(f['state']),allowed_parent=Path(f['parent']),journal_factory=session.journal)
    try:
        if action=='initialize': result=provision_collection(Path(f['config']),f['pin'],audit=audit,**kw)
        elif action=='enroll':
            raw,newpin=enroll_collection(Path(f['config']),f['pin'],encoded(req['receipt']),audit_records=[json.loads(x) for x in Path(req['audit_path']).read_bytes().splitlines()],**kw); result={'config':json.loads(raw),'pin':newpin}
        elif action=='enroll_restore':
            raw,newpin=enroll_restored_collection(Path(f['config']),f['pin'],encoded(req['receipt']),audit_path=Path(req['audit_path']),owner_observation_path=Path(req['owner_observation_path']),**kw); result={'config':json.loads(raw),'pin':newpin}
        elif action=='reconcile': result=reconcile(authority,req['operation_id'],audit=audit,inspection_observe=session.inspection_observe,inspection_deadline=session.inspection_deadline)
        else:
            policy=Path(spec['policy_path']).read_bytes()
            host=SnapshotHost(Path(f['config']),f['pin'],profile=f['profile'],console=sys.stdin,output=sys.stdout,cancelled=cancelled,audit=audit,documents_root=Path(f['docs']),approved_names=f['names'],**kw)
            def answer(expires):
                session.inspection_deadline=min(session.inspection_deadline,expires+15)
                host.owner.inspection_deadline=session.inspection_deadline
                if OUT!=approval.W2C_OUT:
                    raise ActionDeniedError('qualification_unexpected_prompt')
                raw=(root/'console.txt').read_bytes(); info=prompt_info(raw); review=json.loads(raw.splitlines()[-2]); review['policy_sha256']=spec['policy_pin']
                value=approval.await_decision(root,review,info['nonce'],expires,cancelled=cancelled,run_root=OUT)
                if not value and time.monotonic()>=expires: print('Approval expired. No binding committed. Cleanup in progress.',flush=True)
                return value
            host._console_answer=answer
            if action=='bind':
                original=session.step
                def binding_step(name):
                    original(name)
                session.step=binding_step
                event_reader=read_events
                def precommit_events(oid):
                    rows=event_reader(oid)
                    if rows and rows[-1]['event_type']=='r2.memory.decision':
                        if hit('cancel_before_marker'): cancelled.set()
                        if hit('expire_before_marker'):
                            deadline=read(root/'challenge.json')['deadline']
                            while time.monotonic()<deadline: time.sleep(.01)
                    return rows
                # read_events closes over the original audit method; retain that
                # method rather than recursively replacing its binding.
                audit.read_operation=precommit_events
                result=asdict(host.bind(f['collection_id'],'p1',policy))
            elif action=='mutate': result=asdict(host.mutate(policy,'p1',req['name'],operation=req['operation'],expected_revision=req.get('revision')))
            elif action=='backup': result=asdict(host.backup(policy,'p1',Path(req['destination'])))
            elif action=='restore': result=asdict(host.restore(policy,'p1',Path(req['backup']),Path(req['destination'])))
            elif action=='read':
                with host.collection(policy,'p1') as (service,_): result=service.retrieve(req['question'],session=req['label'],turn=req['label'])
            elif action=='proof':
                with host.collection(policy,'p1') as (service,_):
                    proof=FrozenContext.retrieve(service,req['question'],session=req['session'],turn=req['turn'],expires=req['expires'])
                result={'proof_bytes':proof.proof_bytes.decode(),'context':proof.context,'identity':list(proof.identity),'expires':proof.expires}
            elif action=='check_proof':
                prior=req['proof']; proof=FrozenContext(prior['proof_bytes'].encode(),prior['context'],tuple(prior['identity']),prior['expires'])
                with host.collection(policy,'p1') as (service,_): proof.verify(service,req['question'],session=req['session'],turn=req['turn'])
                result={'status':'verified'}
            else: raise ValueError('unknown_command')
        if 'destination' in result: result['destination']=str(result['destination'])
        report['result']=result
    except Exception as exc: report.update(reason=str(exc),error=type(exc).__name__)
    finally:
        audit.close()
    cleanup=all(getattr(c,'closed_recorded',False) for c in connections) and all(not o._held and not o.unresolved for o in owners)
    if session.manifest is not None and cleanup:
        publish(root/'owner-lifecycle.json',{'pid':os.getpid(),'startup_sha256':pin,'operation_id':session.manifest['id'],
                'connections':sorted(id(c) for c in connections),'closed':sorted(x['connection'] for x in trace if x['event']=='db_close'),
                'locks':[x['key'] for x in trace if x['event']=='lock'],'unlocks':[x['key'] for x in trace if x['event']=='unlock']})
    try:
        close_audit=DurablePilotAudit(root/'owner-close-audit.jsonl')
        try: closed=session.closed_record(cleanup_verified=cleanup,audit=close_audit)
        finally: close_audit.close()
        if closed: publish(root/'owner-closed.json',closed)
    except Exception as exc: report['completion_error']=str(exc)
    finally:
        for (obj,name),original in reversed(tuple(originals.items())): setattr(obj,name,original)
    cleanup=cleanup and all(getattr(c,'closed_recorded',False) for c in connections) and all(not o._held and not o.unresolved for o in owners)
    report.update(pid=os.getpid(),authority_sha256=pin,trace=trace,fault_hits=hits,forbidden_attempts=prohibited,cleanup_verified=cleanup,refusal=session.refusal,refusal_target=session.refusal_target,operation_id=session.manifest['id'] if session.manifest else None)
    publish(root/'report.json',report)
    print('W2C_RESULT',flush=True)
    return 0 if 'result' in report else 2


if __name__=='__main__': raise SystemExit(execute(*sys.argv[1:]))
