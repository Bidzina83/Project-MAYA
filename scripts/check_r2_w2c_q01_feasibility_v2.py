"""One positive verified-copy qualification; independent approval, default off."""
import json
import math
import msvcrt
import os
from pathlib import Path
import subprocess
import sys
import time
from contextlib import contextmanager

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src')); sys.path.insert(0,str(ROOT/'scripts'))
import check_r2_w2c_readonly as existing
from r2_w2c_q01_history_v2 import verify_prior
from project_maya.memory.r2_recovery import authorize_inspection, inspect_locked, publish, read, sha, digest, encoded
from project_maya.memory.r2_inspection import inventory
from project_maya.memory.r2_store import canonical
from project_maya.pilot_model_gate import DurablePilotAudit
from r2_w1_manual_input import release_process_handle

DOC=ROOT/'docs/architecture'
FREEZE=DOC/'maya_r2_w2c_q01_feasibility_freeze_v2.json'
MAPPING=DOC/'maya_r2_w2c_q01_feasibility_mapping_v2.json'
APPROVAL=DOC/'maya_r2_w2c_q01_feasibility_approval_v2.json'
PARENT=DOC/'maya_r2_w2c_source_freeze_v3_corrected.json'
PARENT_HASH='59da3daaaaecc5bc5ad08f883ec15a898d3a54c0bad96446b5733eb8f6d153b5'
OUT=ROOT/'.codex-build/r2-w2c-q01-feasibility-2'
CID='R3-Q01-FEASIBILITY-2'; BASE=OUT/'R3-Q01'; TARGET=BASE/'collections/a.sqlite3'
AUTHORITY=BASE/'inspection-authority.json'; REQUEST=OUT/'request.json'


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def manifest():
    require(__debug__ and APPROVAL.is_file(),'q01_not_authorized')
    require(sha(PARENT)==PARENT_HASH,'parent_freeze_binding')
    freeze=json.loads(FREEZE.read_bytes()); mapping=json.loads(MAPPING.read_bytes())
    require(freeze['parent_freeze_sha256']==PARENT_HASH and freeze['observation_count']==1,'freeze_scope')
    parent=json.loads(PARENT.read_bytes())
    for files in (parent['files'],freeze['files']):
        require(all(sha(ROOT/p)==h for p,h in files.items()),'source_binding')
    require(mapping['id']==CID and mapping['control']==existing.CONTROLS[0] and mapping['parent_freeze_sha256']==PARENT_HASH,'observation_binding')
    require(mapping['output']==str(OUT.relative_to(ROOT)).replace('\\','/') and mapping['deadline_seconds']==90 and not mapping['fault_injection'] and not mapping['retry'] and not mapping['full_gate_credit'],'observation_scope')
    provenance=existing.runtime()
    require(provenance['sqlite_version']=='3.50.4' and provenance['version'].startswith('3.13.14'),'runtime_version')
    require(all(parent['files'][str(Path(p).relative_to(ROOT)).replace('\\','/')]==h for p,h in provenance['binaries'].items()),'runtime_binary_binding')
    expected={'approved':True,'id':CID,'source_freeze_sha256':sha(FREEZE),'mapping_sha256':sha(MAPPING),'parent_freeze_sha256':PARENT_HASH,'runtime':provenance}
    require(read(APPROVAL)==expected,'q01_approval_binding')
    require(not existing.APPROVAL.exists() and not (DOC/'maya_r2_w2c_execution_approval_v3_corrected.json').exists(),'broader_approval_present')
    return mapping,provenance


def authority_from_mapping(mapping):
    a=mapping['authority']; target=canonical(OUT/a['target_relative'])
    require(target==TARGET and a['actor']=='synthetic-operator' and a['profile']=='q01-feasibility-fixture','authority_scope')
    require((a['capability'],a['operation'],a['decision'])==('memory.read','reconcile','allow'),'authority_grant')
    return {'actor':a['actor'],'id':digest(CID.encode()),'targets':[str(target)],
            'rules':[{'actor_id':a['actor'],'capability':a['capability'],'target':str(target),'operation':a['operation'],'decision':a['decision'],'reason_code':a['reason_code']}]}


