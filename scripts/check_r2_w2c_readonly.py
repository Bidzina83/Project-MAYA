"""Separately authorized SQLite read-only inspection qualification, default off."""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import time
from uuid import uuid4
import _sqlite3
from contextlib import contextmanager

ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'src')); sys.path.insert(0,str(ROOT/'scripts'))
from project_maya.memory.r2_recovery import History, authorize_inspection, inspect_locked, inspect_set, publish, sha, digest, encoded
from project_maya.memory.r2_snapshot_owner import Ownership
from project_maya.memory.r2_inspection import baseline, inventory
from project_maya.governance import ActionDeniedError
from project_maya.pilot_model_gate import DurablePilotAudit
from r2_w1_manual_input import release_process_handle

DOC=ROOT/'docs/architecture'; FREEZE=DOC/'maya_r2_w2c_continuation_source_freeze.json'; APPROVAL=DOC/'maya_r2_w2c_continuation_approval.json'; OUT=ROOT/'.codex-build/r2-w2c-continuation-1'
PY=ROOT/'.codex-build/maya-r1-l6-default-off-1-checks/extracted/Maya-R1-L6-Default-Off-1/python/python.exe'
CONTROLS=[dict(id='R3-Q01',stimulus='clean',reason=None,opens=1,closes=1),
          dict(id='R3-Q02',stimulus='empty_wal',reason='sidecar_unresolved',opens=0,closes=0),
          dict(id='R3-Q03',stimulus='shm',reason='sidecar_unresolved',opens=0,closes=0),
          dict(id='R3-Q04',stimulus='second_member_journal',reason='sidecar_unresolved',opens=0,closes=0),
          dict(id='R3-Q05',stimulus='copy_byte',reason='inspection_copy_mismatch',opens=0,closes=0),
          dict(id='R3-Q06',stimulus='original_wal_after_close',reason='inspection_changed',opens=1,closes=1),
          dict(id='R3-Q07',stimulus='validator_readback',reason='inspection_readback',opens=1,closes=1),
          dict(id='R3-Q08',stimulus='cleanup_cross_member_restart',reason='inspection_cleanup_unresolved',opens=1,closes=1),
          dict(id='R3-Q09',stimulus='independent_reference',reason=None,opens=1,closes=1),
          dict(id='R3-Q10',stimulus='missing_lease',reason='lease_required',opens=0,closes=0)]
SIDECAR=b'W2-C isolated synthetic sidecar'
for control in CONTROLS:
    control['assertions']=['original_file_access_trace','command_deadline','independent_copy_cleanup']
    if control['opens'] or control['stimulus']=='copy_byte': control['assertions'].append('verified_access_boundary')
    if control['stimulus']=='cleanup_cross_member_restart': control['assertions'].append('actual_enrolled_member_bind_refusal')
    if control['stimulus']=='missing_lease': control['assertions'].append('zero_file_access')
CONTROLS=CONTROLS[1:]
for control in CONTROLS:
    control['assertions'].append('typed_file_event_validation')
    if control['stimulus']=='cleanup_cross_member_restart': control['assertions']+=['distinct_restart_authority_keys','exact_restart_scope_and_profiles']
PRIOR_CONTROLS=CONTROLS[:6]
CONTROLS=CONTROLS[6:]
assert [c['id'] for c in CONTROLS]==['R3-Q08','R3-Q09','R3-Q10']


def runtime():
    # The qualification and acceptance launcher use the same extracted
    # Python, SQLite extension and DLL, not merely the same version string.
    exe=Path(sys.executable).resolve(); extension=Path(_sqlite3.__file__).resolve()
    binaries=[exe,extension,*sorted(exe.parent.glob('sqlite3.dll')),*sorted(exe.parent.glob('python3*.dll')),*sorted(exe.parent.glob('python3*._pth')),*sorted(exe.parent.glob('python3*.zip'))]
    require=exe==PY.resolve() and extension.is_relative_to(exe.parent) and any(p.name=='sqlite3.dll' for p in binaries)
    if not require: raise ValueError('sqlite_runtime_binding')
    return {'executable':str(exe),'version':sys.version,'sqlite_version':sqlite3.sqlite_version,
            'binaries':{str(p):sha(p) for p in binaries}}


