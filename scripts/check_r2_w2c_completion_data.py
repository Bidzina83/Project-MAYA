"""Six frozen pure-data observations; no SQLite or child execution."""
import copy
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]; DOC=ROOT/'docs/architecture'
sys.path.insert(0,str(ROOT/'src')); sys.path.insert(0,str(ROOT/'scripts'))
from project_maya.memory.r2_recovery import read, publish, sha, digest
from project_maya.memory.r2_snapshot_owner import Ownership
from project_maya.memory.r2_completion_receipt import validate_receipt, recoverable_publication
from project_maya.governance import ActionDeniedError
from project_maya.pilot_model_gate import strict_json
from r2_w2c_completion_history import verify_prior, Q01, ACCEPTED, pinned_json, verify_inventory
from r2_w2c_completion_evidence import validate_file_events, verify_restart_labels, verify_restart_scope

OUT=ROOT/'.codex-build/r2-w2c-completion-data-1'
FREEZE=DOC/'maya_r2_w2c_completion_source_freeze.json'
MAP=DOC/'maya_r2_w2c_completion_data_mapping.json'
APPROVAL=DOC/'maya_r2_w2c_completion_data_approval.json'
CONTROLS=[
    {'id':'F01','function':'historical','variants':['pinned_inventory','formatted','malformed','duplicate','nonfinite','digest_mismatch']},
    {'id':'F02','function':'retained_trace','variants':['retained_q01_trace','expected_counts','original_failure_preserved']},
    {'id':'F03','function':'trace_refusals','variants':['missing_destination','original_source','original_destination','original_writable','unknown_event']},
    {'id':'F04','function':'restart_labels','variants':['same_basename_distinct_keys','exact_scope','wrong_target']},
    {'id':'F05','function':'timing','variants':['valid','late_rename','late_readback','missing_closure','missing','partial','foreign','forged_join','late_authorization']},
    {'id':'F06','function':'publication','variants':['renamed','final_readback','missing_final','different_final','late_readback','short','flush','rename','temporary_readback','close']},
]


def refused(fn,reason=None):
    try: fn()
    except (ValueError,RuntimeError,ActionDeniedError) as exc:
        if reason is not None: assert str(exc)==reason,(str(exc),reason)
    else: raise AssertionError('expected_refusal')


def historical():
    assert verify_prior()==ACCEPTED
    def parse(raw,pin):
        if digest(raw)!=pin: raise ValueError('digest_mismatch')
        value=strict_json(raw)
        assert type(value) is dict
        return value
    raw=b'{\n  "value": 1\n}'
    assert parse(raw,digest(raw))=={'value':1}
    for invalid in (b'{',b'{"a":1,"a":2}',b'{"a":NaN}'):
        refused(lambda:parse(invalid,digest(invalid)))
    refused(lambda:parse(raw,'0'*64),'digest_mismatch')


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
    base=Q01/'R3-Q01'; owner=Ownership(base/'state',base/'collections')
    targets=[owner.parent/name/'business.sqlite3' for name in ('a-live','b-live')]
    labels=verify_restart_labels(owner,targets)
    assert targets[0].name==targets[1].name and len(set(labels.values()))==2
    for target in targets:
        grant={'targets':[str(target)],'id':'synthetic'}
        records=[{'target':str(target),'idempotency_key':'synthetic','decision':'allow'}]
        verify_restart_scope(labels[str(target)],owner.key(target),target,grant,records)
        other=next(p for p in targets if p!=target)
        refused(lambda:verify_restart_scope(labels[str(target)],owner.key(target),target,dict(grant,targets=[str(other)]),records),'restart_authority_scope')


def fixture():
    expected={'operation_id':'a'*32,'members':['b'*64],'observation_sha256':'c'*64,'observer_trace_sha256':'d'*64}
    return expected,{'join':copy.deepcopy(expected),'timing':{'rename_started':1,'final_verified':2,'observer_closed':3,'authorized':4,'deadline':5}}


def timing():
    expected,valid=fixture(); assert validate_receipt(valid,expected,5)==valid
    variants=[None,{'join':expected},dict(valid,join=dict(expected,operation_id='f'*32)),dict(valid,join=dict(expected,observer_trace_sha256='e'*64))]
    for field,value in (('rename_started',6),('final_verified',6),('authorized',6)):
        variants.append(dict(valid,timing=dict(valid['timing'],**{field:value})))
    missing=copy.deepcopy(valid); missing['timing'].pop('observer_closed'); variants.append(missing)
    for variant in variants: refused(lambda:validate_receipt(variant,expected,5))


def publication():
    expected,valid=fixture(); raw=b'exact observation'
    for fault in ('observation_renamed','observation_final_readback'):
        assert recoverable_publication(fault,raw,raw) and validate_receipt(valid,expected,5)==valid
        assert not recoverable_publication(fault,None,raw) and not recoverable_publication(fault,b'different',raw)
        late=dict(valid,timing=dict(valid['timing'],final_verified=6))
        refused(lambda:validate_receipt(late,expected,5),'eligibility_late')
    for suffix in ('short','flush','rename','temporary_readback','close'):
        assert not recoverable_publication('observation_'+suffix,raw,raw)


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