@contextmanager
def observe_locks(events):
    original=msvcrt.locking
    def locking(fd,mode,count):
        result=original(fd,mode,count)
        events.append({'fd':fd,'mode':mode,'bytes':count,'at':time.monotonic()})
        return result
    msvcrt.locking=locking
    try: yield
    finally: msvcrt.locking=original


def lock_pair(events):
    return (len(events)==4 and [e['mode'] for e in events]==[msvcrt.LK_NBLCK]*2+[msvcrt.LK_UNLCK]*2
            and [e['fd'] for e in events[:2]]==[e['fd'] for e in reversed(events[2:])]
            and all(e['bytes']==1 for e in events))


def journal(owner):
    return {p.name:sha(p) for p in owner.directory.iterdir() if p.is_file() and not p.name.endswith('.owner')}


def validate(row,mapping):
    # Reuse the frozen standalone positive assertion set, not the ten-case runner.
    prior=existing.OUT; existing.OUT=OUT
    try: existing.validate_row(row,mapping['control'])
    finally: existing.OUT=prior
    require(row['schema']==3 and row['writer_mode']=='wal' and row['writer_state']==mapping['fixture'],'writer_state')
    require(lock_pair(row['setup_locks']) and lock_pair(row['inspection_locks']),'actual_lock_lifecycle')
    require(row['post_writer_close']==row['before']==row['after'],'original_preservation')
    require(row['reason'] is None and not row['residue'] and row['authority_sha256']==sha(AUTHORITY),'inspection_result')
    require(read(AUTHORITY)==authority_from_mapping(mapping),'authority_scope')
    audit=[json.loads(line) for line in (BASE/'inspection-audit.jsonl').read_bytes().splitlines()]
    require(len(audit)==1,'audit_count'); event=audit[0]; expected=read(AUTHORITY)
    require(all(event[k]==v for k,v in {'event_type':'authorization.memory','actor_id':expected['actor'],'decision':'allow','capability':'memory.read','operation':'reconcile','target':str(TARGET),'idempotency_key':expected['id']}.items()),'audit_exact_scope')
    require(0<row['started']<=row['finished']<=row['deadline'],'inspection_deadline')