@contextmanager
def trace_connections():
    events=[]; old=sqlite3.connect
    class Observed(sqlite3.Connection):
        def execute(self,sql,parameters=()):
            events.append({'event':'sql','connection':id(self),'statement':sql})
            return super().execute(sql,parameters)
        def close(self):
            result=super().close(); events.append({'event':'close','connection':id(self)}); return result
    def connect(path,*args,**kwargs):
        events.append({'event':'attempt','uri':str(path),'uri_enabled':kwargs.get('uri') is True})
        kwargs['factory']=Observed; con=old(path,*args,**kwargs); events.append({'event':'open','connection':id(con)}); return con
    sqlite3.connect=connect
    try: yield events
    finally: sqlite3.connect=old


@contextmanager
def trace_files(owner,paths,events):
    from project_maya.memory import r2_inspection
    active=True; original_probe=r2_inspection.verify_closed; original_boundary=r2_inspection.equivalent_boundary
    originals={os.path.normcase(str(p)+suffix) for p in paths for suffix in ('','-wal','-shm','-journal')}
    scratch=os.path.normcase(str(owner.parent/'.r2-inspection'))
    def kind(value):
        if not isinstance(value,(str,bytes,Path)): return None
        p=os.path.normcase(os.path.abspath(os.fsdecode(value)))
        if p in originals: return 'original'
        if p==scratch or p.startswith(scratch+os.sep): return 'scratch'
        return None
    def audit(event,args):
        if not active or event not in ('open','os.mkdir','os.remove','os.rmdir','os.rename'): return
        role=kind(args[0]); other=kind(args[1]) if event=='os.rename' else None
        if role or other:
            events.append({'event':event,'role':role,'path':os.fsdecode(args[0]),'destination_role':other,
                           'flags':args[2] if event=='open' else None})
    def probe(path):
        events.append({'event':'exclusive_probe_attempt','role':kind(path),'path':str(path)})
        result=original_probe(path)
        events.append({'event':'exclusive_probe_closed','role':kind(path),'path':str(path)})
        return result
    def boundary(reference,path):
        result=original_boundary(reference,path)
        events.append({'event':'access_boundary_verified','role':kind(path),'path':str(path),'sha256':result})
        return result
    sys.addaudithook(audit); r2_inspection.verify_closed=probe; r2_inspection.equivalent_boundary=boundary
    try: yield
    finally:
        active=False; r2_inspection.verify_closed=original_probe; r2_inspection.equivalent_boundary=original_boundary


def snapshot(paths): return {str(p):inventory(p) for p in paths}


def owner_for(base,deadline):
    owner=Ownership(base/'state',base/'collections'); owner.verified_inspection=True; owner.inspection_deadline=deadline
    return owner


@contextmanager
def admission_fixture(base):
    import check_r2_w2c as gate
    prior=gate.OUT; gate.OUT=base/'admission'; gate.OUT.mkdir()
    try:
        case=gate.CaseRun({'id':'Q08-admission'},uuid4().hex)
        yield case
    finally:
        if 'case' in locals(): case.cleanup()
        gate.OUT=prior


def authorize_fixture(base, paths, label):
    from r2_w2c_completion_evidence import inspection_grant
    policy=inspection_grant(base,paths,label)
    authority=base/(label+'-authority.json'); publish(authority,policy)
    pinned=sha(authority); loaded=json.loads(authority.read_bytes())
    assert sha(authority)==pinned and loaded==policy,'fixture_authority'
    audit=DurablePilotAudit(base/(label+'-audit.jsonl'))
    try: authorize_inspection(loaded,paths,loaded['rules'],audit)
    finally: audit.close()
    return pinned


