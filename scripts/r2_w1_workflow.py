"""W1 synthetic ordinary-host workflow. No external transport or real secrets."""
import json
import os
from pathlib import Path
import sys
import threading
import time
import subprocess
import socket
import sqlite3
import secrets
from contextlib import ExitStack, closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from r2_snapshot_probe import PACKAGE, PY, QUESTION, CANARY, ACTOR, encoded, digest, write, guard
sys.path.insert(0, str(ROOT/'src'))
from project_maya.governance import PolicyRule, PolicyAuthorizationGateway
from project_maya.memory.r2_host import _rules
from project_maya.memory.r2_business import prepared
from project_maya.memory.r2_snapshot_owner import SnapshotHost, Ownership, FrozenContext, provision_collection, enroll_collection
from project_maya.memory.r2_store import R2Store
from project_maya.pilot_model_gate import DurablePilotAudit, GateError, build_pilot_server
from project_maya.pilot_entry import CONFIG, clean_child_env, serve
from project_maya.pilot_business_memory import context_block
from project_maya.r1_offline import R1OfflineGate, Campaign, DUMMY_KEY, PROVIDER_MODEL
from project_maya.r1_token_envelope import LocalTokenizer

CORPUS = {'acme.txt': b'Acme PO1042: payment within 30 days of invoice.',
          'denied.txt': b'Acme private account DENIED_PB_CANARY. Payment within 90 days.'}
IDS = {n: prepared(n, raw, 1)[1][0]['id'] for n, raw in CORPUS.items()}
RULES = _rules(PolicyAuthorizationGateway(tuple(PolicyRule(c,t,o,ACTOR) for c,t,o in [
    ('memory.read','business_document','search'), ('memory.read',IDS['acme.txt'],'recall'),
    *(('memory.ingest',n,'import') for n in CORPUS), *(('memory.write',i,'remember') for i in IDS.values())])))
ANSWER = {'answer':'Payment is due within 30 days of invoice.', 'source_ids':[IDS['acme.txt']], 'abstained':False}


