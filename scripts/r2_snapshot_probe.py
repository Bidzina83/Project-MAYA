"""Disposable P01-P06 native compatibility experiment, never a live entry point."""
from contextlib import ExitStack, closing
from dataclasses import dataclass
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from pathlib import Path
import socket
import sqlite3
import subprocess
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / '.codex-build/maya-r1-l6-default-off-1-checks/extracted/Maya-R1-L6-Default-Off-1'
PY = PACKAGE / 'python/python.exe'
OUT = ROOT / '.codex-build/r2-snapshot-native-3'
QUESTION = 'What are Acme payment terms?'
CANARY = 'DENIED_PB_CANARY'
ACTOR = 'synthetic-operator'
CASES = ('positive', 'paraphrase', 'missing', 'changed', 'foreign', 'expired', 'cancel', 'restart')


def encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(',', ':')).encode()


def digest(value):
    return sha256(value).hexdigest()


def write(path, value):
    with path.open('xb') as stream: stream.write(encoded(value))


def guard(child_port=None):
    import platform
    platform.system()
    old = socket.getfqdn
    socket.getfqdn = lambda name='': name if name == '127.0.0.1' else old(name)
    def check(event, args):
        if event in ('socket.connect','socket.bind'):
            assert args[1][0]=='127.0.0.1'
            if child_port is not None: assert event=='socket.connect' and args[1][1]==child_port
        if event=='socket.getaddrinfo': assert args[0]=='127.0.0.1'
        if event in ('socket.gethostbyname','socket.gethostbyaddr','os.system','os.startfile','os.posix_spawn','os.exec'):
            raise PermissionError('offline_guard')
        if event=='subprocess.Popen':
            assert child_port is None and Path(args[0]).resolve()==PY
            assert args[1].startswith(subprocess.list2cmdline([str(PY),'-I','-B',str(Path(__file__).resolve()),'--child'])+' ')
        if child_port is not None and event=='sqlite3.connect':
            raise PermissionError('child_database_denied')
    sys.addaudithook(check)


def child(home, port):
    guard(port)
    from project_maya.pilot_entry import verify_runtime
    runtime=verify_runtime()
    binding=json.loads(sys.stdin.readline())
    from agent.memory_provider import MemoryProvider
    # Actual plugin loader imports this disposable module, not a fake manager.
    import types
    plugin=types.ModuleType('maya_snapshot_probe_provider')
    class SnapshotMemoryProvider(MemoryProvider):
        name='maya_pilot_read'
        def __init__(self): self.initialized=False; self.calls=0; self.returned_sha256=None
        def is_available(self): return True
        def initialize(self, session_id, **kwargs):
            if session_id!=binding['session']: raise ValueError('session')
            self.initialized=True
        def get_tool_schemas(self): return []
        def prefetch(self, query, *, session_id=''):
            self.calls+=1
            context=binding.get('context')
            if (not self.initialized or self.calls!=1 or query!=binding['bound_question']
                    or session_id not in ('',binding['bound_session']) or binding['bound_session']!=binding['session']
                    or binding['bound_turn']!=binding['turn'] or not isinstance(context,str)
                    or time.monotonic()>=binding['expiry']):
                raise ValueError('snapshot_scope')
            self.returned_sha256=digest(context.encode()); return context
        def shutdown(self): self.initialized=False
    plugin.SnapshotMemoryProvider=SnapshotMemoryProvider
    sys.modules[plugin.__name__]=plugin
    from plugins.memory import find_provider_dir
    discovered=find_provider_dir('maya_pilot_read')
    write(home/'discovery.json',{'discovered':str(discovered),'expected':str(home/'plugins/maya_pilot_read')})
    assert discovered==home/'plugins/maya_pilot_read'
    from run_agent import AIAgent
    from project_maya.r1_offline import LOGICAL_MODEL
    class Agent(AIAgent):
        _disable_streaming=True
        def _create_openai_client(self, client_kwargs, *, reason, shared):
            return super()._create_openai_client(dict(client_kwargs,max_retries=0,timeout=60),reason=reason,shared=shared)
    agent=None; result={}
    try:
        agent=Agent(provider='custom',api_mode='chat_completions',base_url=f'http://127.0.0.1:{port}/v1',
                    api_key=binding['token'],model=LOGICAL_MODEL,max_tokens=1024,max_iterations=1,enabled_toolsets=[],
                    skip_memory=False,skip_context_files=True,load_soul_identity=False,session_db=None,
                    session_id=binding['session'],fallback_model=None,credential_pool=None,quiet_mode=True,
                    save_trajectories=False,request_overrides={'stream':False})
        provider=agent._memory_manager.get_provider('maya_pilot_read')
        result.update(runtime=runtime,origin=sys.modules['run_agent'].__file__,names=[p.name for p in agent._memory_manager.providers],
                      initialized=provider.initialized,tools=len(agent.tools),retries=agent.client.max_retries,
                      budget=agent._api_max_retries,builtin=bool(agent._memory_enabled or agent._user_profile_enabled or agent._memory_store))
        native=agent.run_conversation(binding['question'])
        result.update({k:native.get(k) for k in ('completed','failed','interrupted','partial','final_response')})
        result.update(calls=provider.calls,returned_sha256=provider.returned_sha256)
    finally:
        if agent is not None:
            agent.shutdown_memory_provider(); agent.close()
        write(home/'native.json',result)


