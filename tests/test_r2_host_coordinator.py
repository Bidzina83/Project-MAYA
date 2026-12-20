"""First group of the fixed host integration gate, synthetic only."""
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
import io
import json
import threading
import time
import http.client
from pathlib import Path
import re
import sys
import queue

import pytest

from project_maya.governance import ActionDeniedError, PolicyAuthorizationGateway, PolicyRule
from project_maya.memory.r2_business import R2BusinessMemory, prepared
from project_maya.memory.r2_host import HostCoordinator, MemoryOwner, HostMemoryRead, _json, _rules
from project_maya.memory.r2_store import R2Store, digest
from project_maya.pilot_model_gate import DurablePilotAudit, PilotModelGate, build_pilot_server


class FixtureConsole(io.StringIO):
    def __init__(self, output, choice='approve', on_read=None):
        super().__init__()
        self.output, self.choice, self.on_read = output, choice, on_read

    def readline(self):
        review = json.loads(self.output.getvalue().splitlines()[0])
        if self.on_read:
            self.on_read()
        return review['nonce'] if self.choice == 'approve' else self.choice


def provision(path, ident, *, rules=None, actor='operator'):
    rules = rules if rules is not None else (PolicyRule('memory.write', ident, 'bind_policy', 'operator'),)
    config = path.parent/'admin.json'
    raw = _json({'version':1, 'actor':actor, 'collection_id':ident, 'destination':str(path),
                 'rules':_rules(PolicyAuthorizationGateway(tuple(rules)))}).encode()
    config.write_bytes(raw)
    return config, digest(raw)


def host(service, *, choice='approve', on_read=None, console=None, output=None, authority=None, cancelled=None):
    path, pin = authority if authority is not None else service._fixture_authority
    output = output if output is not None else io.StringIO()
    return HostCoordinator(path, pin, console=console if console is not None else FixtureConsole(output,choice,on_read),
                            output=output, cancelled=cancelled or threading.Event(),audit=service.audit,
                            documents_root=service.documents_root,approved_names=tuple(service.names))


@pytest.fixture
def collection(tmp_path):
    docs = tmp_path/'docs'; docs.mkdir()
    root = tmp_path/'collection'; root.mkdir()
    raw = b'Acme payment within 30 days of invoice.'
    (docs/'a.txt').write_bytes(raw)
    rid = prepared('a.txt',raw,1)[1][0]['id']
    gateway = PolicyAuthorizationGateway(tuple(PolicyRule(c,t,o,'operator') for c,t,o in (
        ('memory.ingest','a.txt','import'), ('memory.write',rid,'remember'),
        ('memory.read','business_document','search'), ('memory.read',rid,'recall'),
        ('memory.write','collection','backup'), ('memory.write','collection','restore'))))
    with closing(R2Store.initialize(root/'business.sqlite3')) as store:
        audit = DurablePilotAudit(root/'audit.jsonl')
        try:
            authority=provision(store.path,store.collection_id())
            service=R2BusinessMemory(store,gateway,'operator',audit,documents_root=docs,approved_names=('a.txt',),policy_version='p1')
            service._fixture_authority=authority
            yield service
        finally:
            audit.close()


def bind(s, coordinator=None):
    return (coordinator or host(s)).bind(s.store.collection_id(),s.policy_version,_json(_rules(s.governed._gateway)).encode())


def test_H01(collection,monkeypatch):
    s=collection
    def no_content(*a,**k): pytest.fail('unauthorized content read')
    monkeypatch.setattr(R2Store,'get',no_content)
    monkeypatch.setattr(R2Store,'candidate_ids',no_content)
    with s.own():
        assert s.retrieve('Acme payment',session='s',turn='t')['status']=='denied'
    review=host(s)
    s._fixture_authority[0].write_bytes(b'{}')
    with pytest.raises(ActionDeniedError): bind(s,review)
    assert s.store.authority()=='unbound'
    path,pin=s._fixture_authority
    path.unlink()
    with pytest.raises(ActionDeniedError): host(s)
    path.write_bytes(b'{}')
    with pytest.raises(ActionDeniedError): host(s,authority=(path,digest(b'{}')))
    authority=provision(s.store.path,s.store.collection_id(),actor='other')
    with pytest.raises(ActionDeniedError): bind(s,host(s,authority=authority))


