"""C01-C13 central-boundary controls; C14 is the full regression run."""
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

import pytest

from project_maya.governance import ActionDeniedError, PolicyAuthorizationGateway, PolicyRule
from project_maya.memory.provider import HermesMemoryProvider
from project_maya.memory.retriever import GovernedMemoryRetriever, MemoryRetriever
from project_maya.memory.r2_business import R2BusinessMemory
from project_maya.memory.r2_store import R2Store
from test_r2_batch_a import setup, seed, bind


def restored(s,docs,tmp_path, gateway=None):
    s.backup(tmp_path/'backup',policy_metadata={'version':'p1'}); s.restore(tmp_path/'backup',tmp_path/'restored')
    store=R2Store(tmp_path/'restored/business.sqlite3')
    return R2BusinessMemory(store,gateway or s.governed._gateway,'operator',s.audit,documents_root=docs,
                            approved_names=('a.txt',),policy_version='p1')


def block(*args,**kwargs):
    pytest.fail('unexpected storage access')


def all_reads(facade,rid):
    for action in (lambda:facade.recall(rid),lambda:facade.search('Acme'),lambda:facade.search_hybrid('Acme'),
                   lambda:facade.authorize_candidate_search()):
        with pytest.raises(ActionDeniedError): action()


@pytest.mark.parametrize('control',['C01','C02','C03'])
def test_unbound_paths(setup,tmp_path,monkeypatch,control):
    s,docs=setup; seed(s,docs); rid=s.store.documents()[0]['id']; r=restored(s,docs,tmp_path)
    with closing(r.store):
        for method in ('get','search','candidate_ids','upsert'): monkeypatch.setattr(r.store,method,block)
        with r.own():
            if control=='C01':
                assert r.retrieve('Acme payment',session='s',turn='t')['status']=='denied'; all_reads(r.governed,rid)
            elif control=='C02':
                direct=GovernedMemoryRetriever(MemoryRetriever(r.store),s.governed._gateway,actor_id='operator',audit_sink=s.audit)
                all_reads(direct,rid)
                with pytest.raises(ActionDeniedError): direct.remember({'id':rid})
            else:
                provider=HermesMemoryProvider(r.governed); provider.begin_session('s')
                for action in (lambda:provider.prefetch('Acme'),lambda:provider.recall(rid),lambda:provider.remember({'id':rid}),lambda:provider.synchronize_turn([{'id':rid}])):
                    with pytest.raises(ActionDeniedError): action()


def test_C04_binding_mismatch(setup,tmp_path,monkeypatch):
    s,docs=setup; seed(s,docs); rid=s.store.documents()[0]['id']; r=restored(s,docs,tmp_path)
    with closing(r.store):
        assert bind(r).outcome=='committed'; original=r.store.authority(); monkeypatch.setattr(r.store,'get',block)
        for marker in ('local','unbound','invalid','bound:'+'0'*64):
            r.store.set_authority(marker)
            with r.own(): all_reads(r.governed,rid)
        r.store.set_authority(original)
        for actor,gateway,version in (('other',r.governed._gateway,'p1'),('operator',PolicyAuthorizationGateway(()),'p1'),('operator',r.governed._gateway,'p2')):
            other=R2BusinessMemory(r.store,gateway,actor,s.audit,documents_root=docs,approved_names=(),policy_version=version)
            with other.own(): all_reads(other.governed,rid)


def test_C05_lease(setup,monkeypatch):
    s,docs=setup; seed(s,docs); rid=s.store.documents()[0]['id']; monkeypatch.setattr(s.store,'get',block)
    all_reads(s.governed,rid)
    with s.own():
        other=GovernedMemoryRetriever(MemoryRetriever(s.store),s.governed._gateway,actor_id='operator',audit_sink=s.audit)
        all_reads(other,rid)
        with ThreadPoolExecutor(1) as pool: pool.submit(all_reads,s.governed,rid).result()
    all_reads(s.governed,rid)


def test_C06_pending(setup,tmp_path,monkeypatch):
    s,docs=setup; seed(s,docs); rid=s.store.documents()[0]['id']; s.store.begin_operation('pending')
    for store in (s.store,R2Store(s.store.path)):
        try:
            r=R2BusinessMemory(store,s.governed._gateway,'operator',s.audit,documents_root=docs,approved_names=('a.txt',),policy_version='p1')
            monkeypatch.setattr(store,'get',block); all_reads(r.governed,rid)
            for f in (lambda:r.mutate('a.txt'), lambda:r.mutate('a.txt',operation='refresh',expected_revision=1),
                      lambda:r.mutate('a.txt',operation='remove',expected_revision=1),lambda:r.backup(tmp_path/'b',policy_metadata={'version':'p1'}),
                      lambda:r.restore(tmp_path/'b',tmp_path/'r'),lambda:bind(r)):
                with pytest.raises(ValueError,match='unresolved_mutation'): f()
            assert store.pending()==[('pending',)]
        finally:
            if store is not s.store: store.close()


def test_C07_redacted_verify(setup,tmp_path):
    s,docs=setup; seed(s,docs); assert set(s.verify_collection())=={'status','records','logical_sha256'}
    r=restored(s,docs,tmp_path)
    with closing(r.store):
        with pytest.raises(ActionDeniedError): r.verify_collection()


