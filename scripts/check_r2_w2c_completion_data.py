"""Six frozen pure-data observations; no SQLite or child execution."""
import copy
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]; DOC=ROOT/'docs/architecture'
sys.path.insert(0,str(ROOT/'src')); sys.path.insert(0,str(ROOT/'scripts'))
from project_maya.memory.r2_recovery import read, publish, sha, digest
from project_maya.memory.r2_snapshot_owner import ownership_key
from project_maya.memory.r2_completion_receipt import validate_admission, observation_readback
from project_maya.governance import ActionDeniedError
from project_maya.pilot_model_gate import strict_json
from r2_w2c_completion_history import verify_prior, Q01, ACCEPTED, pinned_json, verify_inventory
from r2_w2c_completion_evidence import validate_file_events, verify_restart_labels, verify_restart_scope, q08_targets, inspection_grant

OUT=ROOT/'.codex-build/r2-w2c-completion-data-2'
FREEZE=DOC/'maya_r2_w2c_completion_source_freeze_v2.json'
MAP=DOC/'maya_r2_w2c_completion_data_mapping_v2.json'
APPROVAL=DOC/'maya_r2_w2c_completion_data_approval_v2.json'
CONTROLS=[
    {'id':'F01','function':'historical','variants':['pinned_inventory','formatted','malformed','duplicate','nonfinite','digest_mismatch']},
    {'id':'F02','function':'retained_trace','variants':['retained_q01_trace','expected_counts','original_failure_preserved']},
    {'id':'F03','function':'trace_refusals','variants':['missing_destination','original_source','original_destination','original_writable','unknown_event']},
    {'id':'F04','function':'restart_labels','variants':['exact_planned_q08_paths','same_basename_distinct_keys','exact_scope','wrong_target','wrong_grant_fields','wrong_audit_fields']},
    {'id':'F05','function':'timing','variants':['valid','late_rename','late_readback','late_closure','missing_closure','missing','partial','foreign','forged_join_each_field','late_authorization','trace_timing_mismatch','closure_unverified','readback_mismatch','publication_unverified']},
    {'id':'F06','function':'publication','variants':['renamed','final_readback','missing_final','different_final','late_readback_retained','short','flush','rename','temporary_readback','close','observation_without_receipt']},
]


def refused(fn,reason=None):
    try: fn()
    except (ValueError,RuntimeError,ActionDeniedError) as exc:
        if reason is not None: assert str(exc)==reason,(str(exc),reason)
    else: raise AssertionError('expected_refusal')


def historical():
    assert verify_prior()==ACCEPTED
    raw=b'{\n  "value": 1\n}'
    assert strict_json(raw)=={'value':1}
    for invalid in (b'{',b'{"a":1,"a":2}',b'{"a":NaN}'):
        refused(lambda:strict_json(invalid))
    refused(lambda:pinned_json(Q01/'results.json','0'*64),'historical_manifest_hash:results.json')


def inputs():
    worker=pinned_json(Q01/'worker-result.json',ACCEPTED['worker_sha256'])
    row=worker['row']; originals=list(row['before']); scratch=Path(originals[0]).parent/'.r2-inspection'
    return row,originals,scratch


def retained_trace():
    row,originals,scratch=inputs(); events=row['file_events']
    validate_file_events(events,originals,scratch)
    assert len(events)==36
    assert [e['event'] for e in row['trace'] if e['event']!='sql']==['attempt','open','close']
    assert sum(e['event']=='exclusive_probe_attempt' for e in events)==sum(e['event']=='exclusive_probe_closed' for e in events)==2
    assert sum(e['event']=='access_boundary_verified' for e in events)==6
    assert sum(e['event']=='os.remove' and e['path'].endswith('inspection.sqlite3') for e in events)==1
    assert row['before']==row['after'] and not row['residue']
    assert pinned_json(Q01/'results.json',ACCEPTED['result_sha256'])['passed'] is False


def trace_refusals():
    row,originals,scratch=inputs(); events=row['file_events']; original=originals[0]
    rename={'event':'os.rename','role':'scratch','path':str(scratch/'example'),'destination_role':'scratch','flags':None}
    validate_file_events(events+[rename],originals,scratch)
    missing=dict(rename); missing.pop('destination_role')
    variants=[(missing,'file_event_shape'),(dict(rename,role='original',path=original),'original_rename'),
              (dict(rename,destination_role='original'),'original_rename'),
              ({'event':'open','role':'original','path':original,'destination_role':None,'flags':os.O_RDWR},'original_write_attempt'),
              ({'event':'unrecognized','role':'original','path':original},'unknown_file_event')]
    for event,reason in variants: refused(lambda:validate_file_events(events+[event],originals,scratch),reason)