def worker(request_pin):
    mapping,provenance=manifest()
    require(sha(REQUEST)==request_pin,'request_pin'); request=read(REQUEST)
    require(request['id']==CID and request['authority_sha256']==sha(AUTHORITY) and read(AUTHORITY)==authority_from_mapping(mapping),'worker_scope')
    require(request['freeze_sha256']==sha(FREEZE) and request['mapping_sha256']==sha(MAPPING) and request['runtime']==provenance,'worker_binding')
    deadline=request['deadline']; require(type(deadline) in (int,float) and math.isfinite(deadline) and deadline==request['started']+90 and time.monotonic()<deadline,'worker_deadline')
    # A retained exclusive claim prevents a direct second worker invocation.
    with (OUT/'worker-claimed').open('xb') as f:
        require(f.write(request_pin.encode())==len(request_pin),'worker_claim_write'); f.flush(); os.fsync(f.fileno())
    def prohibited(event,args):
        if event.startswith('socket.') or event in ('subprocess.Popen','os.system','os.startfile'):
            raise PermissionError('qualification_external_effect')
    sys.addaudithook(prohibited)
    phase='P2'; row={'id':'R3-Q01','started':request['started'],'deadline':deadline,'reason':None,'result':None,'fault_hits':[],'setup_locks':[],'inspection_locks':[],'trace':[],'file_events':[],'copy_events':[]}
    phase_index=0
    def checkpoint(name):
        nonlocal phase_index
        phase_index+=1
        publish(OUT/f'checkpoint-{phase_index:02}.json',{'phase':name,'at':time.monotonic(),'row':row})
    def observe(name,value):
        nonlocal phase
        row['copy_events'].append({'event':name,'value':value})
        if name=='inspection_directory_boundary': phase='P4'
        if name=='copy_after_close': phase='P6'
        checkpoint(phase)
    try:
        (BASE/'collections').mkdir(); (BASE/'state').mkdir(); (BASE/'state/ownership').mkdir()
        owner=existing.owner_for(BASE,deadline); profile=mapping['authority']['profile']
        with existing.trace_connections() as setup, observe_locks(row['setup_locks']):
            row['setup_trace']=setup
            with owner.acquire([TARGET],profile=profile):
                store=owner.open(TARGET,initialize=True)
                row['writer_mode']=store._execute('PRAGMA journal_mode').fetchone()[0]
                row['schema']=int(store._execute("SELECT value FROM memory_metadata WHERE key='schema_version'").fetchone()[0])
                row['initialized']={str(TARGET):store.collection_id()}
                row['writer_state']={'schema':row['schema'],'journal_mode':row['writer_mode'],'authority':store.authority(),**store.logical(),'pending':[r[0] for r in store.pending()]}
                require(row['writer_state']==mapping['fixture'],'writer_expected_state')
        require(not owner._held and not owner._stores and not owner.unresolved,'writer_close')
        row['post_writer_close']={str(TARGET):inventory(TARGET,deadline)}
        checkpoint('P2')
        require(set(row['post_writer_close'][str(TARGET)])=={''},'original_sidecar_after_writer_close')
        phase='P3'
        with observe_locks(row['inspection_locks']):
            with owner.acquire([TARGET],profile=profile):
                authority=read(AUTHORITY); require(sha(AUTHORITY)==request['authority_sha256'] and authority==authority_from_mapping(mapping),'authority_binding')
                audit=DurablePilotAudit(BASE/'inspection-audit.jsonl')
                try: authorize_inspection(authority,[TARGET],authority['rules'],audit)
                finally: audit.close()
                row['authority_sha256']=sha(AUTHORITY)
                row['journal_before']=journal(owner)
                row['before']={str(TARGET):inventory(TARGET,deadline)}
                require(row['before']==row['post_writer_close'],'original_changed_before_inspection')
                checkpoint('P3'); phase='P4'
                with existing.trace_connections() as events, existing.trace_files(owner,[TARGET],row['file_events']):
                    row['trace']=events
                    row['result']=inspect_locked(owner,TARGET,observe=observe)
                phase='P6'
                row['after']={str(TARGET):inventory(TARGET,deadline)}; row['journal_after']=journal(owner)
                row['residue']=[str(p) for p in (owner.parent/'.r2-inspection').glob('*')]
        require(not owner._held and not owner._stores and not owner.unresolved,'inspection_owner_cleanup')
        row['finished']=time.monotonic(); validate(row,mapping); checkpoint('P6')
        publish(OUT/'worker-result.json',{'passed':True,'phase':'P6','row':row,'pid':os.getpid(),'request_sha256':request_pin}); return 0
    except Exception as exc:
        if phase=='P4' and any(e['event']=='attempt' for e in row['trace']): phase='P5'
        row['failure']={'phase':phase,'type':type(exc).__name__,'reason':str(exc)}
        publish(OUT/'worker-result.json',{'passed':False,'phase':phase,'row':row,'pid':os.getpid(),'request_sha256':request_pin}); return 2


