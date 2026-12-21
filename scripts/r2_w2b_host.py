"""One ordinary, host-only W2-B command; independently pinned startup."""
from contextlib import closing
from dataclasses import asdict
import json
import msvcrt
import os
from pathlib import Path
import sqlite3
import sys
import threading
import time
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts')); sys.path.insert(0,str(ROOT/'src'))
from project_maya.governance import ActionDeniedError, PolicyAuthorizationGateway
from project_maya.memory.r2_business import R2BusinessMemory
from project_maya.memory.r2_host import _decode_rules
from project_maya.memory.r2_snapshot_owner import SnapshotHost, Ownership, FrozenContext, provision_collection, enroll_collection, enroll_restored_collection, encoded
from project_maya.memory.r2_store import R2Store
from project_maya.memory.retriever import GovernedMemoryRetriever, MemoryRetriever
from project_maya.pilot_model_gate import DurablePilotAudit
import r2_w1_approval_file as approval
from r2_w1_manual_input import prompt_info
from r2_w2b_evidence import Observer, connection_type, evaluation


def put(path,value):
    raw=encoded(value); temp=path.with_name(path.name+'.'+uuid4().hex+'.tmp')
    with temp.open('xb',buffering=0) as f:
        if f.write(raw)!=len(raw): raise OSError('evidence_short_write')
        os.fsync(f.fileno())
    if path.exists(): raise FileExistsError(path)
    temp.rename(path)
    if path.read_bytes()!=raw: raise OSError('evidence_readback')