def restart_labels():
    from check_r2_w2c_readonly import OUT as REMAINING
    base=REMAINING/'R3-Q08'; parent,targets=q08_targets(base)
    assert not base.exists() and targets==[base/'admission/Q08-admission-fixture/collections'/name/'business.sqlite3' for name in ('a-live','b-live')]
    labels=verify_restart_labels(parent,targets)
    assert targets[0].name==targets[1].name and len(set(labels.values()))==2
    for target in targets:
        label=labels[str(target)]; key=ownership_key(parent,target)
        grant=inspection_grant(base,[target],label)
        records=[{'event_type':'authorization.memory','decision':'allow','reason_code':'governance.policy_rule','actor_id':'synthetic-operator','capability':'memory.read','target':str(target),'operation':'reconcile','data_classification':'internal','idempotency_key':grant['id'],'metadata':{},'schema_version':1,'timestamp':'2026-12-21T00:00:00+00:00'}]
        verify_restart_scope(base,label,key,target,grant,records)
        other=next(p for p in targets if p!=target)
        refused(lambda:verify_restart_scope(base,label,key,target,dict(grant,targets=[str(other)]),records),'restart_authority_scope')
        for field,bad in (('actor','foreign'),('id','foreign'),('rules',[])):
            refused(lambda:verify_restart_scope(base,label,key,target,dict(grant,**{field:bad}),records),'restart_authority_scope')
        for field,bad in (('actor_id','foreign'),('capability','memory.write'),('operation','import'),('event_type','other'),('target',str(other)),('decision','deny'),('reason_code','wrong'),('idempotency_key','foreign'),('data_classification','other'),('metadata',{'extra':'value'}),('schema_version',2),('timestamp',None)):
            refused(lambda:verify_restart_scope(base,label,key,target,grant,[dict(records[0],**{field:bad})]),'restart_audit_scope')


def fixture(raw=b'exact observation',fault=None):
    expected={'operation_id':'a'*32,'members':['b'*64,'c'*64], 'manifest_sha256':'1'*64,'startup_sha256':'2'*64,'runner_sha256':'3'*64,'terminal_sha256':'4'*64,'ack_sha256':'5'*64,'observation_sha256':digest(raw),'final_readback_sha256':digest(raw),'observer_audit_sha256':'6'*64,'observer_trace_sha256':'7'*64}
    timing={'rename_started':1,'final_verified':2,'observer_closed':3}
    keys=expected['members']+['profile-'+'d'*64]
    publication={'timing':copy.deepcopy(timing),'publisher_error':fault,'rename_completed':True,'exact_readback':True,'expected_sha256':digest(raw),'final_readback_sha256':digest(raw),'readback_at':2}
    trace={'closure':{'locks':keys.copy(),'unlocks':list(reversed(keys)),'closed':True,'audit_closed':True},'timing':timing,'final_readback_sha256':digest(raw),'publication':publication}
    return expected,{'join':copy.deepcopy(expected),'timing':dict(timing,authorized=4,deadline=5)},trace,keys


def timing():
    expected,valid,trace,keys=fixture(); assert validate_admission(valid,expected,5,trace,keys)==valid
    for variant,reason in ((None,'eligibility_shape'),({'join':expected},'eligibility_shape'),(dict(valid,join=dict(expected,operation_id='f'*32)),'eligibility_join')):
        refused(lambda:validate_admission(variant,expected,5,trace,keys),reason)
    for field in expected:
        forged=dict(valid,join=dict(expected,**{field:'foreign'}))
        refused(lambda:validate_admission(forged,expected,5,trace,keys),'eligibility_join')
    for field in ('rename_started','final_verified','observer_closed','authorized'):
        fields=('rename_started','final_verified','observer_closed','authorized'); start=fields.index(field)
        times=dict(valid['timing'],**{k:6+i for i,k in enumerate(fields[start:])})
        late=dict(valid,timing=times); altered=copy.deepcopy(trace)
        altered['timing']={k:times[k] for k in fields[:3]}; altered['publication']['timing']=altered['timing'].copy(); altered['publication']['readback_at']=times['final_verified']
        refused(lambda:validate_admission(late,expected,5,altered,keys),'eligibility_late')
    missing=copy.deepcopy(valid); missing['timing'].pop('observer_closed')
    refused(lambda:validate_admission(missing,expected,5,trace,keys),'eligibility_timing_shape')
    altered=copy.deepcopy(trace); altered['timing']['observer_closed']=3.5; altered['publication']['timing']=altered['timing'].copy()
    refused(lambda:validate_admission(valid,expected,5,altered,keys),'eligibility_trace_identity')
    for field,bad in (('closed',False),('audit_closed',False),('locks',[]),('unlocks',[])):
        altered=copy.deepcopy(trace); altered['closure'][field]=bad
        refused(lambda:validate_admission(valid,expected,5,altered,keys),'observer_lock_evidence')
    altered=copy.deepcopy(trace); altered.pop('closure')
    refused(lambda:validate_admission(valid,expected,5,altered,keys),'observer_lock_evidence')
    altered=copy.deepcopy(trace); altered['final_readback_sha256']='0'*64
    refused(lambda:validate_admission(valid,expected,5,altered,keys),'observer_final_identity')
    altered=copy.deepcopy(trace); altered['publication']['rename_completed']=False
    refused(lambda:validate_admission(valid,expected,5,altered,keys),'observer_publication_identity')


