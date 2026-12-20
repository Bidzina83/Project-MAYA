"""Host-only W2-A fixture and authority commands. No native runtime launch."""
from contextlib import closing
from pathlib import Path
import json
import os
import sys
import sqlite3
import threading
import time
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
sys.path.insert(0,str(ROOT/'src'))
from project_maya.governance import ActionDeniedError,PolicyRule,PolicyAuthorizationGateway
from project_maya.memory.r2_host import _rules,_decode_rules
from project_maya.memory.r2_business import prepared,R2BusinessMemory
from project_maya.memory.r2_store import R2Store
from project_maya.memory.sqlite_vector import LocalSQLiteVectorRetriever
from project_maya.memory.r2_snapshot_owner import SnapshotHost,Ownership,AdmissionJournal,provision_collection,enroll_collection,encoded
from project_maya.pilot_model_gate import DurablePilotAudit
import r2_w1_approval_file as approval
from r2_w1_manual_input import prompt_info

ACTOR='synthetic-operator'
CORPUS={'acme.txt':b'Acme PO1042: payment within 30 days of invoice.','denied.txt':b'Acme private account DENIED_PB_CANARY. Payment within 90 days.'}
IDS={n:prepared(n,b,1)[1][0]['id'] for n,b in CORPUS.items()}
POLICY=_rules(PolicyAuthorizationGateway(tuple(PolicyRule(c,t,o,ACTOR) for c,t,o in [('memory.read','business_document','search'),('memory.read',IDS['acme.txt'],'recall'),*(('memory.ingest',n,'import') for n in CORPUS),*(('memory.write',i,'remember') for i in IDS.values())])))


def put(path,value):
    with path.open('xb') as f: f.write(encoded(value))


def records(path): return [json.loads(line) for line in path.read_bytes().splitlines()]


def fixture(root,kind):
    root.mkdir(); state=root/'state'; (state/'ownership').mkdir(parents=True); parent=root/'collections'; parent.mkdir(); docs=root/'documents'; docs.mkdir()
    for n,b in CORPUS.items(): (docs/n).write_bytes(b)
    target=parent/'business.sqlite3'; profile=root.name
    provision=root/'provision.json'
    put(provision,{'profile':profile,'actor':ACTOR,'destination':str(target),'operation':'initialize','rules':_rules(PolicyAuthorizationGateway((PolicyRule('memory.write',str(target),'initialize',ACTOR),))),'state_root':str(state),'allowed_parent':str(parent)})
    pin=approval.digest(provision.read_bytes())
    if kind=='initialize':
        return {'root':str(root),'state':str(state),'parent':str(parent),'docs':str(docs),'config':str(provision),'pin':pin,'target':str(target),'profile':profile,'provision':str(provision),'provision_pin':pin}
    audit=DurablePilotAudit(root/'provision-audit.jsonl')
    try: receipt=provision_collection(provision,pin,state_root=state,allowed_parent=parent,audit=audit,require_supervisor=False)
    finally: audit.close()
    raw,admin_pin=enroll_collection(provision,pin,encoded(receipt),state_root=state,allowed_parent=parent,audit_records=records(root/'provision-audit.jsonl'),require_supervisor=False)
    config=root/'admin.json'; config.write_bytes(raw); put(root/'receipt.json',receipt)
    if kind in ('populated','bound','moved','restored','missing_marker'):
        # Explicit independent fixture seeding, not a tested product import.
        with closing(R2Store(target)) as store:
            for n,b in CORPUS.items():
                source,chunks=prepared(n,b,1); oid=uuid4().hex; store.begin_operation(oid); store.replace_source(source,chunks,expected=None,operation_id=oid); store.acknowledge(oid)
            if kind in ('bound','moved','missing_marker'):
                audit=DurablePilotAudit(root/'fixture-authority.jsonl')
                try:
                    svc=R2BusinessMemory(store,PolicyAuthorizationGateway(_decode_rules(POLICY)),ACTOR,audit,documents_root=docs,approved_names=tuple(CORPUS),policy_version='p1')
                    store.set_authority(svc._authority_binding())
                finally: audit.close()
            if kind=='missing_marker':
                with store._require_connection() as db: db.execute("DELETE FROM memory_metadata WHERE key='r2_authority'")
            if kind=='restored':
                restored=parent/'restored.sqlite3'; store.snapshot(restored)
        if kind=='restored':
            source_target=target; target=restored
            with closing(R2Store(target)) as store:
                store._renew_restored_identity(); cfg=json.loads(raw); cfg['collection_id']=store.collection_id(); cfg['rules']=[]; cfg['destination']=str(target); raw=encoded(cfg); config.write_bytes(raw); admin_pin=approval.digest(raw)
            changed=json.loads(provision.read_bytes()); changed['destination']=str(target); changed['rules']=_rules(PolicyAuthorizationGateway((PolicyRule('memory.write',str(target),'initialize',ACTOR),)))
            provision=root/'restored-provision.json'; put(provision,changed); pin=approval.digest(provision.read_bytes())
        if kind=='moved':
            from shutil import copyfile
            moved=parent/'moved.sqlite3'; copyfile(target,moved); target=moved; cfg=json.loads(raw); cfg['destination']=str(moved); raw=encoded(cfg); config.write_bytes(raw); admin_pin=approval.digest(raw)
    if kind=='v1':
        old=parent/'legacy-v1.sqlite3'
        with closing(LocalSQLiteVectorRetriever(old)): pass
        target=old; cfg=json.loads(raw); cfg['destination']=str(target); raw=encoded(cfg); config.write_bytes(raw); admin_pin=approval.digest(raw)
    if kind=='v2':
        # Explicit old-schema marker fixture; not a historical V2 database.
        with closing(sqlite3.connect(target)) as db:
            with db:
                assert db.execute("UPDATE memory_metadata SET value='2' WHERE key='schema_version'").rowcount==1
        with closing(sqlite3.connect(target.as_uri()+'?mode=ro',uri=True)) as db:
            assert db.execute("SELECT value FROM memory_metadata WHERE key='schema_version'").fetchone()==('2',)
    result={'root':str(root),'state':str(state),'parent':str(parent),'docs':str(docs),'config':str(config),'pin':admin_pin,'target':str(target),'profile':profile,'collection_id':json.loads(raw)['collection_id'],'provision':str(provision),'provision_pin':pin,'receipt':receipt}
    if kind=='restored': result['source_target']=str(source_target)
    return result


