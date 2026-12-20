"""S-A configuration and provisioning executable cases, awaiting full gate freeze."""
from contextlib import closing
import io
import json
import threading
from pathlib import Path

import pytest

from project_maya.governance import ActionDeniedError, PolicyAuthorizationGateway, PolicyRule
from project_maya.memory.r2_host import _rules
from project_maya.memory.r2_snapshot_owner import (Ownership, SnapshotHost, AdmissionJournal, OperationIdentity,
                                                   provision_collection, enroll_collection, encoded, digest)
from project_maya.memory.r2_store import R2Store
from project_maya.pilot_model_gate import DurablePilotAudit


@pytest.fixture
def fixture(tmp_path):
    state=tmp_path/'state'; state.mkdir(); (state/'ownership').mkdir()
    parent=tmp_path/'collections'; parent.mkdir()
    docs=tmp_path/'documents'; docs.mkdir()
    target=parent/'collection'/'business.sqlite3'
    owner=Ownership(state,parent)
    with owner.acquire((target,),profile='fixture'):
        store=owner.create_collection(target); ident=store.collection_id()
    config={'version':1,'actor':'synthetic-operator','collection_id':ident,'destination':str(target),
            'rules':_rules(PolicyAuthorizationGateway((PolicyRule('memory.write',ident,'bind_policy','synthetic-operator'),))),
            'profile':'fixture','state_root':str(state),'allowed_parent':str(parent)}
    path=tmp_path/'config.json'; path.write_bytes(encoded(config))
    audit=DurablePilotAudit(tmp_path/'audit.jsonl')
    try:
        yield config,path,state,parent,docs,target,audit
    finally: audit.close()


def host(fixture, pin):
    config,path,state,parent,docs,target,audit=fixture
    return SnapshotHost(path,pin,state_root=state,allowed_parent=parent,profile='fixture',console=io.StringIO(),
                        output=io.StringIO(),cancelled=threading.Event(),audit=audit,documents_root=docs,approved_names=())


@pytest.mark.parametrize('case,reason',[('missing','config_invalid'),('invalid','config_invalid'),('duplicate','config_invalid'),
                                         ('changed','config_pin'),('foreign','profile_mismatch')],
                         ids=['S01.01','S01.02','S01.03','S01.04','S01.05'])
def test_configuration_refusal(fixture,monkeypatch,case,reason):
    config,path,*_=fixture
    pin=digest(path.read_bytes())
    if case=='missing': path.unlink()
    elif case=='invalid': path.write_bytes(b'{')
    elif case=='duplicate': path.write_bytes(b'{"version":1,"version":1}')
    elif case=='changed': path.write_bytes(encoded({**config,'actor':'other'}))
    else:
        path.write_bytes(encoded({**config,'profile':'other'})); pin=digest(path.read_bytes())
    def forbidden(*a,**k): pytest.fail('configuration failure reached database open')
    monkeypatch.setattr(R2Store,'_open',forbidden)
    with pytest.raises(ActionDeniedError,match=reason): host(fixture,pin)


@pytest.mark.parametrize('case',['wrong_actor','wrong_target','wrong_id','schema1','schema2'],
                         ids=['S01.06','S01.07','S01.08','S01.09','S01.10'])
def test_scope_and_schema_refusal(fixture,monkeypatch,case):
    config,path,state,parent,docs,target,audit=fixture
    if case=='wrong_actor': config['actor']='other'
    elif case=='wrong_target': config['destination']=str(parent.parent/'foreign.sqlite3')
    elif case=='wrong_id': config['collection_id']='0'*32
    else:
        with closing(R2Store(target)) as store:
            with store._require_connection() as db:
                db.execute("UPDATE memory_metadata SET value=? WHERE key='schema_version'",('1' if case=='schema1' else '2',))
    path.write_bytes(encoded(config)); pin=digest(path.read_bytes())
    def forbidden(*a,**k): pytest.fail('scope failure reached protected content')
    monkeypatch.setattr(R2Store,'get',forbidden); monkeypatch.setattr(R2Store,'candidate_ids',forbidden)
    if case=='wrong_actor':
        with pytest.raises(ActionDeniedError,match='host_exact_grant_required'):
            host(fixture,pin).bind(config['collection_id'],'p1',b'[]')
    elif case=='wrong_target':
        with pytest.raises(ActionDeniedError,match='scope_mismatch'): host(fixture,pin)
    else:
        with pytest.raises((ActionDeniedError,ValueError),match='scope_mismatch|wrong_r2_schema'):
            with host(fixture,pin).collection(b'[]','p1'): pytest.fail('invalid collection admitted')