def publication():
    raw=b'exact observation'
    for fault in ('observation_renamed','observation_final_readback'):
        expected,valid,trace,keys=fixture(raw,fault)
        def evidence(): return {'timing':{'rename_started':1},'publisher_error':fault,'rename_completed':True}
        observed=evidence(); assert observation_readback(observed,raw,raw,2,5)==digest(raw)
        observed['timing']['observer_closed']=3; observed['expected_sha256']=digest(raw); trace['publication']=observed
        assert validate_admission(valid,expected,5,trace,keys)==valid
        refused(lambda:validate_admission(None,expected,5,trace,keys),'eligibility_shape')
        for actual in (None,b'different'):
            observed=evidence(); refused(lambda:observation_readback(observed,actual,raw,2,5),'independent_observation_readback')
            assert observed['publisher_error']==fault and observed['readback_at']==2 and not observed['exact_readback']
        late=evidence(); refused(lambda:observation_readback(late,raw,raw,6,5),'observation_readback_deadline')
        assert late['publisher_error']==fault and late['rename_completed'] and late['exact_readback'] and late['readback_at']==late['timing']['final_verified']==6 and late['final_readback_sha256']==digest(raw)
        late['timing']['observer_closed']=7; late['expected_sha256']=digest(raw); trace['publication']=late; trace['timing']=late['timing'].copy()
        receipt=dict(valid,timing=dict(late['timing'],authorized=8,deadline=5))
        refused(lambda:validate_admission(receipt,expected,5,trace,keys),'eligibility_late')
    for suffix in ('short','flush','rename','temporary_readback','close'):
        incomplete={'timing':{},'publisher_error':'observation_'+suffix,'rename_completed':False}
        refused(lambda:observation_readback(incomplete,raw,raw,2,5),'observation_rename_unverified')
        assert 'final_verified' not in incomplete['timing']


def verify_source():
    freeze=strict_json(FREEZE.read_bytes()); assert freeze['pure_data_count']==6 and freeze['standalone_count']==9 and freeze['mapping_count']==94
    verify_inventory(ROOT,freeze['files'])
    assert strict_json(MAP.read_bytes())['controls']==CONTROLS


def validate_results():
    verify_source(); result=read(OUT/'results.json')
    assert result['source_freeze_sha256']==sha(FREEZE) and result['q01']==verify_prior() and result['failure'] is None and result['passed']==[c['id'] for c in CONTROLS]
    verify_inventory(OUT,result['evidence'],count=6)
    for control in CONTROLS:
        assert read(OUT/(control['id']+'.json'))=={'control':control,'passed':True}


def main():
    if not __debug__ or sys.argv[1:]!=['--execute-reviewed'] or not APPROVAL.exists(): raise SystemExit('Pure-data execution not authorized')
    assert read(APPROVAL)=={'approved':True,'source_freeze_sha256':sha(FREEZE)}
    verify_source(); accepted=verify_prior(); OUT.mkdir()
    def deny_effects(event,args):
        if event.startswith(('sqlite3.connect','socket.','subprocess.','os.system')): raise RuntimeError('pure_data_effect_forbidden')
    sys.addaudithook(deny_effects)
    passed=[]; failure=None
    for control in CONTROLS:
        try: globals()[control['function']](); passed.append(control['id'])
        except Exception as exc: failure={'id':control['id'],'type':type(exc).__name__,'reason':str(exc)}
        publish(OUT/(control['id']+'.json'),{'control':control,'passed':failure is None})
        if failure: break
    verify_source(); verify_prior()
    publish(OUT/'results.json',{'source_freeze_sha256':sha(FREEZE),'q01':accepted,'passed':passed,'failure':failure,'evidence':{p.name:sha(p) for p in OUT.glob('F*.json')}})
    return 0 if failure is None else 2


if __name__=='__main__': raise SystemExit(main())