def inspect(f):
    path=Path(f['target']); result={'exists':path.exists()}
    if not path.exists(): return result
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db:
        result['metadata']=db.execute('SELECT key,value FROM memory_metadata ORDER BY key').fetchall()
        tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        result['pending']=db.execute('SELECT * FROM r2_pending ORDER BY operation_id').fetchall() if 'r2_pending' in tables else []
        result['sources']=db.execute('SELECT * FROM r2_sources ORDER BY source_id').fetchall() if 'r2_sources' in tables else []
        result['records']=db.execute('SELECT record_id,document_json FROM memory_records ORDER BY record_id').fetchall()
        result['fts']=db.execute('SELECT record_id,content FROM memory_records_fts ORDER BY record_id').fetchall()
    return result


def fixture_assertions(f,kind):
    snapshot=inspect(f)
    if kind=='initialize':
        assert snapshot=={'exists':False}; return snapshot
    meta=dict(snapshot['metadata'])
    if kind=='v1': assert meta['schema_version']=='1'
    elif kind=='v2': assert meta['schema_version']=='2'
    else: assert meta['schema_version']=='3'
    if kind in ('populated','bound','moved','restored','missing_marker'):
        assert len(snapshot['sources'])==len(snapshot['records'])==len(snapshot['fts'])==2
        for name,raw in CORPUS.items():
            source=next(json.loads(s) for _,s in snapshot['sources'] if json.loads(s)['source_path']==name)
            record=next(json.loads(s) for _,s in snapshot['records'] if json.loads(s)['source_path']==name)
            expected_source,expected_records=prepared(name,raw,1)
            assert source==expected_source and all(record[k]==v for k,v in expected_records[0].items())
            assert (IDS[name],raw.decode()) in snapshot['fts']
        if kind=='missing_marker': assert 'r2_authority' not in meta
        if kind=='moved': assert meta['r2_authority'].startswith('bound:') and Path(f['receipt']['destination']).is_file() and f['receipt']['destination']!=f['target']
        if kind=='restored':
            source=inspect({**f,'target':f['source_target']}); assert Path(f['target'])!=Path(f['source_target'])
            assert dict(source['metadata'])['r2_collection_id']==f['receipt']['collection_id']!=meta['r2_collection_id'] and meta['r2_authority']=='unbound'
            assert all(source[k]==snapshot[k] for k in ('sources','records','fts','pending'))
    assert not snapshot['pending']
    return snapshot