def test_independent_enrollment(fixture):
    config,path,state,parent,docs,target,audit=fixture
    target=parent/'fresh'/'business.sqlite3'
    initial={'profile':'fixture','actor':'synthetic-operator','destination':str(target),'operation':'initialize',
             'state_root':str(state),'allowed_parent':str(parent),
             'rules':_rules(PolicyAuthorizationGateway((PolicyRule('memory.write',str(target),'initialize','synthetic-operator'),)))}
    path.write_bytes(encoded(initial)); pin=digest(path.read_bytes())
    receipt=provision_collection(path,pin,state_root=state,allowed_parent=parent,audit=audit)
    owner=Ownership(state,parent)
    with owner.acquire((target,),profile='fixture'):
        journal=AdmissionJournal(owner,target,profile='fixture')
        identity=OperationIdentity('fixture',journal.key,receipt['operation_id'],'synthetic-operator',pin)
        records=audit.read_operation(identity.operation_id)
        with pytest.raises(ActionDeniedError,match='operation_unresolved'): journal.require_ready()
    # This is a source probe of receipt verification only, not independent
    # supervisor qualification. The actual S01.15 mapping must run the owner
    # through the supervised command entry before recording this observation.
    with pytest.raises(ActionDeniedError,match='operation_unresolved'):
        enroll_collection(path,pin,encoded(receipt),state_root=state,allowed_parent=parent,audit_records=records)


def test_supervised_initialize_enroll(tmp_path):
    import sys
    from pathlib import Path
    import importlib.util
    root=tmp_path/'supervised'; root.mkdir()
    state=root/'state'; state.mkdir(); (state/'ownership').mkdir()
    parent=root/'collections'; parent.mkdir(); target=parent/'fresh'/'business.sqlite3'
    config={'profile':'fixture','actor':'synthetic-operator','destination':str(target),'operation':'initialize',
            'state_root':str(state),'allowed_parent':str(parent),
            'rules':_rules(PolicyAuthorizationGateway((PolicyRule('memory.write',str(target),'initialize','synthetic-operator'),)))}
    raw=encoded(config); path=root/'configuration.json'; path.write_bytes(raw); pin=digest(raw)
    (root/'command.json').write_bytes(encoded({'mode':'synthetic-sa','action':'initialize','profile':'fixture','config_pin':pin}))
    script=Path(__file__).resolve().parents[1]/'scripts/r2_sa_supervised_command.py'
    spec=importlib.util.spec_from_file_location('sa_supervisor_test',script)
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    assert module.run(root), (root/'command-result.json').read_text() if (root/'command-result.json').exists() else 'no report'
    observed=json.loads((root/'supervisor.json').read_bytes())
    assert observed['exit_code']==0 and not observed['forced'] and not observed['cleanup_unresolved']
    receipt=json.loads((root/'command-result.json').read_bytes())['result']
    records=[json.loads(line) for line in (root/'audit.jsonl').read_bytes().splitlines()]
    enrolled,pin2=enroll_collection(path,pin,encoded(receipt),state_root=state,allowed_parent=parent,audit_records=records)
    assert digest(enrolled)==pin2 and json.loads(enrolled)['collection_id']==receipt['collection_id']
    with Ownership(state,parent).acquire((target,),profile='fixture') as owner:
        store=owner.open(target,read_only=True); assert store.authority()=='unbound' and not store.pending()
