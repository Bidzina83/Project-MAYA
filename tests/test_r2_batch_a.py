from contextlib import closing
import json
from pathlib import Path
import sqlite3

import pytest

from project_maya.audit import AuditRecord
from project_maya.governance import ActionDeniedError, GovernanceDecision, PolicyAuthorizationGateway, PolicyRule
from project_maya.memory.r2_business import R2BusinessMemory, prepared, terms
from project_maya.memory.r2_store import R2Store, digest
from project_maya.memory.sqlite_vector import LocalSQLiteVectorRetriever
from project_maya.pilot_model_gate import DurablePilotAudit


def bind(service, **kwargs):
    from test_r2_host_coordinator import host, provision, bind as host_bind
    authority=provision(service.store.path,service.store.collection_id())
    if kwargs:
        raise ValueError('unsupported_fixture_arguments')
    return host_bind(service,host(service,authority=authority))


@pytest.fixture
def setup(tmp_path):
    docs=tmp_path/'docs'; docs.mkdir(); root=tmp_path/'collection'; root.mkdir()
    store=R2Store.initialize(root/'business.sqlite3'); audit=DurablePilotAudit(root/'audit.jsonl')
    names=('a.txt','b.txt','c.txt','d.txt','e.txt','f.txt')
    corpus=(b'Acme payment within 30 days of invoice.',b'Acme payment within 45 days.',
            b'Acme payment terms.',b'Acme payment',b'changed',b'\xef\xbb\xbf'+b'alpha '*300+b'\r\n\r\n'+b'beta '*300)
    ids={r['id'] for name in names for raw in corpus for r in prepared(name,raw,1)[1]}
    gateway=PolicyAuthorizationGateway((
        *(PolicyRule('memory.ingest','*',op,'operator') for op in ('import','refresh')),
        *(PolicyRule('memory.write','*',op,'operator') for op in ('remember','delete','remove')),
        *(PolicyRule('memory.write','collection',op,'operator') for op in ('verify','backup','restore')),
        PolicyRule('memory.read','business_document','search','operator'),
        *(PolicyRule('memory.read',rid,'recall','operator') for rid in sorted(ids))))
    service=R2BusinessMemory(store,gateway,'operator',audit,documents_root=docs,approved_names=names,policy_version='p1')
    assert bind(service).outcome=='committed'
    try:
        yield service,docs
    finally:
        audit.close(); store.close()


def seed(s,docs,name='a.txt',data=b'Acme payment within 30 days of invoice.'):
    (docs/name).write_bytes(data); return s.mutate(name)


def test_import_duplicate_distinct_provenance(setup):
    s,docs=setup; assert seed(s,docs).revision==1
    before=s.store.logical(); assert s.mutate('A.txt').outcome=='unchanged'; assert s.store.logical()==before
    assert seed(s,docs,'b.txt').outcome=='committed'; rows=s.store.logical()['records']
    assert len(rows)==2 and rows[0]['id']!=rows[1]['id'] and rows[0]['source_hash']==rows[1]['source_hash']


def test_refresh_remove_reimport_and_stale_proof(setup):
    s,docs=setup; seed(s,docs)
    with s.own(): old=s.retrieve('When must Acme pay?',session='s',turn='t')
    (docs/'a.txt').write_text('Acme payment within 45 days.',encoding='utf-8')
    with pytest.raises(ValueError,match='refresh_required'): s.mutate('a.txt')
    with pytest.raises(ValueError,match='stale_revision'): s.mutate('a.txt',operation='refresh',expected_revision=0)
    assert s.mutate('a.txt',operation='refresh',expected_revision=1).revision==2
    with s.own():
        with pytest.raises(ValueError,match='stale_source_proof'): s.verify_proof(old,session='s',turn='t')
        assert '45 days' in s.retrieve('Acme payment',session='s',turn='t')['context']
    assert s.mutate('a.txt',operation='remove',expected_revision=2).revision==3
    assert s.store.logical()['records']==[]
    with s.own(): assert s.retrieve('Acme payment',session='s',turn='t')['status']=='empty'
    assert s.mutate('a.txt',expected_revision=3).revision==4