def main(root,pin):
    root=Path(root); spec,raw=approval.read(root/'startup-authority.json')
    if approval.digest(raw)!=pin: raise ValueError('startup_authority_pin')
    req,_=approval.read(root/'command.json')
    f=spec['fixture']; scope=spec['scope']; action=req['action']
    expected={'action':scope['action'],'config':f['config'],'config_pin':f['pin'],'approval_file':scope['approval_file'],'run_id':scope['run_id'],'label':scope['label'],**scope['arguments']}
    if req!=expected:
        raise ValueError('startup_scope_mismatch')
    trace=[]; owners=[]; connections=[]; prohibited=[]
    audit=DurablePilotAudit(root/'audit.jsonl'); cancelled=threading.Event()
    def log(event,**fields): trace.append({'event':event,'at':time.monotonic(),'thread':threading.get_ident(),**fields})
    observer=Observer(log)
    original_audit_write=audit.write
    def audit_write(record):
        original_audit_write(record)
        if record.event_type=='authorization.memory':
            log('authorization',actor=record.actor_id,capability=record.capability,target=record.target,operation=record.operation,decision=record.decision)
    audit.write=audit_write
    def guard(event,args):
        if event.startswith('socket.') or event in ('subprocess.Popen','os.system','os.startfile'):
            prohibited.append(event); raise PermissionError('host_only')
        if event=='open' and isinstance(args[0],str):
            path=Path(args[0])
            if path.suffix.lower()=='.txt' and path.name not in ('console.txt','stderr.txt'):
                log('source_open',path=str(path))
        if event=='os.rename' and Path(args[0]).name.startswith('.r2-stage-'):
            log('publication_attempt',source=str(args[0]),destination=str(args[1]))
        if event=='sqlite3.connect': log('sqlite_connect',path=str(args[0]))
    sys.addaudithook(guard)
    original_lock=Ownership._lock; original_acquire=Ownership.acquire; original_msvcrt=msvcrt.locking
    original_connect=sqlite3.connect; original_commit=R2Store.commit_binding; original_replace=R2Store.replace_source
    original_event=R2BusinessMemory._event; original_execute=R2Store._execute; original_path_open=Path.open
    fault=req.get('fault'); barrier=req.get('barrier')
    def wait_barrier(name):
        put(root/'ready.json',{'name':name,'pid':os.getpid(),'at':time.monotonic(),'held':sorted(k for o in owners for k in o._held)})
        until=time.monotonic()+15
        while not (root/'release.json').exists():
            if time.monotonic()>=until: raise TimeoutError('barrier_timeout')
            time.sleep(.01)
        if approval.read(root/'release.json')[0]!={'pid':os.getpid(),'name':name}:
            raise ValueError('barrier_scope')
    def lock(owner,key):
        if owner not in owners: owners.append(owner)
        try: original_lock(owner,key)
        except ActionDeniedError: log('lock_refused',key=key); raise
        log('lock',key=key)
    def locking(fd,mode,n):
        result=original_msvcrt(fd,mode,n)
        if mode==msvcrt.LK_UNLCK:
            for owner in owners:
                for key,handle in owner._held.items():
                    if handle.fileno()==fd: log('unlock',key=key)
        return result
    from contextlib import contextmanager
    @contextmanager
    def acquire(owner,targets,*,profile):
        with original_acquire(owner,targets,profile=profile):
            if barrier=='held': wait_barrier('held')
            yield owner
    Connection=connection_type(observer,fault)
    def connect(*args,**kw):
        kw['factory']=Connection; db=original_connect(*args,**kw); connections.append(db)
        log('db_open',connection=id(db),path=str(args[0]))
        return db
    def execute(store,sql,parameters=()):
        with observer.boundary(store,sql): return original_execute(store,sql,parameters)
    class SourceReader:
        def __init__(self,stream,path): self.stream=stream; self.path=str(path)
        def __enter__(self): self.stream.__enter__(); return self
        def __exit__(self,*args): return self.stream.__exit__(*args)
        def __getattr__(self,name): return getattr(self.stream,name)
        def read(self,size=-1):
            info=os.fstat(self.stream.fileno()); log('source_read_attempt',path=self.path,size=size,identity=[info.st_dev,info.st_ino,info.st_size]); data=self.stream.read(size)
            log('source_read_return',path=self.path,size=len(data)); return data
    def path_open(path,*args,**kw):
        stream=original_path_open(path,*args,**kw)
        if path.suffix.lower()=='.txt' and path.name not in ('console.txt','stderr.txt'):
            return SourceReader(stream,path)
        return stream
    def commit(store,*args,**kw):
        log('bind_commit_start'); result=original_commit(store,*args,**kw); log('bind_commit'); return result
    def replace(store,*args,**kw):
        result=original_replace(store,*args,**kw); log('mutation_commit'); return result
    def event(service,kind,operation,target,oid,outcome,metadata=None):
        if fault=='restore_terminal' and kind=='terminal' and operation=='restore' and outcome=='committed':
            log('restore_terminal_fault',operation_id=oid); raise OSError('restore_terminal_fault')
        return original_event(service,kind,operation,target,oid,outcome,metadata)
    Ownership._lock=lock; Ownership.acquire=acquire; msvcrt.locking=locking; sqlite3.connect=connect; R2Store._execute=execute; R2Store.commit_binding=commit; R2Store.replace_source=replace; R2BusinessMemory._event=event; Path.open=path_open
    kw={'state_root':Path(f['state']),'allowed_parent':Path(f['parent']),'require_supervisor':False}
    report={}
    try:
        if action=='initialize':
            result=provision_collection(Path(f['config']),f['pin'],audit=audit,**kw)
        elif action=='enroll':
            p=Path(spec['audit_path']); data=p.read_bytes(); assert approval.digest(data)==spec['audit_sha256']
            raw,newpin=enroll_collection(Path(f['config']),f['pin'],encoded(req['receipt']),audit_records=[json.loads(line) for line in data.splitlines()],**kw)
            result={'config':json.loads(raw),'pin':newpin}
        elif action=='enroll_restore':
            raw,newpin=enroll_restored_collection(Path(f['config']),f['pin'],encoded(req['receipt']),state_root=kw['state_root'],allowed_parent=kw['allowed_parent'],audit_path=Path(spec['audit_path']),owner_observation_path=Path(spec['owner_observation_path']))
            result={'config':json.loads(raw),'pin':newpin}
        else:
            policy=Path(spec['policy_path']).read_bytes()
            if approval.digest(policy)!=spec['policy_pin']: raise ActionDeniedError('scope_changed')
            host=SnapshotHost(Path(f['config']),f['pin'],profile=f['profile'],console=sys.stdin,output=sys.stdout,cancelled=cancelled,audit=audit,documents_root=Path(f['docs']),approved_names=tuple(f['names']),**kw)
            if host.actor!=f['actor'] or host.path!=Path(f['target']) or host.collection_id!=f['collection_id']:
                log('scope_refused',config_collection=host.collection_id,expected_collection=f['collection_id'],config_path=str(host.path),expected_path=f['target']); raise ActionDeniedError('scope_mismatch')
            def answer(expires):
                raw=(root/'console.txt').read_bytes(); info=prompt_info(raw); review=json.loads(raw.splitlines()[-2]); review['policy_sha256']=spec['policy_pin']
                value=approval.await_decision(root,review,info['nonce'],expires,cancelled=cancelled,run_root=approval.W2B_OUT)
                terminal,_=approval.read(root/'review-terminal.json')
                if not value and terminal['outcome'] in ('expired','expired_or_cancelled') and time.monotonic()>=expires:
                    notified=time.monotonic(); print('Approval expired. No binding committed. Cleanup in progress.',flush=True)
                    put(root/'expiry-notified.json',{'at':notified,'deadline':expires,'challenge_sha256':terminal['challenge_sha256']})
                return value
            host._console_answer=answer
            if action=='bind': result=asdict(host.bind(f['collection_id'],'p1',policy))
            elif action=='mutate': result=asdict(host.mutate(policy,'p1',req['name'],operation=req['operation'],expected_revision=req.get('revision')))
            elif action=='backup':
                observer.phase='maintenance_backup'; result=asdict(host.backup(policy,'p1',Path(req['destination'])))
            elif action=='restore':
                observer.phase='maintenance_restore'; result=asdict(host.restore(policy,'p1',Path(req['backup']),Path(req['destination'])))
            elif action=='verify':
                observer.phase='maintenance_verify'; result=host.verify_collection(policy,'p1')
            elif action=='read':
                with host.collection(policy,'p1') as (service,_):
                    identity=[f['actor'],req['session'],req['turn'],req['question'],f['collection_id'],f['target'],f['pin']]
                    observer.phase='retrieve'
                    with evaluation(log,'read',identity,None,id(service.store._require_connection())):
                        result=service.retrieve(req['question'],session=req['session'],turn=req['turn'])
            elif action=='proof':
                with host.collection(policy,'p1') as (service,_):
                    identity=[f['actor'],req['session'],req['turn'],req['question'],f['collection_id'],f['target'],f['pin']]; observer.phase='retrieve'
                    with evaluation(log,'proof',identity,req['expires'],id(service.store._require_connection())):
                        proof=FrozenContext.retrieve(service,req['question'],session=req['session'],turn=req['turn'],expires=req['expires'])
                result={'proof_bytes':proof.proof_bytes.decode(),'context':proof.context,'identity':list(proof.identity),'expires':proof.expires}
            elif action=='check_proof':
                old=req['proof']; proof=FrozenContext(old['proof_bytes'].encode(),old['context'],tuple(old['identity']),old['expires'])
                with host.collection(policy,'p1') as (service,_):
                    identity=[f['actor'],req['session'],req['turn'],req['question'],f['collection_id'],f['target'],f['pin']]; observer.phase='retrieve'
                    with evaluation(log,'check_proof',identity,proof.expires,id(service.store._require_connection())):
                        proof.verify(service,req['question'],session=req['session'],turn=req['turn'])
                    result={'status':'verified'}
            elif action=='probe':
                with host.collection(policy,'p1',targets=tuple(Path(v) for v in req.get('targets',[]))) as (service,_):
                    if fault=='close': result={'status':'opened'}
                    else:
                        kind=req['probe']; rid=req['record_id']; other=R2BusinessMemory(service.store,PolicyAuthorizationGateway(_decode_rules(json.loads(policy))),f['actor'],audit,documents_root=Path(f['docs']),approved_names=f['names'],policy_version='p1')
                        def attempt():
                            result['probe_thread']=threading.get_ident()
                            try:
                                if kind=='foreign_recall': service.governed.recall(rid)
                                elif kind=='assembled_recall': other.governed.recall(rid)
                                elif kind=='foreign_verify': service.verify_collection()
                                elif kind=='assembled_backup': other.backup(Path(req['destination']),policy_metadata={'version':'p1'})
                                else: raise RuntimeError('unknown_probe')
                            except ActionDeniedError as exc: result['reason']=str(exc)
                        result={}; start=len(trace)
                        if kind.startswith('foreign'):
                            t=threading.Thread(target=attempt); t.start(); t.join(2); assert not t.is_alive()
                        else: attempt()
                        result['probe_trace']=trace[start:]; observer.phase='owner_recall'; identity=[f['actor'],rid,f['collection_id'],f['target'],f['pin']]
                        with evaluation(log,'owner_recall',identity,None,id(service.store._require_connection())):
                            result['owner_recall']=service.governed.recall(rid)['id']
            else: raise ValueError('unknown_command')
        if 'destination' in result: result['destination']=str(result['destination'])
        report['result']=result
    except Exception as exc:
        report.update(reason=str(exc),error=type(exc).__name__)
        if fault=='close' and any(o.unresolved for o in owners):
            report['reason']='cleanup_unresolved'; wait_barrier('close_unresolved')
    finally: audit.close()
    report.update(pid=os.getpid(),owner_thread=threading.get_ident(),authority_sha256=pin,trace=trace,forbidden_attempts=prohibited,
                  cleanup_verified=all(getattr(c,'closed_recorded',False) for c in connections) and all(not o._held and not o.unresolved for o in owners))
    put(root/'report.json',report); print('W2B_RESULT',flush=True)
    return 0 if 'result' in report else 2

if __name__=='__main__': raise SystemExit(main(*sys.argv[1:]))