def run_control(control,row):
    base=OUT/control['id']; base.mkdir(); (base/'collections').mkdir(); (base/'state').mkdir(); (base/'state'/'ownership').mkdir()
    deadline=time.monotonic()+90; row['deadline']=deadline
    owner=owner_for(base,deadline); p=owner.parent/'a.sqlite3'; paths=[p]
    stimulus=control['stimulus']
    if stimulus in ('second_member_journal','cleanup_cross_member_restart'): paths.append(owner.parent/'b.sqlite3')
    if stimulus=='cleanup_cross_member_restart':
        with admission_fixture(base) as case:
            fixtures=[case.make('E',name=name) for name in ('a','b')]
            paths=[Path(f['target']) for f in fixtures]; p=paths[0]
            owner=owner_for(case.base,deadline)
            from project_maya.memory.r2_snapshot_owner import SnapshotPolicyReview
            import threading
            for f in fixtures:
                target=Path(f['target'])
                admin=json.loads(Path(f['config']).read_bytes()); admin['profile']=f['profile']+'-restart'
                f['profile']=admin['profile']; case.config(f,admin,'restart-admin.json')
                review=SnapshotPolicyReview(Path(f['config']),f['pin'],profile=f['profile'],state_root=owner.root,allowed_parent=owner.parent,console=sys.stdin,output=sys.stdout,cancelled=threading.Event())
                assert review._load()==admin and admin['rules']==[{'actor_id':f['actor'],'capability':'memory.write','operation':'bind_policy','target':f['collection_id'],'decision':'allow','reason_code':'governance.policy_rule'}],'restart_admin_prerequisites'
                with owner.acquire([target],profile=f['profile']):
                    assert History(owner,base/'admission').chain(target),'healthy_history'
            row['admissible_fixtures']=[{'target':f['target'],'collection_id':f['collection_id'],'admin_pin':f['pin'],'admin_path':f['config'],'profile':f['profile']} for f in fixtures]
            row['setup_trace']=[]
            setup_reports=list((base/'admission').glob('*-initialize/report.json'))
            assert len(setup_reports)==2,'actual_provisioning_reports'
            for report_path in setup_reports:
                report=json.loads(report_path.read_bytes()); assert report['cleanup_verified'] and report['result']['outcome']=='unbound','provisioning_closed'
                row['setup_trace'].extend({'event':{'db_open':'open','db_close':'close'}[e['event']],'connection':str(report['pid'])+':'+str(e['connection'])} for e in report['trace'] if e['event'] in ('db_open','db_close'))
            row['initialized']={f['target']:f['collection_id'] for f in fixtures}
            assert len({e['connection'] for e in row['setup_trace'] if e['event']=='open'})>=2,'actual_provisioning_connections'
            row['setup_finished']=time.monotonic()
            deadline=time.monotonic()+90; row['deadline']=deadline; owner.inspection_deadline=deadline
            case.deadline=deadline
            _inspect_control(control,row,base,owner,paths,deadline,case=case,fixtures=fixtures)
        return
    initialized={}; row['initialized']=initialized
    with trace_connections() as setup_events:
        row['setup_trace']=setup_events
        with owner.acquire(paths,profile='fixture'):
            for target in paths:
                store=owner.open(target,initialize=True)
                assert store._execute('PRAGMA journal_mode').fetchone()==('wal',),'fixture_wal'
                initialized[str(target)]=store.collection_id()
                assert store.authority()=='unbound' and not store.pending() and store.logical()=={'sources':[],'records':[],'fts':[]},'fixture_state'
    assert not owner._held and not owner._stores,'fixture_close'
    assert sorted(x['connection'] for x in setup_events if x['event']=='open')==sorted(x['connection'] for x in setup_events if x['event']=='close'),'fixture_connection_closure'
    row['initialized']=initialized
    _inspect_control(control,row,base,owner,paths,deadline)