def test_multichunk_exact_offsets_and_normalization(setup):
    s,docs=setup; raw=b'\xef\xbb\xbf'+b'alpha '*300+b'\r\n\r\n'+b'beta '*300
    seed(s,docs,data=raw); data=s.store.logical(); src,=data['sources']; chunks=sorted(data['records'],key=lambda r:r['chunk_index'])
    assert len(chunks)>2 and ''.join(r['content'] for r in chunks)==src['text']
    assert src['original_sha256']==digest(raw) and all(r['chunk_hash']!=src['source_hash'] for r in chunks)


@pytest.mark.parametrize('data',[b'',b'\xff',b'a\x00b',b'a'*65537,b'  '],ids=['empty','utf8','nul','oversize','blank'])
def test_invalid_input_unchanged(setup,data):
    s,docs=setup; before=s.verify_collection()
    with pytest.raises(ValueError): seed(s,docs,data=data)
    assert s.verify_collection()==before


@pytest.mark.parametrize('name',['../a.txt','a.md','C:/a.txt','CON.txt','a.txt:stream','a.txt/../b.txt','unapproved.txt'])
def test_invalid_path(setup,name):
    s,_=setup
    with pytest.raises(ValueError): s.mutate(name)
    assert s.store.logical()['records']==[]


def test_atomic_rollback(setup,monkeypatch):
    s,docs=setup; seed(s,docs); before=s.verify_collection(); (docs/'a.txt').write_text('changed',encoding='ascii')
    original=s.store._write_prepared
    def failure(db,records):
        original(db,records); raise OSError('injected')
    monkeypatch.setattr(s.store,'_write_prepared',failure)
    with pytest.raises(OSError): s.mutate('a.txt',operation='refresh',expected_revision=1)
    assert s.verify_collection()==before and not s.store.pending()


@pytest.mark.parametrize('stage',['intent','terminal','report'])
def test_audit_and_report_failure(setup,monkeypatch,stage):
    s,docs=setup; (docs/'a.txt').write_text('Acme payment',encoding='ascii'); original=s.audit.write
    def write(record):
        if record.event_type=='r2.memory.'+stage: raise OSError('injected')
        original(record)
    monkeypatch.setattr(s.audit,'write',write)
    def publish(_): raise OSError('report')
    if stage=='intent':
        with pytest.raises(OSError): s.mutate('a.txt')
        assert not s.store.documents() and not s.store.pending()
    else:
        result=s.mutate('a.txt',publish=publish if stage=='report' else None)
        assert result.outcome=='committed' and result.audit_unresolved and s.store.documents() and s.store.pending()
        with closing(R2Store(s.store.path)) as reopened:
            assert reopened.pending()==s.store.pending()
        with pytest.raises(ValueError,match='unresolved_mutation'): s.mutate('a.txt')


def test_denied_candidates_never_recalled_or_crowd(setup,monkeypatch,tmp_path):
    s,docs=setup
    for name in ('a.txt','b.txt','c.txt','d.txt','e.txt','f.txt'): seed(s,docs,name,b'Acme payment terms.')
    ids=sorted(r['id'] for r in s.store.documents()); allowed=ids[-1]
    gateway=PolicyAuthorizationGateway((PolicyRule('memory.read','business_document','search','operator'),
                                        PolicyRule('memory.read',allowed,'recall','operator')))
    s.backup(tmp_path/'backup',policy_metadata={'version':'p1'}); s.restore(tmp_path/'backup',tmp_path/'restored')
    with closing(R2Store(tmp_path/'restored/business.sqlite3')) as store:
        limited=R2BusinessMemory(store,gateway,'operator',s.audit,documents_root=docs,approved_names=(),policy_version='p2')
        assert bind(limited).outcome=='committed'
        original=store.get
        def read(rid):
            assert rid==allowed
            return original(rid)
        monkeypatch.setattr(store,'get',read)
        with limited.own():
            result=limited.retrieve('Acme payment terms',session='s',turn='t'); assert result['status']=='ready' and [r['id'] for r in result['records']]==[allowed]
        denied=R2BusinessMemory(store,PolicyAuthorizationGateway(()),'operator',s.audit,documents_root=docs,approved_names=(),policy_version='p3')
        with denied.own(): assert denied.retrieve('Acme payment',session='s',turn='t')['status']=='denied'