def records(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def native_turn(root, host, service, audit, case, old, timing, effects, deadline):
    home=root/'hermes'; home.mkdir()
    plugin=home/'plugins/maya_pilot_read'; plugin.mkdir(parents=True)
    (plugin/'__init__.py').write_text('from maya_snapshot_probe_provider import SnapshotMemoryProvider\n')
    (home/'config.yaml').write_text(CONFIG)
    question='When must Acme pay?' if case=='W07' else QUESTION
    receipts=[]; reviews=[]; bodies=[]; review_deadline=[]; nonce=[]; review_threads=[]; servers=[]
    def clock():
        now=time.monotonic()
        if not review_deadline:
            timing['review_open']=now
            review_deadline.append(now+30)
        return now
    def start_server(stack, server):
        thread=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':.01},daemon=True)
        thread.start(); servers.append((server,thread))
        def stop():
            server.shutdown(); server.server_close(); thread.join(timeout=2)
            if thread.is_alive(): raise RuntimeError('listener_thread_alive')
        stack.callback(stop); return server
    with ExitStack() as stack:
        class Receiver(BaseHTTPRequestHandler):
            def log_message(self,*a): pass
            def do_POST(self):
                self.connection.settimeout(2)
                raw=self.rfile.read(int(self.headers['Content-Length']))
                valid=bool(reviews and raw==reviews[-1].body and self.path=='/v1/chat/completions' and self.headers['Authorization']=='Bearer '+DUMMY_KEY and CANARY.encode() not in raw)
                receipts.append({'sha256':digest(raw),'valid':valid,'bytes':len(raw)})
                response=encoded({'id':'fixture','object':'chat.completion','created':0,'model':PROVIDER_MODEL,'choices':[{'index':0,'finish_reason':'stop','message':{'role':'assistant','content':encoded(ANSWER).decode()}}],'usage':{'prompt_tokens':500,'completion_tokens':50,'total_tokens':550}})
                self.send_response(200 if valid else 400); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(response))); self.end_headers(); self.wfile.write(response)
        receiver=start_server(stack,ThreadingHTTPServer(('127.0.0.1',0),Receiver))
        class Dummy:
            def read(self,ref): return DUMMY_KEY
        def review(request):
            review_threads.append(threading.current_thread())
            reviews.append(request); nonce.append(secrets.token_hex(4))
            print(encoded({'actor':request.actor,'session':request.session,'turn':request.turn,'destination':request.destination,'sha256':request.sha256,'payload':json.loads(request.body)}).decode(),flush=True)
            print(f'W1_REVIEW_OPEN={timing["review_open"]:.9f}',flush=True)
            timing['prompt']=time.monotonic()
            print(f'Type {nonce[0]} to approve or n to deny (30 seconds).',flush=True)
            try: return host._console_answer(review_deadline[0])==nonce[0]
            finally: timing['review_return']=time.monotonic()
        class Gate(R1OfflineGate):
            def execute(self,raw):
                try:
                    return super().execute(raw)
                except GateError as exc:
                    if exc.code=='approval_expired' and not self.dispatches:
                        timing['expiry_observed']=time.monotonic()
                        effects['expiry_authority_invalid']=(timing['expiry_observed']>=review_deadline[0] and self.reason=='approval_expired' and not self.dispatches)
                        timing['expiry_notified']=time.monotonic()
                        print('Approval expired. No request sent. Cleanup in progress.',flush=True)
                        if case=='W09':
                            # Exercise the real admission guard while this turn still owns the collection.
                            try: self.admit(self.token)
                            except GateError as refusal: effects['pending_admission_refusal']=refusal.code
                            else: raise RuntimeError('pending_admission_allowed')
                    raise
            def prepare_body(self,raw):
                bodies.append(raw)
                return super().prepare_body(raw)
            def check_prerequisites(self,raw):
                super().check_prerequisites(raw); self.memory.require(raw)
            def reserve_dispatch(self):
                if time.monotonic()>=review_deadline[0]: raise GateError(403,'approval_expired')
                observed=audit.read_operation(self.turn)
                if case=='W11': observed=[r for r in observed if r['event_type']!='pilot.dispatch_intent']
                effects['intent_readback_fault']=case=='W11'
                expected={'pilot.operator_decision':'allow','pilot.dispatch_intent':'prepared'}
                for kind,decision in expected.items():
                    matches=[r for r in observed if r['event_type']==kind]
                    if len(matches)!=1 or matches[0]['decision']!=decision or not self.matches(matches[0]):
                        raise GateError(503,'audit_pre_effect_failed')
                if time.monotonic()>=review_deadline[0]: raise GateError(403,'approval_expired')
                super().reserve_dispatch()
                with closing(sqlite3.connect(self.campaign.path.as_uri()+'?mode=ro',uri=True)) as db:
                    rows=db.execute('select turn,wire_hash from reservations').fetchall()
                effects['reservation_readback']=rows
                if rows!=[(self.turn,self.body_hash)]:
                    raise GateError(503,'audit_pre_effect_failed')
            def matches(self,r):
                m=r['metadata']; return r['actor_id']==self.actor and r['idempotency_key']==self.turn and all(m.get(k)==v for k,v in {'session':self.session,'turn':self.turn,'body_sha256':self.body_hash,'destination':self.destination,'model':self.model_name,'campaign':self.campaign.campaign_id}.items())
            def upstream_headers(self):
                self.memory.require(self.prepared_wire)
                if self.cancel_requested.is_set() or time.monotonic()>=review_deadline[0]: raise GateError(403,'approval_expired')
                return super().upstream_headers()
            def check_delivery(self): self.memory.require(self.prepared_wire)
            def validate_answer_content(self,answer):
                super().validate_answer_content(answer)
                if answer!=ANSWER: raise ValueError('fixture_answer')
            def validate_provider_fields(self,value):
                if CANARY.encode() in encoded(value): raise ValueError('canary')
        gate=Gate(PolicyAuthorizationGateway((PolicyRule('model.egress','model:openai-r1-offline','dispatch',ACTOR),)),audit,review,upstream_port=receiver.server_port,campaign=Campaign.initialize(root/'campaign.sqlite3'),secret_store=Dummy(),tokenizer=LocalTokenizer(PACKAGE/'r1-tokenizer'),clock=clock)
        if getattr(host,'_approval_file',False): host._approval_cancelled=gate.cancel_requested
        stack.callback(gate.close)
        proof=FrozenContext.retrieve(service,question,session=gate.session,turn=gate.turn,expires=deadline)
        proof.verify(service,question,session=gate.session,turn=gate.turn)
        class Memory:
            status='ready'; context=proof.context; digest=digest(proof.context.encode()); records=json.loads(proof.proof_bytes)['records']
            def require(self,raw):
                if time.monotonic()>=proof.expires or digest(host.review.path.read_bytes())!=host.review.pin or gate.cancel_requested.is_set() or proof.identity[:4]!=(gate.actor,gate.session,gate.turn,question): raise GateError(403,'snapshot_invalid')
                if [m['content'] for m in json.loads(raw)['messages'] if m['role']=='user']!=[question+'\n\n'+context_block(proof.context)]: raise GateError(403,'memory_context_mismatch')
            def authenticate(self,token): raise GateError(403,'runtime_memory_route_disabled')
        gate.memory=Memory()
        assert [r['id'] for r in gate.memory.records]==[IDS['acme.txt']]
        server=start_server(stack,build_pilot_server(gate)); ports=[server.server_port,receiver.server_port]
        binding={'token':gate.token,'session':gate.session,'turn':gate.turn,'question':question,'bound_question':question,'bound_session':gate.session,'bound_turn':gate.turn,'expiry':proof.expires,'context':proof.context}
        if old: binding.update(old)
        with (home/'stdout.txt').open('wb') as stdout,(home/'stderr.txt').open('wb') as stderr:
            process=subprocess.Popen([str(PY),'-I','-B',str(ROOT/'scripts/r2_snapshot_probe.py'),'--child',str(home),str(server.server_port)],executable=str(PY),cwd=home,env=clean_child_env(home),stdin=subprocess.PIPE,stdout=stdout,stderr=stderr)
            effects['child_pid']=process.pid
            timing['child_launch']=time.monotonic()
            try: process.communicate(encoded(binding)+b'\n',timeout=max(.001,deadline-time.monotonic()))
            except BaseException:
                gate.cancel()
                if process.poll() is None: process.kill(); effects['forced_stop']=True
                process.communicate(timeout=10); raise
            finally:
                effects.update(child_exit=process.poll(),dispatches=gate.dispatches,delivery_committed=gate.delivery_committed,receipts=receipts)
                timing['child_exit']=time.monotonic()
        native=json.loads((home/'native.json').read_bytes())
        if gate.classify(native)['answer'] is not None:
            try: proof.verify(service,question,session=gate.session,turn=gate.turn)
            except Exception:
                gate.state='uncertain'; gate.reason='publication_proof_failed'
        result=gate.finalize(native)
        timing['terminal']=time.monotonic()
        effects.update(result=result,dispatches=gate.dispatches,delivery_committed=gate.delivery_committed)
        for thread in review_threads:
            thread.join(timeout=.5)
            if thread.is_alive(): raise RuntimeError('review_thread_alive')
        timing['review_threads_closed']=time.monotonic()
        with closing(sqlite3.connect(root/'campaign.sqlite3')) as db: ledger=db.execute('select turn,wire_hash from reservations').fetchall()
        report={'native':native,'result':result,'receipts':receipts,'reservations':ledger,'campaign':gate.campaign.campaign_id,'reviews':len(reviews),'native_requests':len(bodies),'canary_absent':all(CANARY.encode() not in raw for raw in bodies),'child_exit':process.returncode,'session':gate.session,'turn':gate.turn,'nonce':nonce,'snapshot':{k:binding[k] for k in ('bound_question','bound_session','bound_turn','context','expiry')},'context_sha256':digest(proof.context.encode()),'wire_sha256':gate.body_hash,'events':audit.read_operation(gate.turn)}
    timing['servers_closed']=time.monotonic()
    for port in ports:
        with closing(socket.socket()) as probe: assert probe.connect_ex(('127.0.0.1',port))==10061
    report['listeners_closed']=True
    timing['ports_verified']=time.monotonic()
    report.update(review_threads_closed=all(not t.is_alive() for t in review_threads),child_pid=effects['child_pid'],natural_exit=not effects.get('forced_stop',False),timing=timing,proof_sha256=digest(proof.proof_bytes),review_sha256=[r.sha256 for r in reviews],review_bytes=[len(r.body) for r in reviews],review_payloads=[json.loads(r.body) for r in reviews],approval_deadline=review_deadline[0] if review_deadline else None)
    return report