def _inspect_control(control,row,base,owner,paths,deadline,*,case=None,fixtures=None):
    from contextlib import nullcontext
    from check_r2_w2c import inspect_reference_locked
    from project_maya.memory import r2_recovery
    stimulus=control['stimulus']; p=paths[0]; initialized=row['initialized']
    row['post_writer_close']=snapshot(paths)
    assert all(set(v)=={''} for v in row['post_writer_close'].values()),'original_sidecar_after_writer_close'
    if stimulus=='empty_wal': Path(str(p)+'-wal').write_bytes(b'')
    if stimulus=='shm': Path(str(p)+'-shm').write_bytes(SIDECAR)
    if stimulus=='second_member_journal': Path(str(sorted(paths,key=owner.key)[-1])+'-journal').write_bytes(SIDECAR)
    row['before']=snapshot(paths); row['trace']=[]; row['copy_events']=[]; row['fault_hits']=[]; row['file_events']=[]
    journal_before={p.name:sha(p) for p in owner.directory.iterdir() if p.is_file() and not p.name.endswith('.owner')}
    row['journal_before']=journal_before
    def observe(name,value): row['copy_events'].append({'event':name,'value':value})
    owner.inspection_observe=observe
    def step(name,copy):
        if stimulus=='copy_byte' and name=='copy_before_verify':
            with copy.open('r+b') as stream:
                value=stream.read(1); stream.seek(0); stream.write(bytes([value[0]^1]))
            row['fault_hits'].append(name)
        if stimulus=='original_wal_after_close' and name=='copy_after_close':
            Path(str(p)+'-wal').write_bytes(SIDECAR); row['fault_hits'].append(name)
        if stimulus=='cleanup_cross_member_restart' and name=='copy_before_remove':
            row['fault_hits'].append(name); raise OSError('copy_remove_fault')
    if stimulus=='cleanup_cross_member_restart':
        # The separately launched worker exercises actual close/cleanup and
        # leaves residue for a fresh owner after process exit.
        request=base/'worker-request.json'; publish(request,{'base':str(base),'owner_base':str(case.base),'paths':[str(x) for x in paths],'freeze':sha(FREEZE),'deadline':deadline})
        process=subprocess.Popen([str(PY),'-I','-B',str(Path(__file__).resolve()),'--cleanup-worker',str(request)],stdin=subprocess.DEVNULL)
        try: code=process.wait(timeout=max(0,deadline-time.monotonic()))
        finally:
            if process.poll() is None: process.kill(); process.wait(timeout=10)
            handle_closed=release_process_handle(process)
        row['worker_exit']=code; row['worker_handle_closed']=handle_closed
        assert code==0 and handle_closed,'cleanup_worker_exit'
        worker=json.loads((base/'worker-result.json').read_bytes()); row.update(worker)
        from r2_w2c_completion_evidence import verify_restart_labels, q08_targets
        parent,planned=q08_targets(base); assert paths==planned and owner.parent==parent,'q08_target_identity'
        refusals=[]; admissions=[]; restart_access=[]
        labels=verify_restart_labels(parent,paths); row['restart_authorities']=[]
        for target,f in zip(paths,fixtures):
            other=owner_for(case.base,deadline); profile=f['profile']+'-inspection'
            with other.acquire([target],profile=profile):
                label=labels[str(target)]; pin=authorize_fixture(base,[target],label)
                row['restart_authorities'].append({'target':str(target),'key':other.key(target),'profile':profile,'label':label,'sha256':pin,'audit_sha256':sha(base/(label+'-audit.jsonl'))})
                restart_files=[]
                with trace_connections() as events, trace_files(other,paths,restart_files):
                    for action in (lambda:inspect_locked(other,target),):
                        try: action()
                        except ActionDeniedError as exc: refusals.append(str(exc))
                        else: raise AssertionError('residue_guard_missing')
                    assert not events,'restart_sql_attempt'
                assert not any(e['role']=='original' or e['event'] in ('os.mkdir','os.remove','os.rmdir','os.rename') for e in restart_files),'restart_file_access'
                restart_access.append(restart_files)
            admission=case.member_refusal(f,'bind',expected_target=target)
            assert admission['refusal']=='inspection_cleanup_unresolved','actual_admission_residue'
            refusals.append(admission['refusal']); admissions.append({'target':str(target),'profile':f['profile'],'report':str(admission['root']/'report.json'),'sha256':sha(admission['root']/'report.json')})
        row['restart_refusals']=refusals; row['admission_reports']=admissions; row['restart_file_events']=restart_access
        assert refusals==['inspection_cleanup_unresolved']*4,'cross_member_residue'
        row['restart_scope']='healthy_enrolled_then_actual_bind_admission'
    else:
        original=r2_recovery.facts
        def bad_facts(store):
            row['fault_hits'].append('validator_readback'); raise ActionDeniedError('inspection_readback')
        with (nullcontext() if stimulus=='missing_lease' else owner.acquire(paths,profile='fixture')):
            row['authority_sha256']=authorize_fixture(base,paths,'inspection')
            with trace_connections() as events, trace_files(owner,paths,row['file_events']):
                row['trace']=events; row['reason']=None; row['result']=None
                if stimulus=='validator_readback': r2_recovery.facts=bad_facts
                try:
                    if stimulus=='second_member_journal': row['result']=inspect_set(owner,paths)
                    elif stimulus=='independent_reference': row['result']=inspect_reference_locked(owner,p,observe=observe)
                    else: row['result']=inspect_locked(owner,p,step=step,observe=observe)
                except ActionDeniedError as exc: row['reason']=str(exc)
                finally: r2_recovery.facts=original
                if stimulus=='original_wal_after_close':
                    try: inspect_locked(owner,p)
                    except ActionDeniedError as exc: row['repeat_refusal']=str(exc)
                    else: raise AssertionError('repeat_inspection_allowed')
                    assert row['repeat_refusal']=='sidecar_unresolved','repeat_reason'
        assert not owner._held and not owner._stores and not owner.unresolved,'inspection_owner_cleanup'
    row['after']=snapshot(paths); row['finished']=time.monotonic()
    assert row['finished']<=deadline,'inspection_command_deadline'
    row['journal_after']={p.name:sha(p) for p in owner.directory.iterdir() if p.is_file() and not p.name.endswith('.owner')}
    assert row['journal_after']==journal_before,'journal_changed'
    if stimulus=='original_wal_after_close':
        assert row['after'][str(p)]['-wal']['sha256']==digest(SIDECAR),'changed_wal_digest'
        assert {k:v for k,v in row['after'][str(p)].items() if k!='-wal'}==row['before'][str(p)],'original_main_changed'
    else: assert row['before']==row['after'],'original_inventory_changed'
    residue=list((owner.parent/'.r2-inspection').glob('*'))
    row['residue']=[str(x) for x in residue]
    assert bool(residue)==(stimulus=='cleanup_cross_member_restart'),'scratch_residue'
    if stimulus=='clean':
        result=row['result']; assert result=={'id':initialized[str(p)],'authority':'unbound','pending':[],'logical':digest(encoded({'sources':[],'records':[],'fts':[]})),'manifest_logical':digest(json.dumps({'sources':[],'records':[],'fts':[]},sort_keys=True).encode()),'integrity':'ok','physical':row['before'][str(p)]['']['sha256']},'copy_state'
    if stimulus=='independent_reference':
        result=row['result']; assert result['metadata']['r2_collection_id']==initialized[str(p)] and result['metadata']['r2_authority']=='unbound' and result['metadata']['schema_version']=='3' and not any(result[k] for k in ('sources','records','fts','pending')) and result['integrity']=='ok','independent_reference_state'
    validate_row(row,control)