def test_H02(collection):
    s=collection
    manufactured=PolicyAuthorizationGateway((PolicyRule('memory.write','collection','bind_policy','operator'),))
    with pytest.raises(ActionDeniedError):
        s.bind_restored_policy(trusted_gateway=manufactured,approved_destination=s.store.path,approved_policy=s._authority_binding())
    for rules in ((), (PolicyRule('memory.write',actor_id='operator'),)):
        authority=provision(s.store.path,s.store.collection_id(),rules=rules)
        with pytest.raises(ActionDeniedError): bind(s,host(s,authority=authority))
    authority=provision(s.store.path,s.store.collection_id())
    for rule in (PolicyRule('memory.write','collection','bind_policy','operator'),
                 PolicyRule('memory.read','*','recall','operator')):
        with pytest.raises(ActionDeniedError): host(s,authority=authority).bind(s.store.collection_id(),'p1',_json(_rules(PolicyAuthorizationGateway((rule,)))).encode())
    assert s.store.authority()=='unbound'


def test_H03(collection,tmp_path):
    s=collection
    for choice in ('n','y','deadbeef'):
        with pytest.raises(ActionDeniedError): bind(s,host(s,choice=choice))
    def change(): s._fixture_authority[0].write_bytes(b'{}')
    with pytest.raises(ActionDeniedError): bind(s,host(s,on_read=change))
    assert s.store.authority()=='unbound'
    authority=provision(s.store.path,s.store.collection_id())
    cancelled=threading.Event()
    coordinator=host(s,authority=authority,cancelled=cancelled,on_read=cancelled.set)
    with pytest.raises(ActionDeniedError): bind(s,coordinator)
    with pytest.raises(ActionDeniedError): bind(s,coordinator)
    from winpty import PtyProcess
    script=Path(__file__).resolve()
    for case in ('deny','timeout','stale','approve'):
        process=PtyProcess.spawn([sys.executable,'-B',str(script),str(tmp_path/case),case],dimensions=(40,240))
        chunks=queue.Queue()
        def read():
            try:
                while True: chunks.put(process.read())
            except Exception: chunks.put(None)
        threading.Thread(target=read,daemon=True).start()
        transcript=''; sent=False; buffered=False; opened=None; deadline=time.monotonic()+42
        try:
            while time.monotonic()<deadline:
                part=chunks.get(timeout=max(.1,deadline-time.monotonic()))
                if part is None: break
                transcript+=part
                if case=='stale' and 'BUFFER_INPUT' in transcript and not buffered:
                    process.write('y\r'); buffered=True
                match=re.search(r'Type ([0-9a-f]{8}) to approve or n to deny',transcript)
                if match and not sent:
                    opened=time.monotonic()
                    if case in ('approve','deny'): process.write((match[1] if case=='approve' else 'n')+'\r')
                    sent=True
                if 'CONSOLE_RESULT=' in transcript: break
            assert sent and 'CONSOLE_RESULT='+('committed' if case=='approve' else 'denied') in transcript, transcript
            assert case!='stale' or buffered
            assert all(key in transcript for key in ('destination','actor','data_sha256','rules','memory.read','business_document'))
            if case=='timeout': assert 29 <= time.monotonic()-opened < 35
        finally:
            process.close(force=True)