def test_question_proof_order_and_changed_record(setup):
    s,docs=setup; seed(s,docs); before=s.verify_collection()
    assert terms('When must Acme pay?')==('acme','pay')
    with s.own():
        proof=s.retrieve('When must Acme pay?',session='s',turn='t'); assert proof['status']=='ready'
        s.verify_proof(proof,session='s',turn='t')
        with pytest.raises(ValueError): s.verify_proof(proof,session='other',turn='t')
    assert s.verify_collection()==before
    row=s.store.documents()[0]; row['content']='tampered'
    with s.store._require_connection() as db: db.execute('update memory_records set document_json=? where record_id=?',(json.dumps(row),row['id']))
    with s.own(): assert s.retrieve('Acme payment',session='s',turn='t')['status']=='failed'


def test_backup_restore_restart_and_corruption(setup,tmp_path):
    s,docs=setup; seed(s,docs); expected=s.store.logical(); backup=tmp_path/'backup'; restored=tmp_path/'restored'
    assert s.backup(backup,policy_metadata={'version':'p1'}).outcome=='committed'
    assert s.restore(backup,restored).outcome=='committed'; target=restored/'business.sqlite3'
    with closing(R2Store(target)) as other:
        assert other.logical()==expected
        denied=R2BusinessMemory(other,PolicyAuthorizationGateway(()),'operator',s.audit,documents_root=docs,approved_names=(),policy_version='unbound')
        with denied.own(): assert denied.retrieve('Acme payment',session='s',turn='t')['status']=='denied'
        allowed=R2BusinessMemory(other,s.governed._gateway,'operator',s.audit,documents_root=docs,approved_names=(),policy_version='p1')
        with allowed.own(): assert allowed.retrieve('Acme payment',session='s',turn='t')['status']=='denied'
        with pytest.raises(ActionDeniedError): denied.bind_restored_policy()
        assert bind(allowed).outcome=='committed'
        with allowed.own(): assert allowed.retrieve('Acme payment',session='s',turn='t')['status']=='ready'
    with closing(R2Store(target)) as other:
        changed=R2BusinessMemory(other,s.governed._gateway,'operator',s.audit,documents_root=docs,approved_names=(),policy_version='p2')
        with changed.own(): assert changed.retrieve('Acme payment',session='s',turn='t')['status']=='denied'
    with closing(R2Store(s.store.path)) as restarted: assert restarted.logical()==expected
    with (backup/'business.sqlite3').open('ab') as f: f.write(b'bad')
    with pytest.raises(ValueError,match='backup_invalid'): s.restore(backup,tmp_path/'bad-restore')
    assert not (tmp_path/'bad-restore').exists()


def test_v1_schema_unchanged_and_v2_not_relabelled(tmp_path):
    old=tmp_path/'v1.sqlite3'
    with closing(LocalSQLiteVectorRetriever(old)): pass
    before=digest(old.read_bytes())
    with pytest.raises(ValueError,match='wrong_r2_schema'): R2Store(old)
    assert digest(old.read_bytes())==before
    new=tmp_path/'v2.sqlite3'
    with closing(R2Store.initialize(new)): pass
    with pytest.raises(ValueError,match='Unrecognized writable'): LocalSQLiteVectorRetriever(new)
    with closing(R2Store(new)): pass
    with pytest.raises(ValueError): R2Store(tmp_path/'missing.sqlite3')
    assert not (tmp_path/'missing.sqlite3').exists()