def cleanup_worker(request):
    req=json.loads(request.read_bytes()); base=Path(req['base']); paths=[Path(p) for p in req['paths']]
    assert request==OUT/'R3-Q08/worker-request.json' and base==request.parent and req['freeze']==sha(FREEZE) and APPROVAL.is_file(),'worker_authority'
    authorized_freeze()
    runtime()
    owner_base=Path(req['owner_base']); assert owner_base==base/'admission/Q08-admission-fixture','worker_scope'
    assert paths==[owner_base/'collections/a-live/business.sqlite3',owner_base/'collections/b-live/business.sqlite3'],'worker_scope'
    assert not (base/'worker-result.json').exists(),'worker_already_used'
    owner=owner_for(owner_base,req['deadline']); row={'copy_events':[],'fault_hits':[],'reason':None,'result':None,'file_events':[]}
    def observe(name,value): row['copy_events'].append({'event':name,'value':value})
    def step(name,copy):
        if name=='copy_before_remove': row['fault_hits'].append(name); raise OSError('copy_remove_fault')
    with owner.acquire(paths,profile='fixture'):
        row['authority_sha256']=authorize_fixture(base,paths,'inspection')
        with trace_connections() as events, trace_files(owner,paths,row['file_events']):
            row['trace']=events
            try: row['result']=inspect_locked(owner,paths[0],states=baseline(owner,paths),step=step,observe=observe)
            except ActionDeniedError as exc: row['reason']=str(exc)
    assert not owner._held and not owner._stores and not owner.unresolved,'worker_close'
    publish(base/'worker-result.json',row); return 0