def host_command(root, pinned):
    req=json.loads((root/'command.json').read_bytes()); profile=Path(req['profile_root']); state=profile/'state'; parent=profile/'collections'
    config=Path(req['config']); pin=pinned; action=req['action']; audit=DurablePilotAudit(root/'audit.jsonl')
    timing={'start':time.monotonic()}; effects={}; trace=[]; stores=[]
    original_open=Ownership.open; original_close=R2Store.close; original_lock=Ownership._lock; original_execute=R2Store._execute; original_bind=R2Store.commit_binding
    def lock(owner,key):
        original_lock(owner,key); trace.append(['lock',key])
    def opened(owner,target,**kw):
        owner.require(target); store=original_open(owner,target,**kw); stores.append((owner,store)); trace.append(['open',str(target)]); return store
    def closed(store):
        original_close(store); trace.append(['close',str(store.path)]); timing['database_closed']=time.monotonic()
    def execute(store,sql,*args,**kw):
        if any(x in sql.lower() for x in ('document_json','source_json','memory_records_fts')): trace.append(['protected_query',threading.current_thread().name])
        return original_execute(store,sql,*args,**kw)
    def binding(store,*args,**kw):
        trace.append(['binding_write',str(store.path)]); return original_bind(store,*args,**kw)
    Ownership.open=opened; Ownership._lock=lock; R2Store.close=closed; R2Store._execute=execute; R2Store.commit_binding=binding
    # The only child executable and network destinations permitted are the frozen native probe and IPv4 loopback.
    guard()
    args=dict(state_root=state,allowed_parent=parent,require_supervisor=False)
    try:
        if action=='initialize': result=provision_collection(config,pin,audit=audit,**args)
        elif action=='enroll':
            raw,newpin=enroll_collection(config,pin,encoded(req['receipt']),audit_records=records(Path(req['provision_audit'])),**args)
            result={'config':json.loads(raw),'pin':newpin}
        elif action=='inspect':
            cfg=json.loads(config.read_bytes()); assert digest(config.read_bytes())==pin
            owner=Ownership(state,parent); path=Path(cfg['destination'])
            with owner.acquire((path,),profile=cfg['profile']):
                store=owner.open(path,read_only=True); result={'authority':store.authority(),'pending':store.pending(),'logical':store.logical(),'collection_id':store.collection_id(),'schema':store._execute("SELECT value FROM memory_metadata WHERE key='schema_version'").fetchone()[0]}
        else:
            cfg=json.loads(config.read_bytes())
            host=SnapshotHost(config,pin,profile=cfg['profile'],console=sys.stdin,output=sys.stdout,cancelled=threading.Event(),audit=audit,documents_root=profile/'documents',approved_names=tuple(CORPUS),**args)
            if req.get('manual_review') is True:
                from r2_w1_manual_input import read_manual
                import msvcrt
                if not sys.stdin.isatty(): raise ValueError('manual_console_required')
                def manual_answer(expires):
                    return read_manual(root,expires,kbhit=msvcrt.kbhit,getwch=msvcrt.getwch,cancelled=host.review.cancelled)
                host._console_answer=manual_answer
            if req.get('approval_file') is True:
                from r2_w1_approval_file import await_decision
                from r2_w1_manual_input import prompt_info
                if req.get('manual_review'): raise ValueError('multiple_approval_channels')
                host._approval_file=True
                def file_answer(expires):
                    raw=(root/'console.txt').read_bytes(); info=prompt_info(raw); lines=raw.splitlines()
                    review=json.loads(lines[-3] if lines[-2].startswith(b'W1_REVIEW_OPEN=') else lines[-2])
                    review.update(collection_id=host.collection_id,policy_sha256=digest(encoded(RULES)),config_sha256=pin)
                    return await_decision(root,review,info['nonce'],expires,cancelled=getattr(host,'_approval_cancelled',host.review.cancelled))
                host._console_answer=file_answer
            policy=encoded(RULES)
            if action=='bind': result=vars(host.bind(cfg['collection_id'],'p1',policy))
            elif action=='import': result=vars(host.mutate(policy,'p1',req['name']))
            elif action=='read':
                with host.collection(policy,'p1') as (service,_): result=service.retrieve(QUESTION,session='unbound',turn='unbound')
            elif action=='ask':
                with host.collection(policy,'p1') as (service,_): result=native_turn(root,host,service,audit,req['case'],req.get('old'),timing,effects,timing['start']+90)
            else: raise ValueError('unknown_command')
        report={'result':result,'pid':os.getpid()}
    except Exception as exc:
        import traceback
        traceback.print_exc(); report={'error':type(exc).__name__,'reason':str(exc),'pid':os.getpid()}
    finally:
        cleanup_verified=all(s._connection is None and not o._held and not o.unresolved for o,s in stores)
        if cleanup_verified: timing['lock_release_verified']=time.monotonic()
        audit.close(); timing['owner_closed']=time.monotonic()
        report.update(trace=trace,cleanup_verified=cleanup_verified,effects=effects,timing=timing)
    if effects:
        # Preserve effects independently of the final report write.
        with (root/'effects.json').open('xb',buffering=0) as stream:
            raw=encoded(effects)
            if stream.write(raw)!=len(raw): raise OSError('effects_short_write')
            os.fsync(stream.fileno())
    write(root/'report.json',report)
    print('W1_RESULT',flush=True)
    return 0 if 'result' in report else 2


if __name__=='__main__':
    raise SystemExit(host_command(Path(sys.argv[1]).resolve(),sys.argv[2]))