@dataclass(frozen=True)
class Snapshot:
    actor: str
    session: str
    turn: str
    question: str
    context: str
    proof_bytes: bytes
    deadline: float


def main():
    assert Path(sys.executable).resolve()==PY and __debug__
    from project_maya.pilot_entry import verify_runtime
    runtime=verify_runtime()
    guard()
    sys.path.insert(0,str(ROOT/'src'))
    # The host uses the current Maya source; the independent child uses only
    # installed Hermes and installed Maya's runtime verification.
    for name in tuple(sys.modules):
        if name=='project_maya' or name.startswith('project_maya.'):
            del sys.modules[name]
    from project_maya.memory.r2_business import R2BusinessMemory, prepared
    from project_maya.memory.r2_store import R2Store
    from project_maya.memory.r2_host import HostCoordinator
    from project_maya.governance import PolicyAuthorizationGateway, PolicyRule
    from project_maya.pilot_model_gate import DurablePilotAudit, GateError, build_pilot_server
    from project_maya.pilot_entry import CONFIG, clean_child_env, serve
    from project_maya.pilot_business_memory import context_block
    from project_maya.r1_offline import R1OfflineGate, Campaign, DUMMY_KEY, PROVIDER_MODEL
    from project_maya.r1_token_envelope import LocalTokenizer
    OUT.mkdir()
    manifest= json.loads((PACKAGE/'manifest.json').read_bytes())
    pins={name:sha for name,sha in manifest['files'].items() if name in ('python/python.exe', *(f'python/Lib/site-packages/{n}' for n in ('run_agent.py','agent/memory_provider.py','agent/memory_manager.py','agent/turn_context.py','agent/conversation_loop.py')))}
    assert len(pins)==6 and all(digest((PACKAGE/n).read_bytes())==s for n,s in pins.items())
    inputs=[Path(__file__),ROOT/'src/project_maya/memory/r2_business.py',ROOT/'src/project_maya/memory/r2_store.py',ROOT/'src/project_maya/memory/r2_host.py']
    freeze={'cases':CASES,'runtime':runtime,'runtime_hashes':pins,'sources':{str(p):digest(p.read_bytes()) for p in inputs},'expected_counts':{c:int(c in ('positive','paraphrase')) for c in CASES}}
    write(OUT/'freeze.json',freeze)
    docs=OUT/'documents'; docs.mkdir(); collection=OUT/'collection'; collection.mkdir()
    corpus={'acme.txt':b'Acme payment within 30 days of invoice.', 'denied.txt':('Acme payment '+CANARY).encode()}
    ids={name:prepared(name,raw,1)[1][0]['id'] for name,raw in corpus.items()}
    rules=tuple(PolicyRule(c,t,o,ACTOR) for c,t,o in [('memory.read','business_document','search'),('memory.read',ids['acme.txt'],'recall'),*(('memory.ingest',n,'import') for n in corpus),*(('memory.write',rid,'remember') for rid in ids.values())])
    gateway=PolicyAuthorizationGateway(rules)
    def rules_json(rules): return [{**vars(r),'decision':r.decision.value} for r in rules]
    with closing(R2Store.initialize(collection/'business.sqlite3')) as store:
        ident=store.collection_id(); path=store.path
    admin=encoded({'version':1,'actor':ACTOR,'collection_id':ident,'destination':str(path),'rules':rules_json((PolicyRule('memory.write',ident,'bind_policy',ACTOR),))})
    (OUT/'admin.json').write_bytes(admin)
    output=io.StringIO()
    class FixtureConsole:
        def readline(self): return json.loads(output.getvalue().splitlines()[0])['nonce']
    audit=DurablePilotAudit(OUT/'maintenance.jsonl')
    try:
        coordinator=HostCoordinator(OUT/'admin.json',digest(admin),console=FixtureConsole(),output=output,cancelled=threading.Event(),audit=audit,documents_root=docs,approved_names=tuple(corpus))
        assert coordinator.bind(ident,'p1',encoded(rules_json(rules))).outcome=='committed'
        with closing(R2Store(path)) as store:
            service=R2BusinessMemory(store,gateway,ACTOR,audit,documents_root=docs,approved_names=tuple(corpus),policy_version='p1')
            for name,raw in corpus.items():
                (docs/name).write_bytes(raw); assert service.mutate(name).outcome=='committed'
            logical=store.logical()
    finally: audit.close()
    old_binding=None; summaries=[]
    tokenizer=LocalTokenizer(PACKAGE/'r1-tokenizer')
    for case in CASES:
        root=OUT/case; root.mkdir(); home=root/'hermes'; home.mkdir()
        folder=home/'plugins/maya_pilot_read'; folder.mkdir(parents=True)
        (folder/'__init__.py').write_text('from maya_snapshot_probe_provider import SnapshotMemoryProvider\n')
        (home/'config.yaml').write_text(CONFIG)
        question='When must Acme pay?' if case=='paraphrase' else QUESTION
        receipts=[]; reviews=[]; native_bodies=[]
        with ExitStack() as stack:
            audit=DurablePilotAudit(root/'audit.jsonl'); stack.callback(audit.close)
            class Receiver(BaseHTTPRequestHandler):
                def log_message(self,*a): pass
                def do_POST(self):
                    self.connection.settimeout(2)
                    raw=self.rfile.read(int(self.headers['Content-Length']))
                    valid=bool(reviews and raw==reviews[-1].body and self.path=='/v1/chat/completions' and self.headers['Authorization']=='Bearer '+DUMMY_KEY and CANARY.encode() not in raw)
                    receipts.append({'sha256':digest(raw),'valid':valid,'bytes':len(raw)})
                    answer=encoded({'answer':'Payment within 30 days.','source_ids':[ids['acme.txt']],'abstained':False}).decode()
                    response=encoded({'id':'fixture','object':'chat.completion','created':0,'model':PROVIDER_MODEL,'choices':[{'index':0,'finish_reason':'stop','message':{'role':'assistant','content':answer}}],'usage':{'prompt_tokens':500,'completion_tokens':50,'total_tokens':550}})
                    self.send_response(200 if valid else 400); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(response))); self.end_headers(); self.wfile.write(response)
            receiver=serve(stack,ThreadingHTTPServer(('127.0.0.1',0),Receiver))
            class Dummy:
                def read(self,ref): return DUMMY_KEY
            def review(request):
                reviews.append(request)
                if case=='cancel': gate.cancel()
                return True
            class Gate(R1OfflineGate):
                def prepare_body(self,raw):
                    native_bodies.append(raw)
                    return super().prepare_body(raw)
                def check_delivery(self): self.memory.require(self.prepared_wire)
            gate=Gate(PolicyAuthorizationGateway((PolicyRule('model.egress','model:openai-r1-offline','dispatch',ACTOR),)),audit,review,upstream_port=receiver.server_port,campaign=Campaign.initialize(root/'campaign.sqlite3'),secret_store=Dummy(),tokenizer=tokenizer)
            stack.callback(gate.close)
            store=R2Store(path); stack.callback(store.close)
            service=R2BusinessMemory(store,gateway,ACTOR,audit,documents_root=docs,approved_names=tuple(corpus),policy_version='p1')
            stack.enter_context(service.own(_close_store=True))
            proof=service.retrieve(question,session=gate.session,turn=gate.turn)
            assert proof['status']=='ready' and [r['id'] for r in proof['records']]==[ids['acme.txt']]
            snapshot=Snapshot(ACTOR,gate.session,gate.turn,question,proof['context'],encoded(proof),time.monotonic()+90)
            class FrozenMemory:
                status='ready'; context=snapshot.context; digest=digest(snapshot.context.encode()); records=json.loads(snapshot.proof_bytes)['records']
                def authenticate(self,token): raise GateError(403,'runtime_memory_route_disabled')
                def require(self,raw):
                    if time.monotonic()>=snapshot.deadline: raise GateError(403,'snapshot_expired')
                    if (gate.actor,gate.session,gate.turn)!=(snapshot.actor,snapshot.session,snapshot.turn): raise GateError(403,'snapshot_foreign')
                    users=[m['content'] for m in json.loads(raw)['messages'] if m['role']=='user']
                    if users!=[question+'\n\n'+context_block(snapshot.context)]: raise GateError(403,'memory_context_mismatch')
            gate.memory=FrozenMemory()
            server=serve(stack,build_pilot_server(gate)); ports=[server.server_port,receiver.server_port]
            binding={'token':gate.token,'session':gate.session,'turn':gate.turn,'question':question,'bound_question':question,'bound_session':gate.session,'bound_turn':gate.turn,'expiry':snapshot.deadline,'context':snapshot.context}
            if case=='positive': old_binding=dict(binding)
            if case=='missing': binding['context']=None
            if case=='changed': binding['context']+=' changed'
            if case=='foreign': binding['bound_session']='foreign-session'
            if case=='expired': binding['expiry']=time.monotonic()-1
            if case=='restart': binding.update({k:old_binding[k] for k in ('bound_question','bound_session','bound_turn','context','expiry')})
            with (home/'stdout.txt').open('wb') as stdout, (home/'stderr.txt').open('wb') as stderr:
                process=subprocess.Popen([str(PY),'-I','-B',str(Path(__file__).resolve()),'--child',str(home),str(server.server_port)],executable=str(PY),cwd=home,env=clean_child_env(home),stdin=subprocess.PIPE,stdout=stdout,stderr=stderr)
                try: process.communicate(encoded(binding)+b'\n',timeout=90)
                except BaseException:
                    gate.cancel(); process.kill(); process.communicate(timeout=10); raise
            native=json.loads((home/'native.json').read_bytes()); result=gate.finalize(native)
            with closing(sqlite3.connect(root/'campaign.sqlite3')) as db: ledger=db.execute('select turn,wire_hash from reservations').fetchall()
            expected=freeze['expected_counts'][case]
            report={'case':case,'native':native,'result':result,'receipts':receipts,'reviews':len(reviews),'native_requests':len(native_bodies),'reservations':len(ledger),'context_sha256':digest(snapshot.context.encode()),'business_unchanged':store.logical()==logical,'child_exit':process.returncode}
            write(root/'report.json',report)
            assert process.returncode==0 and native['initialized'] and native['names']==['maya_pilot_read'] and native['calls']==1
            assert native['tools']==native['retries']==0 and native['budget']==1 and native['builtin'] is False
            assert Path(native['origin']).resolve()==PACKAGE/'python/Lib/site-packages/run_agent.py'
            assert len(native_bodies)==1 and CANARY.encode() not in native_bodies[0]
            assert report['business_unchanged'] and len(receipts)==len(ledger)==result['dispatches']==expected
            assert all(r['valid'] for r in receipts) and bool(result['answer'])==bool(expected)
            if expected:
                assert native['returned_sha256']==report['context_sha256'] and native['completed'] is True and result['delivery_committed']
                assert json.loads(result['answer'])['source_ids']==[ids['acme.txt']]
            else: assert native['failed'] is True and not result['delivery_committed']
        for port in ports:
            with closing(socket.socket()) as probe: assert probe.connect_ex(('127.0.0.1',port))==10061
        summaries.append({'case':case,'passed':True,'dispatches':expected,'listeners_closed':True})
        print(case,'PASS',flush=True)
    assert all(digest(Path(n).read_bytes())==v for n,v in freeze['sources'].items())
    assert all(digest((PACKAGE/n).read_bytes())==s for n,s in pins.items())
    write(OUT/'results.json',summaries)


if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--child': child(Path(sys.argv[2]),int(sys.argv[3]))
    else: main()