def validate_row(row,control,*,output=None):
    output=OUT if output is None else output
    assert row['id']==control['id'] and row['reason']==control['reason'],'control_reason'
    assert row['authority_sha256']==sha(output/row['id']/'inspection-authority.json'),'fixture_authority_binding'
    trace=row['trace']; events=[x for x in trace if x['event']!='sql']
    assert row['journal_before']==row['journal_after'],'journal_inventory'
    assert row['finished']<=row['deadline'],'command_deadline'
    assert [x['event'] for x in events]==(['attempt','open','close'] if control['opens'] else []),'connection_lifecycle'
    if events:
        assert '/.r2-inspection/' in events[0]['uri'] and events[0]['uri'].endswith('/inspection.sqlite3?mode=ro') and events[0]['uri_enabled'],'copy_only_uri'
        assert events[1]['connection']==events[2]['connection'],'same_connection'
        assert [x['statement'] for x in trace if x['event']=='sql'][:2]==['PRAGMA query_only=ON','PRAGMA query_only'],'query_only_first'
    copies=row['copy_events']; creates=[x for x in copies if x['event']=='copy_created']
    assert all(set(v)=={''} for v in row['post_writer_close'].values()),'clean_writer_close'
    assert sorted(x['connection'] for x in row['setup_trace'] if x['event']=='open')==sorted(x['connection'] for x in row['setup_trace'] if x['event']=='close'),'setup_close'
    expected_copy=control['stimulus'] not in ('empty_wal','shm','second_member_journal','missing_lease')
    assert len(creates)==int(expected_copy),'copy_creation_count'
    if expected_copy:
        original=next(iter(row['before'].values()))['']; copied=next(x['value'] for x in copies if x['event']=='copy_before_open')
        assert copied['identity']!=original['identity'] and copied['bytes']==original['bytes'],'copy_identity'
        assert len([x for x in copies if x['event']=='original_exclusive_probe_closed'])==1,'original_close_probe'
        assert len([x for x in copies if x['event']=='inspection_directory_boundary'])==1 and len([x for x in copies if x['event']=='inspection_file_boundary'])==1,'copy_access_boundary'
        assert (copied['sha256']==original['sha256'])==(control['stimulus']!='copy_byte'),'copy_digest'
        assert [x['value'] for x in copies if x['event']=='copy_cleanup']==[control['stimulus']!='cleanup_cross_member_restart'],'copy_cleanup'
        remaining=next(x['value'] for x in copies if x['event']=='copy_after_close')
        assert remaining['']['identity']==copied['identity'] and remaining['']['sha256']==copied['sha256'],'copy_post_read_hash'
    from r2_w2c_completion_evidence import validate_file_events
    file_events=row['file_events']; originals=list(row['before']); scratch=Path(originals[0]).parent
    if control['stimulus']=='cleanup_cross_member_restart': scratch=scratch.parent
    validate_file_events(file_events,originals,scratch/'.r2-inspection',allowed_wal=originals[0]+'-wal' if control['stimulus']=='original_wal_after_close' else None)
    if not expected_copy:
        assert not any(e['role']=='scratch' for e in file_events),'unexpected_scratch_access'
    if control['stimulus']=='missing_lease': assert not file_events,'missing_lease_file_access'
    if expected_copy:
        assert any(e['event']=='exclusive_probe_closed' and e['role']=='original' for e in file_events),'actual_probe'
        assert any(e['event']=='open' and e['role']=='scratch' and e['path'].endswith('inspection.sqlite3') and e['flags'] & os.O_CREAT for e in file_events),'actual_copy_create'
        assert any(e['event']=='access_boundary_verified' and e['path'].endswith('inspection.sqlite3') for e in file_events),'actual_copy_boundary'
        removed=[e for e in file_events if e['event']=='os.remove' and e['role']=='scratch' and e['path'].endswith('inspection.sqlite3')]
        assert len(removed)==int(control['stimulus']!='cleanup_cross_member_restart'),'copy_removal_attempt'
    expected_fault={'copy_byte':'copy_before_verify','original_wal_after_close':'copy_after_close','validator_readback':'validator_readback','cleanup_cross_member_restart':'copy_before_remove'}.get(control['stimulus'])
    assert row['fault_hits']==([expected_fault] if expected_fault else []),'exact_fault'
    if control['reason'] is not None: assert row['result'] is None,'unexpected_state'
    if control['stimulus']=='original_wal_after_close':
        assert row['repeat_refusal']=='sidecar_unresolved' and len(row['before'])==1,'changed_original_refusal'
        before=next(iter(row['before'].values())); after=next(iter(row['after'].values()))
        assert after['-wal']['sha256']==digest(SIDECAR) and {k:v for k,v in after.items() if k!='-wal'}==before,'changed_original_inventory'
    else: assert row['before']==row['after'],'original_inventory'
    if control['stimulus']=='cleanup_cross_member_restart':
        assert row['worker_exit']==0 and row['worker_handle_closed'] and row['restart_refusals']==['inspection_cleanup_unresolved']*4 and len(row['residue'])==1 and row['restart_scope']=='healthy_enrolled_then_actual_bind_admission','restart_refusal_evidence'
        assert len(row['admissible_fixtures'])==len(row['admission_reports'])==2,'admissible_targets'
        assert len({x['profile'] for x in row['admission_reports']})==2,'distinct_restart_profiles'
        assert len(row['restart_file_events'])==2 and all(not any(e['role']=='original' or e['event'] in ('os.mkdir','os.remove','os.rmdir','os.rename') for e in events) for events in row['restart_file_events']),'restart_access_evidence'
        for events in row['restart_file_events']: validate_file_events(events,originals,scratch/'.r2-inspection')
        for fixture,report in zip(row['admissible_fixtures'],row['admission_reports']):
            assert fixture['target']==report['target'] and fixture['profile']==report['profile'] and sha(Path(fixture['admin_path']))==fixture['admin_pin'],'eligible_config_binding'
            assert sha(Path(report['report']))==report['sha256'],'restart_report_hash'
            observed=json.loads(Path(report['report']).read_bytes())
            assert observed['refusal']=='inspection_cleanup_unresolved' and observed['refusal_target']==report['target'] and 'result' not in observed,'restart_report'
            assert not any(e['event'] in ('sqlite_connect','db_open','protected_read','inspection_copy_created','original_file_access') for e in observed['trace']),'restart_admission_access'
        stage=Path(row['residue'][0]); members=json.loads((stage/'members.json').read_bytes())
        keys=sorted(digest(os.path.normcase(p).encode()) for p in row['initialized'])
        assert members==keys and stage.name==digest('-'.join(keys).encode()) and (stage/'inspection.sqlite3').is_file(),'residue_membership'
        from r2_w2c_completion_evidence import verify_restart_scope, verify_restart_labels, q08_targets
        base=output/row['id']; parent,planned=q08_targets(base); labels=verify_restart_labels(parent,planned)
        assert set(row['initialized'])==set(labels),'q08_target_identity'
        authorities=row['restart_authorities']; assert len(authorities)==2 and {a['label'] for a in authorities}==set(labels.values()),'restart_label_set'
        assert {a['profile'] for a in authorities}=={f['profile']+'-inspection' for f in row['admissible_fixtures']},'distinct_inspection_profiles'
        for a in authorities:
            label=a['label']; target=a['target']; key=digest(os.path.normcase(target).encode())
            assert labels[target]==label=='restart-'+key and a['key']==key and a['profile']==next(f['profile'] for f in row['admissible_fixtures'] if f['target']==target)+'-inspection','restart_label_target'
            authority=base/(label+'-authority.json'); audit=base/(label+'-audit.jsonl')
            assert sha(authority)==a['sha256'] and sha(audit)==a['audit_sha256'],'restart_authority_hashes'
            grant=json.loads(authority.read_bytes()); records=[json.loads(line) for line in audit.read_bytes().splitlines()]
            verify_restart_scope(base,label,key,target,grant,records)
    else: assert not row['residue'],'unexpected_residue'
    if control['stimulus'] in ('empty_wal','shm','second_member_journal'):
        suffix={'empty_wal':'-wal','shm':'-shm','second_member_journal':'-journal'}[control['stimulus']]
        present=[v[suffix] for v in row['before'].values() if suffix in v]
        expected=b'' if suffix=='-wal' else SIDECAR
        assert len(present)==1 and present[0]['bytes']==len(expected) and present[0]['sha256']==digest(expected),'sidecar_stimulus'
    if control['stimulus']=='clean':
        p=next(iter(row['initialized'])); state=row['result']; empty={'sources':[],'records':[],'fts':[]}
        assert state=={'id':row['initialized'][p],'authority':'unbound','pending':[],'logical':digest(encoded(empty)),'manifest_logical':digest(json.dumps(empty,sort_keys=True).encode()),'integrity':'ok','physical':row['before'][p]['']['sha256']},'qualified_state'
    if control['stimulus']=='independent_reference':
        state=row['result']; p=next(iter(row['initialized']))
        assert state['metadata']['r2_collection_id']==row['initialized'][p] and state['metadata']['r2_authority']=='unbound' and state['metadata']['schema_version']=='3' and not any(state[k] for k in ('sources','records','fts','pending')) and state['integrity']=='ok','qualified_reference_state'