def test_C08_explicit_authority(setup,tmp_path):
    s,docs=setup; seed(s,docs); r=restored(s,docs,tmp_path)
    with closing(r.store):
        exact=PolicyAuthorizationGateway((PolicyRule('memory.write','collection','bind_policy','operator'),))
        for gw,dest,policy in ((r.governed._gateway,r.store.path,r._authority_binding()),(PolicyAuthorizationGateway((PolicyRule('memory.write'),)),r.store.path,r._authority_binding()),
                               (exact,s.store.path,r._authority_binding()),(exact,r.store.path,'wrong'),(PolicyAuthorizationGateway(()),r.store.path,r._authority_binding())):
            with pytest.raises(ActionDeniedError): r.bind_restored_policy(trusted_gateway=gw,approved_destination=dest,approved_policy=policy)
            assert r.store.authority()=='unbound' and not r.store.pending()


def test_C09_C11_bound_search(setup,tmp_path,monkeypatch):
    s,docs=setup
    for name in ('a.txt','b.txt','c.txt','d.txt','e.txt','f.txt'): seed(s,docs,name,b'Acme payment terms.')
    ids=sorted(r['id'] for r in s.store.documents()); allowed=set(ids[-2:]); gateway=PolicyAuthorizationGateway((PolicyRule('memory.read','business_document','search','operator'),*(PolicyRule('memory.read',rid,'recall','operator') for rid in allowed)))
    r=restored(s,docs,tmp_path,gateway)
    with closing(r.store):
        assert bind(r).outcome=='committed'; original=r.store.get
        def read(rid): assert rid in allowed; return original(rid)
        monkeypatch.setattr(r.store,'get',read); monkeypatch.setattr(r.store,'search',block)
        with r.own():
            a=r.governed.search('Acme payment'); b=r.governed.search_hybrid('Acme payment')
            assert a==b and [x['id'] for x in a]==sorted(allowed)
            assert r.retrieve('Acme payment',session='s',turn='t')['records']==a
    with closing(R2Store(tmp_path/'restored/business.sqlite3')) as store:
        r=R2BusinessMemory(store,gateway,'operator',s.audit,documents_root=docs,approved_names=(),policy_version='p1')
        with r.own(): assert len(r.governed.search('Acme payment'))==2


@pytest.mark.parametrize('stage',['intent','commit','readback','terminal','report'])
def test_C10_bind_fault(setup,tmp_path,monkeypatch,stage):
    s,docs=setup; seed(s,docs); r=restored(s,docs,tmp_path)
    with closing(r.store):
        original=s.audit.write
        def write(record):
            if record.operation=='bind_policy' and record.event_type=='r2.memory.'+stage: raise OSError('audit')
            original(record)
        monkeypatch.setattr(s.audit,'write',write)
        def fail(*a,**k): raise OSError('injected')
        if stage=='commit': monkeypatch.setattr(R2Store,'set_authority',fail)
        if stage=='readback':
            original_set=R2Store.set_authority
            def set_then_fail(store,value): original_set(store,value); monkeypatch.setattr(store,'authority',fail)
            monkeypatch.setattr(R2Store,'set_authority',set_then_fail)
        if stage=='report':
            original_open=Path.open
            def open_receipt(path,*a,**k):
                if path.name.startswith('bind-'): fail()
                return original_open(path,*a,**k)
            monkeypatch.setattr(Path,'open',open_receipt)
        if stage=='intent':
            with pytest.raises(OSError): bind(r)
            assert r.store.authority()=='unbound'
        else:
            result=bind(r)
            assert result.audit_unresolved and r.store.pending()==[(result.operation_id,)]
            with pytest.raises(ValueError,match='unresolved_mutation'):
                with r.own(): pass


def test_C12_generic_writes(setup,monkeypatch):
    s,docs=setup; seed(s,docs); row=s.store.documents()[0]; monkeypatch.setattr(s.store,'upsert',block)
    with s.own():
        for f in (lambda:s.governed.remember(row),lambda:s.governed.authorize_embedding_rebuild([row['id']]),lambda:HermesMemoryProvider(s.governed).synchronize_turn([row])):
            with pytest.raises(ActionDeniedError): f()
    (docs/'a.txt').write_text('changed',encoding='ascii'); assert s.mutate('a.txt',operation='refresh',expected_revision=1).revision==2
    assert s.mutate('a.txt',operation='remove',expected_revision=2).revision==3


@pytest.mark.parametrize('operation',['readiness','recall','search'])
def test_C13_audit_failure(setup,monkeypatch,operation):
    s,docs=setup; seed(s,docs); rid=s.store.documents()[0]['id']; original=s.audit.write
    def write(record):
        if (operation=='readiness' and record.event_type=='r2.memory.readiness') or (record.event_type=='authorization.memory' and record.operation==operation): raise OSError('audit')
        original(record)
    monkeypatch.setattr(s.audit,'write',write); monkeypatch.setattr(s.store,'get',block)
    with s.own():
        if operation!='search':
            with pytest.raises(OSError): s.governed.recall(rid)
        else: assert s.retrieve('Acme',session='s',turn='t')['status']=='failed'