@pytest.mark.parametrize('metadata',[{}, {'version':'p1','secret':'dummy'}, {'version':1}, {'version':'p2'}])
def test_backup_metadata_rejection(setup,tmp_path,metadata):
    s,docs=setup; seed(s,docs)
    with pytest.raises(ValueError,match='invalid_backup_policy_metadata'): s.backup(tmp_path/'backup',policy_metadata=metadata)
    assert not (tmp_path/'backup').exists() and not s.store.pending()


@pytest.mark.parametrize('change',['extra','duplicate','policy','missing','sidecar'])
def test_restore_manifest_rejection(setup,tmp_path,change):
    s,docs=setup; seed(s,docs); backup=tmp_path/'backup'; s.backup(backup,policy_metadata={'version':'p1'})
    path=backup/'manifest.json'; value=json.loads(path.read_bytes())
    if change=='sidecar': (backup/'business.sqlite3-wal').touch()
    elif change=='duplicate': path.write_text(path.read_text()[:-1]+',"schema":"maya.r2.backup.v1"}',encoding='utf-8')
    else:
        if change=='extra': value['extra']='invalid'
        if change=='policy': value['policy']['secret']='dummy'
        if change=='missing': del value['logical_sha256']
        path.write_text(json.dumps(value),encoding='utf-8')
    with pytest.raises(ValueError): s.restore(backup,tmp_path/'restored')
    assert not (tmp_path/'restored').exists() and not s.store.pending()


@pytest.mark.parametrize('operation',['backup','restore'])
@pytest.mark.parametrize('fault',['intent','prepare','terminal','report'])
def test_publication_faults(setup,tmp_path,monkeypatch,operation,fault):
    s,docs=setup; seed(s,docs); backup=tmp_path/'backup'; target=tmp_path/'target'
    if operation=='restore': s.backup(backup,policy_metadata={'version':'p1'})
    original=s.audit.write
    def write(record):
        if record.operation==operation and record.event_type=='r2.memory.'+fault: raise OSError('injected')
        original(record)
    monkeypatch.setattr(s.audit,'write',write)
    if fault=='prepare':
        def fail(*a,**k): raise OSError('prepare')
        if operation=='backup': monkeypatch.setattr(s.store,'snapshot',fail)
        else: monkeypatch.setattr('project_maya.memory.r2_business.shutil.copyfile',fail)
    def publish(_): raise OSError('report')
    invoke=lambda: s.backup(target,policy_metadata={'version':'p1'},publish=publish if fault=='report' else None) if operation=='backup' else s.restore(backup,target,publish=publish if fault=='report' else None)
    if fault in {'intent','prepare'}:
        with pytest.raises(OSError): invoke()
        assert not target.exists() and not s.store.pending()
    else:
        result=invoke(); assert result.outcome=='committed' and result.audit_unresolved and target.exists()
        with closing(R2Store(s.store.path)) as reopened: assert reopened.pending()==[(result.operation_id,)]
        with closing(R2Store(target/'business.sqlite3')) as restored: assert restored.authority()=='unbound'


@pytest.mark.parametrize('commit',[False,True])
def test_mutation_readback_unavailable(setup,monkeypatch,commit):
    s,docs=setup; seed(s,docs); (docs/'a.txt').write_text('changed',encoding='ascii'); original=s.store.replace_source
    def fail(*a,**kw):
        if commit: original(*a,**kw)
        monkeypatch.setattr(s.store,'source',lambda *_: (_ for _ in ()).throw(OSError('readback')))
        raise OSError('commit_unknown')
    monkeypatch.setattr(s.store,'replace_source',fail)
    result=s.mutate('a.txt',operation='refresh',expected_revision=1)
    assert result.outcome=='uncertain' and result.audit_unresolved
    with closing(R2Store(s.store.path)) as reopened: assert reopened.pending()==[(result.operation_id,)]