def authorized_freeze():
    from r2_w2c_q01_history_v2 import pinned_json, verify_inventory
    from project_maya.memory.r2_recovery import read
    pin=sha(FREEZE)
    assert read(APPROVAL)=={'approved':True,'source_freeze_sha256':pin},'continuation_approval'
    freeze=pinned_json(FREEZE,pin)
    assert freeze['mapping_count']==94 and freeze['standalone_count']==3 and freeze['accepted_standalone_count']==6 and freeze['pure_data_count']==6,'continuation_inventory'
    verify_inventory(ROOT,freeze['files'],count=freeze['file_count'])
    return freeze


def accepted_history(provenance):
    from r2_w2c_continuation_history import verify_accepted, OLD, OLD_SHA, PARENT_SHA
    from r2_w2c_q01_history_v2 import pinned_json
    binding=verify_accepted(provenance)
    prior=pinned_json(OLD/'results.json',OLD_SHA)
    parent=pinned_json(DOC/'maya_r2_w2c_completion_source_freeze_v2.json',PARENT_SHA)
    parent_mapping=pinned_json(DOC/'maya_r2_w2c_remaining_mapping_v2.json',parent['files']['docs/architecture/maya_r2_w2c_remaining_mapping_v2.json'])
    assert parent_mapping['controls']==PRIOR_CONTROLS+CONTROLS,'prior_mapping_join'
    for row,control in zip(prior['controls'],PRIOR_CONTROLS): validate_row(row,control,output=OLD)
    return binding