def test_H04(collection):
    s=collection; result=bind(s)
    assert result.outcome=='committed' and not result.audit_unresolved and not s.store.pending()
    report=json.loads((s.store.path.parent/('bind-'+result.operation_id+'.json')).read_bytes())
    assert report['operation_id']==result.operation_id
    assert [r['event_type'] for r in s.audit.read_operation(result.operation_id)]==['r2.memory.intent','r2.memory.decision','r2.memory.terminal']
    with pytest.raises(ActionDeniedError): bind(s)
    with closing(R2Store(s.store.path)) as reopened:
        check=R2BusinessMemory(reopened,s.governed._gateway,s.actor,s.audit,documents_root=s.documents_root,approved_names=(),policy_version=s.policy_version)
        assert check._authorized_collection()
        for version in ('changed',):
            check.policy_version=version
            assert not check._authorized_collection()
    s.mutate('a.txt')
    destination=s.store.path.parent.parent
    s.backup(destination/'backup',policy_metadata={'version':'p1'})
    s.restore(destination/'backup',destination/'restored')
    with closing(R2Store(destination/'restored/business.sqlite3')) as restored:
        assert restored.collection_id()!=s.store.collection_id() and restored.authority()=='unbound'
        assert restored.logical()==s.store.logical()
        other=R2BusinessMemory(restored,s.governed._gateway,s.actor,s.audit,documents_root=s.documents_root,approved_names=(),policy_version='p1')
        with other.own(): assert other.retrieve('Acme payment',session='s',turn='t')['status']=='denied'
        with pytest.raises(ActionDeniedError): host(s).bind(restored.collection_id(),'p1',_json(_rules(s.governed._gateway)).encode())
    moved=destination/'moved.sqlite3'
    s.store.snapshot(moved)
    with closing(R2Store(moved)) as cloned:
        cloned.set_authority(s.store.authority())
        other=R2BusinessMemory(cloned,s.governed._gateway,s.actor,s.audit,documents_root=s.documents_root,approved_names=(),policy_version='p1')
        with other.own(): assert other.retrieve('Acme payment',session='s',turn='t')['status']=='denied'
        with cloned._require_connection() as db: db.execute("DELETE FROM memory_metadata WHERE key='r2_authority'")
    with pytest.raises(ValueError,match='missing_r2_authority'): R2Store(moved)


@pytest.mark.parametrize('fault',['intent','decision','commit','readback','terminal','receipt','audit_readback'])
def test_H05(collection,monkeypatch,fault):
    s=collection; write=s.audit.write
    def fail(event):
        if event.event_type=='r2.memory.'+fault: raise OSError('injected')
        write(event)
    monkeypatch.setattr(s.audit,'write',fail)
    def error(*a,**k): raise OSError('injected')
    if fault=='commit': monkeypatch.setattr(R2Store,'set_authority',error)
    if fault=='readback':
        original=R2Store.set_authority
        def set_then_fail(store,value):
            original(store,value); monkeypatch.setattr(store,'authority',error)
        monkeypatch.setattr(R2Store,'set_authority',set_then_fail)
    if fault=='receipt':
        original_open=Path.open
        def open_receipt(path,*a,**k):
            if path.name.startswith('bind-'): error()
            return original_open(path,*a,**k)
        monkeypatch.setattr(Path,'open',open_receipt)
    if fault=='audit_readback': monkeypatch.setattr(s.audit,'read_operation',error)
    if fault=='intent':
        with pytest.raises(OSError): bind(s)
        assert s.store.authority()=='unbound' and not s.store.pending()
        return
    result=bind(s)
    assert result.outcome==({'decision':'unchanged','commit':'uncertain'}.get(fault,'committed')) and result.audit_unresolved
    with closing(R2Store(s.store.path)) as other:
        assert other.pending()==[(result.operation_id,)]
        check=R2BusinessMemory(other,s.governed._gateway,s.actor,s.audit,documents_root=s.documents_root,approved_names=(),policy_version='p1')
        with pytest.raises(ValueError,match='unresolved_mutation'):
            with check.own(): pass


def owner(s,gate):
    return MemoryOwner(path=s.store.path,gateway=s.governed._gateway,actor=s.actor,audit=s.audit,
                       documents_root=s.documents_root,approved_names=tuple(s.names),policy_version=s.policy_version,
                       session=gate.session,turn=gate.turn,question='Acme payment',token=gate.token,
                       deadline=time.monotonic()+10,cancelled=gate.cancel_requested)