def main(root,authority_pin):
    root=Path(root).resolve(); req=json.loads((root/'command.json').read_bytes())
    authority,raw=approval.read(root/'startup-authority.json')
    if approval.digest(raw)!=authority_pin: raise ValueError('startup_authority_pin')
    f=authority['fixture']; action=authority['action']; config_pin=f['pin']; policy_pin=authority['policy_pin']
    if req['action']!=action or req['fixture']!=f or req['config']!=f['config'] or req['config_pin']!=config_pin or req['policy_pin']!=policy_pin or req['policy_path']!=authority['policy_path'] or req.get('fault')!=authority['fault']:
        raise ValueError('startup_scope_mismatch')
    if authority['actor']!=ACTOR or authority['run_id']!=req['run_id'] or authority['label']!=req['label'] or root.name!=authority['label']:
        raise ValueError('startup_identity_mismatch')
    audit=DurablePilotAudit(root/'audit.jsonl'); cancel=threading.Event()
    prohibited=[]
    def guard(event,args):
        if event.startswith('socket.') or event in ('subprocess.Popen','os.system','os.startfile'):
            prohibited.append(event); raise PermissionError('host_only')
    sys.addaudithook(guard)
    trace=[]; stores=[]; owners=[]; original_execute=R2Store._execute; original_bind=R2Store.commit_binding; original_open=R2Store._open; original_close=R2Store.close; original_lock=Ownership._lock
    def execute(store,sql,*args,**kwargs):
        if any(k in sql.lower() for k in ('document_json','source_json','memory_records_fts')): trace.append('protected_read')
        return original_execute(store,sql,*args,**kwargs)
    def bind(store,*args,**kwargs):
        result=original_bind(store,*args,**kwargs); trace.append('binding_write'); return result
    def opened(store): trace.append('open'); stores.append(store); return original_open(store)
    def closed(store): original_close(store); trace.append('close')
    def locked(owner,key):
        original_lock(owner,key); owners.append(owner); trace.append('lock')
    R2Store._execute=execute; R2Store.commit_binding=bind; R2Store._open=opened; R2Store.close=closed; Ownership._lock=locked
    kw=dict(state_root=Path(f['state']),allowed_parent=Path(f['parent']),require_supervisor=False)
    fault=authority['fault']; fault_hits=[]
    class InjectedPersistenceError(OSError): pass
    def fail_persistence(path,stage,value=None):
        fact={'fault':fault,'stage':stage,'file':path.name,'exists':path.exists(),'sha256':approval.digest(path.read_bytes()) if path.exists() else None,'attempt_sha256':approval.digest(encoded(value)) if value is not None else None,'at':time.monotonic()}
        put(root/'persistence-fault.json',fact); fault_hits.append(fact)
        raise InjectedPersistenceError('audit_pre_effect_failed')
    try:
        if action=='initialize':
            if f['config']!=f['provision'] or config_pin!=f['provision_pin']: raise ActionDeniedError('startup_provision_pin')
            result=provision_collection(Path(f['provision']),f['provision_pin'],audit=audit,**kw)
        elif action=='enroll':
            audit_path=Path(authority['provision_audit']); audit_raw=audit_path.read_bytes()
            if approval.digest(audit_raw)!=authority['provision_audit_pin']: raise ActionDeniedError('startup_audit_pin')
            raw,pin=enroll_collection(Path(f['provision']),f['provision_pin'],encoded(req['receipt']),audit_records=[json.loads(line) for line in audit_raw.splitlines()],**kw)
            result={'config':json.loads(raw),'pin':pin}
        elif action=='legacy':
            with closing(R2Store(Path(f['target']))) as store:
                svc=R2BusinessMemory(store,PolicyAuthorizationGateway(()),ACTOR,audit,documents_root=Path(f['docs']),approved_names=(),policy_version='p1'); svc.bind_restored_policy(trusted_gateway=PolicyAuthorizationGateway((PolicyRule('memory.write',f['collection_id'],'bind_policy',ACTOR),)))
        else:
            host=SnapshotHost(Path(f['config']),config_pin,profile=f['profile'],console=sys.stdin,output=sys.stdout,cancelled=cancel,audit=audit,documents_root=Path(f['docs']),approved_names=tuple(CORPUS),**kw)
            if req.get('actor',ACTOR)!=host.actor or req.get('destination',f['target'])!=str(host.path) or req.get('collection_id',f['collection_id'])!=host.collection_id: raise ActionDeniedError('scope_mismatch')
            policy=encoded(req['policy']); policy_path=Path(authority['policy_path'])
            def check_policy():
                if approval.digest(policy_path.read_bytes())!=policy_pin or policy_path.read_bytes()!=policy: raise ActionDeniedError('scope_changed')
            check_policy(); original_scope=host.review._scope
            def checked_scope(service,ident): check_policy(); return original_scope(service,ident)
            host.review._scope=checked_scope
            def answer(expires):
                raw=(root/'console.txt').read_bytes(); info=prompt_info(raw); review=json.loads(raw.splitlines()[-2]); review['policy_sha256']=policy_pin
                if fault in ('consume_write','consume_readback','terminal_write','terminal_readback','terminal_race'):
                    original=approval.publish; original_read=approval.read
                    def inject_read(path):
                        kind='consumed.json' if fault=='consume_readback' else 'review-terminal.json'
                        if fault in ('consume_readback','terminal_readback') and path.name==kind and path.exists():
                            fail_persistence(path,'readback')
                        return original_read(path)
                    def inject(path,value):
                        if fault=='terminal_race' and path.name=='review-terminal.json':
                            put(root/'terminal-lock-held.json',{'at':time.monotonic()})
                            until=time.monotonic()+2
                            while not (root/'late-helper-ready.json').exists() and time.monotonic()<until: time.sleep(.005)
                            if not (root/'late-helper-ready.json').exists(): raise RuntimeError('race_barrier_missing')
                            written=original(path,value)
                            put(root/'terminal-published.json',{'at':time.monotonic(),'sha256':approval.digest(written)})
                            return written
                        kind='consumed.json' if fault.startswith('consume') else 'review-terminal.json'
                        if fault in ('consume_write','terminal_write') and path.name==kind:
                            fail_persistence(path,'write',value)
                        return original(path,value)
                    approval.publish=inject; approval.read=inject_read
                def wait(seconds):
                    if (root/'cancel.json').exists(): cancel.set()
                    time.sleep(seconds)
                value=approval.await_decision(root,review,info['nonce'],expires,cancelled=cancel,run_root=approval.W2A_OUT,sleep=wait)
                if fault in ('config_change','policy_change','data_change','cancel_after'):
                    if value!=info['nonce'] or approval.read(root/'consumed.json')[0]['outcome']!='approved': raise RuntimeError('fault_requires_accepted_approval')
                    put(root/'scope-fault-barrier.json',{'fault':fault,'consumed_sha256':approval.digest((root/'consumed.json').read_bytes()),'at':time.monotonic()})
                if fault=='config_change':
                    changed=json.loads(Path(f['config']).read_bytes()); changed['actor']='foreign'; Path(f['config']).write_bytes(encoded(changed))
                if fault=='policy_change':
                    changed=json.loads(policy); changed[1]['decision']='deny'; policy_path.write_bytes(encoded(changed))
                if fault=='data_change':
                    with closing(sqlite3.connect(f['target'])) as db:
                        with db: db.execute("UPDATE r2_sources SET source_json=json_set(source_json,'$.retention','fixture_changed')")
                if fault=='cancel_after': cancel.set()
                if fault in ('consume_write','consume_readback') and not value and len(fault_hits)==1:
                    raise ActionDeniedError('audit_pre_effect_failed')
                if not value and time.monotonic()>=expires:
                    notified=time.monotonic(); print('Approval expired. No request sent. Cleanup in progress.',flush=True)
                    put(root/'expiry-notified.json',{'at':notified,'deadline':expires})
                return value
            host._console_answer=answer
            if action=='replay':
                # Resubmission to the exact consumed challenge, never a new grant.
                try: approval.submit(Path(req['replay_path']),req['replay_nonce'],run_root=approval.W2A_OUT)
                except ValueError as exc:
                    if str(exc)!='review_unavailable': raise
                    raise ActionDeniedError('approval_replay') from exc
                raise RuntimeError('replay_accepted')
            if action=='bind': result=vars(host.bind(f['collection_id'],'p1',policy))
            else:
                with host.collection(policy,'p1') as (service,_): result=service.retrieve('What are Acme payment terms?',session='w2a',turn='w2a')
        report={'result':result}
    except Exception as exc: report={'reason':str(exc),'error':type(exc).__name__}
    finally: audit.close()
    report.update(pid=os.getpid(),trace=trace,fault_hits=fault_hits,authority_sha256=authority_pin,forbidden_attempts=prohibited,cleanup_verified=all(getattr(s,'_connection',None) is None for s in stores) and all(not o._held and not o.unresolved for o in owners))
    put(root/'report.json',report); print('W2A_RESULT',flush=True)
    return 0 if 'result' in report else 2


if __name__=='__main__': raise SystemExit(main(*sys.argv[1:]))