def validate_qualification(provenance):
    from r2_w2c_completion_history import verify_prior
    from r2_w2c_q01_history_v2 import verify_inventory
    binding=accepted_history(provenance)
    result=json.loads((OUT/'results.json').read_bytes())
    assert result['source_freeze_sha256']==sha(FREEZE) and result['runtime']==provenance and result['passed'] is True and result['failure'] is None,'qualification_binding'
    assert [x['id'] for x in result['controls']]==[x['id'] for x in CONTROLS],'qualification_inventory'
    assert result['not_passed']==[] and read_mapping()==CONTROLS,'qualification_mapping'
    assert result['q01']==verify_prior(),'accepted_q01_binding'
    assert result['accepted_history']==binding,'accepted_history_binding'
    verify_inventory(OUT,result['evidence'])
    for row,control in zip(result['controls'],CONTROLS):
        assert row==json.loads((OUT/(row['id']+'.json')).read_bytes()) and row['passed'] is True,'qualification_row'
        validate_row(row,control)


def main():
    from check_r2_w2c import verify_prior
    if not __debug__ or sys.argv[1:]!=['--execute-reviewed'] or not APPROVAL.exists(): raise SystemExit('W2-C read-only qualification not authorized')
    freeze=authorized_freeze(); provenance=runtime()
    assert all(Path(p).is_relative_to(ROOT) and freeze['files'][str(Path(p).relative_to(ROOT)).replace('\\','/')]==h for p,h in provenance['binaries'].items())
    binding=accepted_history(provenance); assert read_mapping()==CONTROLS; accepted=verify_prior(); OUT.mkdir()
    results=[]; failure=None
    for control in CONTROLS:
        cid=control['id']; row={'id':cid,'passed':False}
        try: run_control(control,row); row['passed']=True; results.append(row)
        except Exception as exc:
            failure={'id':cid,'error':type(exc).__name__,'reason':str(exc)}; row['failure']=failure
        finally: publish(OUT/(cid+'.json'),row)
        if failure: break
    assert accepted_history(provenance)==binding
    assert all(sha(ROOT/p)==h for p,h in freeze['files'].items()),'source_changed'
    evidence={str(p.relative_to(OUT)):sha(p) for p in OUT.rglob('*') if p.is_file() and not p.name.endswith('.owner')}
    publish(OUT/'results.json',{'source_freeze_sha256':sha(FREEZE),'runtime':provenance,'q01':accepted,'accepted_history':binding,'passed':failure is None and len(results)==3,'controls':results,'failure':failure,'evidence':evidence,'not_passed':[c['id'] for c in CONTROLS if c['id'] not in [r['id'] for r in results]]})
    return 0 if failure is None else 2


def read_mapping():
    return json.loads((DOC/'maya_r2_w2c_continuation_mapping.json').read_bytes())['controls']


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--cleanup-worker': raise SystemExit(cleanup_worker(Path(sys.argv[2])))
    raise SystemExit(main())