def test_H06(collection):
    s=collection; assert bind(s).outcome=='committed'; s.mutate('a.txt')
    gate=PilotModelGate(s.governed._gateway,s.audit,None,upstream_port=1,actor=s.actor)
    memory=owner(s,gate); gate.memory=HostMemoryRead(gate,memory,'Acme payment')
    server=build_pilot_server(gate); thread=threading.Thread(target=server.serve_forever); thread.start()
    try:
        with closing(http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=3)) as conn:
            conn.request('POST','/v1/maya-memory/prefetch',json.dumps({'query':'Acme payment','session':gate.session}),
                         {'Authorization':'Bearer '+gate.token})
            response=conn.getresponse(); assert response.status==200 and '30 days' in response.read().decode()
        gate.memory.verify_records()
        for bad in ({'token':'wrong'},{'session':'wrong'},{'turn':'wrong'},{'route':'restore'},{'value':'different'}):
            args={'route':'prefetch','value':'Acme payment','token':gate.token,'session':gate.session,'turn':gate.turn}; args.update(bad)
            with pytest.raises(ActionDeniedError): memory.dispatch(**args)
        with pytest.raises(ActionDeniedError): s.governed.recall(s.store.documents()[0]['id'])
        with pytest.raises(ActionDeniedError): memory.dispatch('prefetch','different',token=gate.token,session=gate.session,turn=gate.turn)
        with pytest.raises(OSError): s.mutate('a.txt')
    finally:
        server.shutdown(); server.server_close(); thread.join(); assert memory.close()


def test_H06_publication_cancel(collection,monkeypatch):
    s=collection; assert bind(s).outcome=='committed'; s.mutate('a.txt')
    gate=PilotModelGate(s.governed._gateway,s.audit,None,upstream_port=1,actor=s.actor)
    memory=owner(s,gate); gate.memory=HostMemoryRead(gate,memory,'Acme payment')
    original=gate.memory.prefetch
    def cancel_after_result(request):
        result=original(request); gate.cancel_requested.set(); return result
    monkeypatch.setattr(gate.memory,'prefetch',cancel_after_result)
    server=build_pilot_server(gate); thread=threading.Thread(target=server.serve_forever); thread.start()
    try:
        with closing(http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=3)) as conn:
            conn.request('POST','/v1/maya-memory/prefetch',json.dumps({'query':'Acme payment','session':gate.session}),{'Authorization':'Bearer '+gate.token})
            response=conn.getresponse(); assert response.status==403 and b'30 days' not in response.read()
        assert gate.dispatches==0
    finally:
        server.shutdown(); server.server_close(); thread.join(); assert memory.close()


@pytest.mark.parametrize('mode',['cancel','deadline'])
def test_H07(collection,monkeypatch,mode):
    s=collection; assert bind(s).outcome=='committed'; s.mutate('a.txt')
    gate=PilotModelGate(s.governed._gateway,s.audit,None,upstream_port=1,actor=s.actor)
    entered,release=threading.Event(),threading.Event()
    original=R2BusinessMemory.retrieve
    def stall(*args,**kwargs):
        entered.set(); release.wait(10); return original(*args,**kwargs)
    monkeypatch.setattr(R2BusinessMemory,'retrieve',stall)
    memory=owner(s,gate)
    def command(): return memory.dispatch('prefetch','Acme payment',token=gate.token,session=gate.session,turn=gate.turn)
    try:
        with ThreadPoolExecutor(1) as pool:
            pending=pool.submit(command); assert entered.wait(1)
            with pytest.raises(ActionDeniedError): command()
            if mode=='cancel': gate.cancel_requested.set()
            with pytest.raises(ActionDeniedError): pending.result(timeout=3)
            assert not memory.close()
            with pytest.raises(OSError): s.mutate('a.txt')
            release.set()
    finally:
        release.set(); assert memory.close()
    assert s.mutate('a.txt').outcome=='unchanged'


def console_case(root,case):
    assert sys.stdin.isatty() and sys.stdout.isatty()
    root.mkdir(); docs=root/'docs'; docs.mkdir()
    with closing(R2Store.initialize(root/'business.sqlite3')) as store:
        audit=DurablePilotAudit(root/'audit.jsonl')
        try:
            authority=provision(store.path,store.collection_id())
            service=R2BusinessMemory(store,PolicyAuthorizationGateway((PolicyRule('memory.read','business_document','search','operator'),)),'operator',audit,
                                      documents_root=docs,approved_names=(),policy_version='p1')
            review=host(service,console=sys.stdin,output=sys.stdout,authority=authority)
            if case=='stale':
                print('BUFFER_INPUT',flush=True); time.sleep(2)
            try: outcome=bind(service,review).outcome
            except ActionDeniedError: outcome='denied'
            assert (store.authority()!='unbound')==(case=='approve')
            print('CONSOLE_RESULT='+outcome,flush=True)
        finally: audit.close()


if __name__=='__main__':
    console_case(Path(sys.argv[1]),sys.argv[2])