def parent():
    mapping,provenance=manifest()
    require(canonical(OUT)==OUT and not OUT.exists(),'q01_run_already_spent'); OUT.mkdir(); BASE.mkdir()
    try: verify_prior()
    except Exception as exc:
        publish(OUT/'results.json',{'id':CID,'passed':False,'phase':'P1','worker_started':False,'source_freeze_sha256':sha(FREEZE),'failure':{'type':type(exc).__name__,'reason':str(exc)}})
        return 2
    publish(AUTHORITY,authority_from_mapping(mapping))
    started=time.monotonic(); deadline=started+90
    publish(REQUEST,{'id':CID,'authority_sha256':sha(AUTHORITY),'freeze_sha256':sha(FREEZE),'mapping_sha256':sha(MAPPING),'runtime':provenance,'started':started,'deadline':deadline})
    request_pin=sha(REQUEST); process=None; forced=False; capture=None; error=None
    row={'id':CID,'passed':False,'phase':'P1','request_sha256':request_pin,'runtime':provenance,'source_freeze_sha256':sha(FREEZE)}
    try:
        with (OUT/'stdout.txt').open('xb') as out,(OUT/'stderr.txt').open('xb') as err:
            env={k:os.environ[k] for k in ('SYSTEMROOT','WINDIR','PATH','TEMP','TMP','USERPROFILE','LOCALAPPDATA','APPDATA','HOME') if k in os.environ}
            process=subprocess.Popen([str(existing.PY),'-I','-B',str(Path(__file__).resolve()),'--worker',request_pin],stdin=subprocess.DEVNULL,stdout=out,stderr=err,env=env)
            try: process.wait(timeout=max(0,deadline-time.monotonic()))
            except subprocess.TimeoutExpired:
                forced=True; process.kill(); process.wait(timeout=10)
            exited=time.monotonic(); handle=release_process_handle(process)
        capture=out.closed and err.closed
        row['process']={'pid':process.pid,'exit':process.returncode,'forced':forced,'handle_closed':handle,'capture_closed':capture,'exit_observed':exited,'closed_at':time.monotonic(),'deadline':deadline}
        require(not forced and handle and capture and row['process']['closed_at']<=deadline,'worker_exit_cleanup')
        result=read(OUT/'worker-result.json'); row['worker']=result; row['phase']=result['phase']
        require(result['pid']==process.pid and result['request_sha256']==request_pin,'worker_result_binding')
        require(result['passed'] and process.returncode==0,'worker_failed')
        row['phase']='P7'; validate(result['row'],mapping)
        require(result['row']['deadline']==deadline and result['row']['started']==started,'inherited_deadline_binding')
        observer=existing.owner_for(BASE,deadline); locks=[]
        require(mapping['observer']=={'profile':'q01-independent-observer','scope':'same synthetic target physical inventory and lock only','sqlite_opens':0},'observer_scope')
        with observe_locks(locks), existing.trace_connections() as observer_sql:
            with observer.acquire([TARGET],profile=mapping['observer']['profile']):
                require({str(TARGET):inventory(TARGET,deadline)}==result['row']['after'],'independent_original_readback')
                require(not list((TARGET.parent/'.r2-inspection').glob('*')),'independent_scratch_residue')
        require(lock_pair(locks) and not observer._held and not observer.unresolved and not observer_sql,'independent_lock_release')
        row['observer_locks']=locks; row['observer_sql']=observer_sql
        require(time.monotonic()<=deadline,'parent_deadline')
        row['passed']=True
    except Exception as exc:
        error={'type':type(exc).__name__,'reason':str(exc),'phase':row['phase']}
        if process is not None and process.returncode is None:
            process.kill(); process.wait(timeout=10); handle=release_process_handle(process)
            row['process']={'pid':process.pid,'exit':process.returncode,'forced':True,'handle_closed':handle,'capture_closed':out.closed and err.closed,'deadline':deadline}
        if (OUT/'worker-result.json').is_file() and 'worker' not in row:
            try: row['worker_unaccepted']=read(OUT/'worker-result.json')
            except Exception: row['worker_unaccepted']='unreadable'
        row['failure']=error
    finally:
        try: verify_prior(); manifest()
        except Exception as exc:
            row['passed']=False; row['integrity_failure']={'type':type(exc).__name__,'reason':str(exc)}
        row['evidence']={str(p.relative_to(OUT)):sha(p) for p in OUT.rglob('*') if p.is_file() and not p.name.endswith('.owner')}
        if row['passed'] and not all(sha(OUT/p)==h for p,h in row['evidence'].items()):
            row['passed']=False; row['failure']={'phase':'P7','reason':'evidence_readback'}
        if row['passed'] and time.monotonic()>deadline:
            row['passed']=False; row['failure']={'phase':'P7','reason':'evidence_deadline'}
        if row['passed']:
            def publication_deadline(step):
                if step=='rename': require(time.monotonic()<=deadline,'result_publication_deadline')
            try:
                publish(OUT/'results.json',row,step=publication_deadline)
                require(time.monotonic()<=deadline,'result_readback_deadline')
            except Exception as exc:
                row['passed']=False; row['failure']={'phase':'P7','reason':str(exc),'type':type(exc).__name__}
                publish(OUT/'result-publication-failure.json',row)
        else: publish(OUT/'results.json',row)
    return 0 if row['passed'] else 2


if __name__=='__main__':
    if sys.argv[1:]==['--execute-reviewed']: raise SystemExit(parent())
    if len(sys.argv)==3 and sys.argv[1]=='--worker': raise SystemExit(worker(sys.argv[2]))
    raise SystemExit('Q01 qualification not authorized')
