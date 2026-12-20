"""W2-A host-only acceptance harness. Execution requires a reviewed mapping."""
import json
from pathlib import Path
import sys
import hashlib
import os
import subprocess
import time
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[1]
MATRIX=ROOT/'docs/architecture/maya_r2_w2a_executable_mapping.json'
SOURCE_FREEZE=ROOT/'docs/architecture/maya_r2_w2a_source_freeze.json'
EXECUTION_APPROVAL=ROOT/'docs/architecture/maya_r2_w2a_execution_approval.json'
OUT=ROOT/'.codex-build/r2-w2a-authority-1'
PY=ROOT/'.codex-build/maya-r1-l6-default-off-1-checks/extracted/Maya-R1-L6-Default-Off-1/python/python.exe'


def mapping():
    value=json.loads(MATRIX.read_bytes())
    ids=[row['id'] for row in value['cases']]
    expected=[f'S01.{i:02}' for i in range(1,20)]+[f'S02.{i:02}' for i in range(1,8)]+[f'S03.{i:02}' for i in range(1,12)]+['A01','A02','A03a','A03b','A03c','A03d','A04','A05a','A05b','A06a','A06b']
    if ids!=expected: raise ValueError('mapping_inventory')
    if any(r.get('executable') and (not r.get('entry') or not r.get('assertions') or 'mode' not in r or 'fault' not in r) for r in value['cases']): raise ValueError('mapping_fields')
    return value


def main():
    if not __debug__: raise SystemExit('W2-A requires acceptance assertions enabled')
    value=mapping()
    if sys.argv[1:]==['--inventory']:
        print(json.dumps({'count':len(value['cases']),'unmapped':[r['id'] for r in value['cases'] if not r['executable']]})); return 0
    if sys.argv[1:]!=['--execute-reviewed']: raise SystemExit('Execution requires separate W2-A approval')
    if not EXECUTION_APPROVAL.is_file(): raise SystemExit('W2-A source review and execution approval required')
    frozen=SOURCE_FREEZE.read_bytes(); approval=json.loads(EXECUTION_APPROVAL.read_bytes())
    if approval!={'approved':True,'source_freeze_sha256':hashlib.sha256(frozen).hexdigest()}: raise SystemExit('W2-A execution approval does not bind reviewed source')
    reviewed=json.loads(frozen)
    if reviewed['mapping_count']!=len(value['cases']): raise SystemExit('W2-A reviewed mapping count mismatch')
    for name,expected in reviewed['files'].items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=expected: raise SystemExit('W2-A reviewed source changed: '+name)
    if any(not r['executable'] for r in value['cases']): raise SystemExit('W2-A incomplete mapping')
    execute(value,reviewed,hashlib.sha256(frozen).hexdigest())


def execute(value,reviewed,freeze_sha):
    from r2_w2a_authority import fixture,fixture_assertions,inspect,put,POLICY,ACTOR,IDS,CORPUS
    import r2_w1_approval_file as a
    from r2_w1_manual_input import release_process_handle
    from check_r2_w1 import r1_history
    from project_maya.memory.r2_snapshot_owner import Ownership
    run_id=uuid4().hex; passed=[]; complete=False; integrity_verified=False; failure=None; current_case=None
    history=r1_history()
    accepted=json.loads((ROOT/'.codex-build/r2-w1-approval-file-3/freeze.json').read_bytes())['r1_history']
    assert history==accepted
    assert {name:raw.decode('utf-8') for name,raw in CORPUS.items()}==reviewed['corpus']
    for name,raw in CORPUS.items():
        frozen=reviewed['corpus_identity'][name]; assert frozen=={'sha256':a.digest(raw),'source_id':a.digest(name.encode()),'chunk_id':IDS[name],'start':0,'end':len(raw.decode('utf-8')),'revision':1}
    sources={str(ROOT/p):h for p,h in reviewed['files'].items()}
    interactive=[r['id'] for r in value['cases'] if r['action']=='bind']+['S03.05-first','S03.10-first','S03.11-first','S02.07-review','S03.11-second','A06a-readback','A06b-readback']
    assert all(a.digest(Path(p).read_bytes())==h for p,h in sources.items())
    OUT.mkdir()
    put(OUT/'freeze.json',{'revision':'W2-A','run_id':run_id,'interactive':interactive,'sources':sources,'r1_history':history,'cases':value['cases'],'corpus_identity':reviewed['corpus_identity'],'reviewed_source_freeze_sha256':freeze_sha})
    def run(label,f,action,*,policy=None,mode=None,fault=None,overrides=None,stale_nonce=None):
        root=OUT/label; root.mkdir(); policy=POLICY if policy is None else policy
        policy_path=root/'policy.json'; put(policy_path,policy)
        policy_pin=a.digest(policy_path.read_bytes()); authority={'fixture':f,'action':action,'policy_path':str(policy_path),'policy_pin':policy_pin,'fault':fault,'actor':ACTOR,'run_id':run_id,'label':label}
        if action=='enroll':
            audit_path=Path(f.get('provision_audit',str(Path(f['root'])/'provision-audit.jsonl')))
            authority.update(provision_audit=str(audit_path),provision_audit_pin=a.digest(audit_path.read_bytes()))
        put(root/'startup-authority.json',authority); authority_pin=a.digest((root/'startup-authority.json').read_bytes())
        req={'fixture':f,'action':action,'policy':policy,'policy_path':str(policy_path),'policy_pin':policy_pin,'approval_file':mode is not None,'run_id':run_id,'label':label,'config':f['config'],'config_pin':f['pin'],'fault':fault,**({'receipt':f['receipt']} if action=='enroll' else {}),**(overrides or {})}
        put(root/'command.json',req)
        command_before=inspect(f); put(root/'fixture-before.json',command_before)
        def journal_inventory():
            base=Path(f['state'])/'ownership'
            return {p.name:a.digest(p.read_bytes()) for p in base.glob('*-operation-*') if p.is_file()}
        journal_before=journal_inventory(); put(root/'journal-before.json',journal_before)
        start=time.monotonic(); limit=start+90; handled=False; count=0; observed=None; submit_errors=[]; helpers=[]; exitcode=None; expiry_notice=None; challenge=None; late_attempt=False; forced=False; host_exited=None; closed_at=None; handle_closed=False; helper_records=[]
        with (root/'console.txt').open('xb') as out,(root/'stderr.txt').open('xb') as err:
            env={k:os.environ[k] for k in ('SYSTEMROOT','WINDIR','PATH','TEMP','TMP','USERPROFILE','LOCALAPPDATA','APPDATA','HOME') if k in os.environ}
            p=subprocess.Popen([str(PY),'-I','-B',str(ROOT/'scripts/r2_w2a_authority.py'),str(root),authority_pin],stdin=subprocess.DEVNULL,stdout=out,stderr=err,env=env)
            try:
                while p.poll() is None:
                    raw=(root/'console.txt').read_bytes(); print(raw[count:].decode('utf-8'),end='',flush=True); count=len(raw)
                    if expiry_notice is None and b'Approval expired.' in raw: expiry_notice=time.monotonic()
                    path=root/'challenge.json'
                    if mode and not handled and path.exists():
                        handled=True; _,c,cr=a.current(path,OUT); challenge=c
                        raw=(root/'console.txt').read_bytes(); print(raw[count:].decode('utf-8'),end='',flush=True); count=len(raw)
                        displayed_review=dict(c['review']); displayed_review.pop('policy_sha256')
                        assert a.encoded(displayed_review) in raw.splitlines() and f"Type {c['nonce']} to approve or n to deny (30 seconds).".encode() in raw.splitlines()
                        observed=time.monotonic()
                        if mode=='early':
                            a.publish(root/'decision.json',{'schema':1,'challenge':c,'challenge_sha256':a.digest(cr),'decision':'approve','answer':c['nonce'],'submitted_at':observed})
                        else:
                            a.display_receipt(root,c,cr,observed)
                            if mode=='human': print(f"& '{sys.executable}' -B '{ROOT/'scripts/r2_w2a_submit.py'}' --challenge '{path}' --decision '{c['nonce']}'",flush=True)
                            elif mode in ('cancel','cancel_race'): put(root/'cancel.json',{'cancel':True})
                            elif mode in ('expire','expiry_race'): pass
                            elif mode in ('foreign_run','foreign_command','foreign_target'):
                                altered=dict(c); field={'foreign_run':'run_id','foreign_command':'command','foreign_target':'config_sha256'}[mode]; altered[field]='foreign'
                                a.publish(root/'decision.json',{'schema':1,'challenge':altered,'challenge_sha256':a.digest(cr),'decision':'approve','answer':c['nonce'],'submitted_at':time.monotonic()})
                            elif mode=='duplicate':
                                for i in range(2):
                                    with (root/f'helper-{i}.txt').open('xb') as log:
                                        helpers.append(subprocess.Popen([sys.executable,'-B',str(ROOT/'scripts/r2_w2a_submit.py'),'--challenge',str(path),'--decision',c['nonce']],stdin=subprocess.DEVNULL,stdout=log,stderr=log))
                            elif mode=='redirect':
                                alias=OUT/(label+'-redirect')
                                # A directory junction needs no symlink developer-mode grant.
                                subprocess.run(['cmd.exe','/d','/c','mklink','/J',str(alias),str(root)],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=5)
                                try: a.submit(alias/'challenge.json',c['nonce'],run_root=OUT)
                                except ValueError as exc: submit_errors.append(str(exc)); put(root/'cancel.json',{'cancel':True})
                            else:
                                if mode=='stale': assert stale_nonce and stale_nonce!=c['nonce']
                                a.submit(path,'n' if mode=='deny' else stale_nonce if mode=='stale' else c['nonce'],run_root=OUT)
                    if mode in ('expiry_race','cancel_race') and handled and not late_attempt and (root/'terminal-lock-held.json').exists():
                        late_attempt=True
                        with (root/'late-helper.txt').open('xb') as log:
                            helpers.append(subprocess.Popen([sys.executable,'-B',str(ROOT/'scripts/r2_w2a_submit.py'),'--challenge',str(root/'challenge.json'),'--decision',challenge['nonce']],stdin=subprocess.DEVNULL,stdout=log,stderr=log))
                        put(root/'late-helper-started.json',{'at':time.monotonic()})
                    if mode in ('expire','expiry_race') and challenge:
                        limit=min(limit,challenge['opened']+45)
                        if expiry_notice is None and time.monotonic()>=challenge['opened']+34: raise TimeoutError('notification_deadline')
                    if time.monotonic()>=limit: raise TimeoutError('command_deadline')
                    time.sleep(.02)
                exitcode=p.returncode; host_exited=time.monotonic()
                raw=(root/'console.txt').read_bytes(); print(raw[count:].decode(),end='',flush=True)
                if expiry_notice is None and b'Approval expired.' in raw: expiry_notice=time.monotonic()
            finally:
                if p.poll() is None: forced=True; p.kill(); p.wait(timeout=10)
                for helper in helpers:
                    if helper.poll() is None:
                        try: helper.wait(timeout=2)
                        except subprocess.TimeoutExpired: helper.kill(); helper.wait(timeout=5); submit_errors.append('forced')
                    submit_errors.append('published' if helper.returncode==0 else 'refused'); helper_records.append({'pid':helper.pid,'exit':helper.returncode,'handle_closed':release_process_handle(helper)})
                handle_closed=release_process_handle(p)
                closed_at=time.monotonic()
                put(root/'runner.json',{'exit':p.returncode,'elapsed':closed_at-start,'host_exit_observed':host_exited,'forced':forced,'started':start,'handles_closed_at':closed_at,'deadline':limit,'displayed':observed,'notification':expiry_notice,'submission_results':submit_errors,'handle_closed':handle_closed,'helpers':helper_records})
        capture_closed=time.monotonic(); put(root/'capture-closed.json',{'at':capture_closed,'stdout_closed':out.closed,'stderr_closed':err.closed})
        report=json.loads((root/'report.json').read_bytes())
        assert not forced and 'forced' not in submit_errors and handle_closed and host_exited is not None and host_exited<=closed_at<=capture_closed<=limit and out.closed and err.closed
        assert exitcode==(0 if 'result' in report else 2) and report['pid']==p.pid and report['cleanup_verified'] and b'W2A_RESULT' in raw and report['forbidden_attempts']==[] and report['authority_sha256']==authority_pin
        if 'open' in report['trace'] and action!='legacy': assert report['trace'].index('lock')<report['trace'].index('open')
        if mode=='duplicate':
            assert sorted(submit_errors)==['published','refused']
            logs=[(root/f'helper-{i}.txt').read_text() for i in range(2)]
            assert sum('Decision submitted' in log for log in logs)==1 and sum('review_unavailable' in log for log in logs)==1
            assert len({a.read(p)[0]['pid'] for p in root.glob('contender-*.json')})==2
        if mode in ('expire','expiry_race'):
            assert challenge and expiry_notice and challenge['deadline']<=expiry_notice<=min(challenge['opened']+34,start+90) and closed_at<=min(challenge['opened']+45,start+90) and not (root/'decision.json').exists() and not (root/'consumed.json').exists()
            notice,_=a.read(root/'expiry-notified.json'); terminal,_=a.read(root/'review-terminal.json')
            assert notice['deadline']==challenge['deadline'] and terminal['outcome']=='expired' and terminal['decision_sha256'] is None
            assert challenge['deadline']<=terminal['at']<=notice['at']<=expiry_notice
        if mode in ('expiry_race','cancel_race'):
            assert late_attempt and submit_errors==['refused'] and not (root/'decision.json').exists()
            assert len(helper_records)==1 and helper_records[0]['exit']==2 and helper_records[0]['handle_closed']
        if mode=='redirect': assert submit_errors==['redirected_path']
        owner=Ownership(Path(f['state']),Path(f['parent']))
        with owner.acquire((Path(f['target']),),profile=f['profile']):
            command_after=inspect(f); put(root/'fixture-after.json',command_after)
            journal_after=journal_inventory(); put(root/'journal-after.json',journal_after)
        if action!='initialize' and report.get('result',{}).get('outcome')!='committed': assert journal_before==journal_after
        if 'reason' in report: assert (root/'audit.jsonl').read_bytes()==b''
        if action=='read': assert command_before==command_after
        put(root/'lock-readback.json',{'reacquired':True,'released':not owner._held})
        assert not owner._held and time.monotonic()<=limit
        return report
    def assert_review(label,f,initial):
        root=OUT/label; c,cr=a.read(root/'challenge.json'); display,_=a.read(root/'display-receipt.json')
        assert display['challenge_sha256']==a.digest(cr) and display['review_sha256']==c['review_sha256']==a.digest(a.encoded(c['review']))
        review=dict(c['review']); policy_hash=review.pop('policy_sha256'); scope=review['scope']
        command,_=a.read(root/'command.json'); assert policy_hash==command['policy_pin']==a.digest(a.encoded(command['policy'])) and scope['actor']==ACTOR and scope['collection_id']==f['collection_id'] and scope['destination']==f['target'] and scope['admin_sha256']==f['pin']
        logical={'sources':[json.loads(s) for _,s in initial['sources']],'records':[json.loads(r) for _,r in initial['records']],'fts':initial['fts']}
        assert scope['data_sha256']==a.digest(a.encoded(logical))
        assert scope['rules']==command['policy'] and scope['policy_version']=='p1'
        assert scope['sources']==[{k:s[k] for k in ('source_id','source_path','revision')} for s in logical['sources']]
        expected_binding='bound:'+a.digest(json.dumps({'actor':ACTOR,'version':'p1','rules':scope['rules'],'collection':f['target'],'collection_id':f['collection_id']},sort_keys=True).encode())
        assert scope['binding']==expected_binding and review['nonce']==c['nonce'] and review['deadline']==c['deadline']
        assert a.encoded(review) in (root/'console.txt').read_bytes().splitlines()
        assert c['opened']<=display['displayed_at']<c['deadline']
        return c,cr,display,review
    def assert_consumed(label,f,initial,outcome='approved'):
        root=OUT/label; c,cr,display,review=assert_review(label,f,initial)
        d,dr=a.read(root/'decision.json'); consumed,_=a.read(root/'consumed.json'); terminal,_=a.read(root/'review-terminal.json')
        assert d['challenge']==c and d['challenge_sha256']==a.digest(cr)==display['challenge_sha256']==consumed['challenge_sha256']==terminal['challenge_sha256']
        assert consumed['outcome']==terminal['outcome']==outcome and consumed['decision_sha256']==terminal['decision_sha256']==a.digest(dr)
        assert ((d['decision']=='approve' and d['answer']==c['nonce']) if outcome=='approved' else (d['decision']=='deny' and d['answer']=='n' or d['decision']=='approve' and d['answer']!=c['nonce']))
        assert c['opened']<=display['displayed_at']<=d['submitted_at']<=consumed['consumed_at']<=terminal['at']<c['deadline']
        return review
    def assert_persistence_fault(label,f,report,initial,expected_fault):
        root=OUT/label; assert report['reason']=='audit_pre_effect_failed'; assert_no_effect(label,report,initial,f)
        c,cr,display,_=assert_review(label,f,initial); decision,dr=a.read(root/'decision.json')
        assert decision['challenge']==c and decision['challenge_sha256']==a.digest(cr) and decision['decision']=='approve' and decision['answer']==c['nonce']
        hit,_=a.read(root/'persistence-fault.json'); target='consumed.json' if expected_fault.startswith('consume') else 'review-terminal.json'; readback=expected_fault.endswith('readback')
        assert report['fault_hits']==[hit] and hit['fault']==expected_fault and hit['file']==target and hit['stage']==('readback' if readback else 'write') and hit['exists']==readback
        assert display['displayed_at']<=decision['submitted_at']<=hit['at']<c['deadline']
        target_path=root/target
        if readback:
            assert hit['sha256']==a.digest(target_path.read_bytes()) and hit['attempt_sha256'] is None
        else:
            assert not target_path.exists() and hit['sha256'] is None and isinstance(hit['attempt_sha256'],str) and len(hit['attempt_sha256'])==64
        if expected_fault.startswith('terminal') or readback:
            consumed,_=a.read(root/'consumed.json')
            assert consumed['outcome']=='approved' and consumed['challenge_sha256']==a.digest(cr) and consumed['decision_sha256']==a.digest(dr) and decision['submitted_at']<=consumed['consumed_at']<=hit['at']
        if expected_fault.startswith('consume'):
            terminal,_=a.read(root/'review-terminal.json'); assert terminal['outcome']=='refused' and terminal['challenge_sha256']==a.digest(cr) and terminal['decision_sha256']==a.digest(dr) and terminal['at']>=hit['at']
        elif readback:
            terminal,_=a.read(target_path); assert terminal['outcome']=='approved' and terminal['challenge_sha256']==a.digest(cr) and terminal['decision_sha256']==a.digest(dr) and terminal['at']<=hit['at']
    def assert_no_effect(label,report,initial,f):
        assert 'binding_write' not in report['trace'] and inspect(f)==initial
        assert (OUT/label/'audit.jsonl').read_bytes()==b''
    def assert_bound(label,f,report,initial,after):
        root=OUT/label; result=report['result']; assert result['outcome']=='committed' and not result['audit_unresolved']
        assert report['trace'].count('binding_write')==1 and not after['pending']
        assert all(initial[k]==after[k] for k in ('sources','records','fts'))
        review=assert_consumed(label,f,initial); scope=review['scope']; oid=result['operation_id']
        metadata={'review_sha256':a.digest(a.encoded(review)),'binding_sha256':scope['binding'][6:]}
        events=[json.loads(line) for line in (root/'audit.jsonl').read_bytes().splitlines()]; assert [e['event_type'] for e in events]==['r2.memory.intent','r2.memory.decision','r2.memory.terminal']
        assert [e['decision'] for e in events]==['prepared','allow','committed']
        assert all(e['idempotency_key']==oid and e['actor_id']==ACTOR and e['target']==f['collection_id'] and e['operation']=='bind_policy' and e['capability']=='memory.write' and e['metadata']==metadata for e in events)
        state=Path(f['state']); receipts=list(state.rglob('*'+oid+'-receipt')); closed=list(state.rglob('*'+oid+'-closed.json'))
        assert len(receipts)==len(closed)==1 and a.read(receipts[0])[0]=={'operation':oid,**metadata,'outcome':'committed'}
        assert a.read(closed[0])[0]['terminal_sha256']==a.digest(a.encoded(events[-1]))
        assert dict(after['metadata'])=={**dict(initial['metadata']),'r2_authority':scope['binding']}
    try:
        for row in value['cases']:
            cid=row['id']; current_case=cid; f=fixture(OUT/(cid+'-fixture'),row['fixture']); before=fixture_assertions(f,row['fixture']); fixture_db_sha=a.digest(Path(f['target']).read_bytes()) if before['exists'] else None; cfg=Path(f['config']); policy=list(POLICY); overrides={}; fault=row['fault']; mode=row['mode']
            put(OUT/(cid+'-fixture-identity.json'),{'fixture':f,'initial':before,'db_sha256':fixture_db_sha})
            print(cid,flush=True)
            def admin_change(**kw):
                raw=json.loads(cfg.read_bytes()); raw.update(kw); cfg.write_bytes(a.encoded(raw)); f['pin']=a.digest(cfg.read_bytes())
            if cid=='S01.15':
                created=run(cid+'-initialize',f,'initialize'); receipt=created['result']; before=inspect(f); meta=dict(before['metadata'])
                assert meta['schema_version']=='3' and meta['r2_authority']=='unbound' and meta['r2_collection_id']==receipt['collection_id'] and not before['pending'] and not before['sources'] and not before['records'] and not before['fts']
                f.update(receipt=receipt,collection_id=receipt['collection_id'],provision_audit=str(OUT/(cid+'-initialize')/'audit.jsonl'))
                assert receipt['destination']==f['target'] and receipt['config_sha256']==f['provision_pin']
                assert receipt['outcome']=='unbound' and receipt['logical_sha256']==a.digest(a.encoded({'sources':[],'records':[],'fts':[]}))
                init_audit=[json.loads(line) for line in Path(f['provision_audit']).read_bytes().splitlines()]
                assert [e['event_type'] for e in init_audit]==['r2.memory.intent','r2.memory.terminal'] and all(e['actor_id']==ACTOR and e['target']==f['target'] and e['idempotency_key']==receipt['operation_id'] for e in init_audit)
                assert init_audit[-1]['decision']=='committed' and init_audit[-1]['metadata']['receipt_sha256']==a.digest(a.encoded(receipt))
                paths=list(Path(f['state']).rglob('*'+receipt['operation_id']+'-provisioning')); assert len(paths)==1 and paths[0].read_bytes()==a.encoded(receipt)
            elif cid=='S01.01': cfg.rename(cfg.with_suffix('.missing'))
            elif cid=='S01.02': cfg.write_bytes(b'{'); f['pin']=a.digest(cfg.read_bytes())
            elif cid=='S01.03': cfg.write_bytes(b'{"version":1,"version":1}'); f['pin']=a.digest(cfg.read_bytes())
            elif cid=='S01.04': raw=json.loads(cfg.read_bytes()); raw['actor']='changed'; cfg.write_bytes(a.encoded(raw))
            elif cid=='S01.05': admin_change(profile='foreign')
            elif cid=='S01.06': overrides['actor']='foreign'
            elif cid=='S01.07': overrides['destination']=str(Path(f['parent'])/'foreign.sqlite3')
            elif cid=='S01.08': overrides['collection_id']='f'*32
            elif cid=='S01.16':
                receipt=dict(f['receipt']); receipt['collection_id']='foreign'; overrides['receipt']=receipt
            elif cid=='S01.18':
                provision=Path(f['provision']); altered=json.loads(provision.read_bytes()); altered['destination']=str(Path(f['parent'])/'other.sqlite3'); provision.write_bytes(a.encoded(altered)); f['provision_pin']=a.digest(provision.read_bytes())
                overrides['receipt']=f['receipt']
            elif cid=='S01.17':
                # Exact original receipt, now presented for a distinct restored-state identity.
                overrides['receipt']=f['receipt']
            elif cid=='S01.19':
                from project_maya.memory.r2_snapshot_owner import AdmissionJournal
                owner=Ownership(Path(f['state']),Path(f['parent'])); target=Path(f['target'])
                with owner.acquire((target,),profile=f['profile']): incomplete=AdmissionJournal(owner,target,profile=f['profile'],require_supervisor=False).begin(ACTOR,f['pin'])
            elif cid in ('S02.02','S02.05'):
                raw=json.loads(cfg.read_bytes()); rules=raw['rules']; rules[0]['target']='*' if cid=='S02.02' else rules[0]['target']
                if cid=='S02.05': rules.insert(0,{**rules[0],'decision':'deny'})
                admin_change(rules=rules)
            elif cid=='S02.03': policy.append({**policy[0],'capability':'memory.write','operation':'bind_policy','target':f['collection_id']})
            elif cid=='S02.04': policy.append({**policy[1],'target':'*'})
            elif cid=='S02.06': policy.append({'bad':'rule'})
            action=row['action']; stale_nonce=None
            if cid=='S03.05':
                first=run(cid+'-first',f,'bind',mode='deny'); assert first.get('reason')=='operator_denied'
                assert_no_effect(cid+'-first',first,before,f); assert_consumed(cid+'-first',f,before,'denied')
                old_challenge=a.read(OUT/(cid+'-first')/'challenge.json')[0]; stale_nonce=old_challenge['nonce']
            if cid in ('S03.10','S03.11'):
                first=run(cid+'-first',f,'bind',mode='approve' if cid=='S03.10' else 'expire')
                assert first.get('result',{}).get('outcome')=='committed' if cid=='S03.10' else first.get('reason')=='approval_expired'
                mode=None if cid=='S03.10' else 'human'
                if cid=='S03.10':
                    assert_bound(cid+'-first',f,first,before,inspect(f))
                    path=OUT/(cid+'-first')/'challenge.json'; c,_=a.read(path); overrides.update(replay_path=str(path),replay_nonce=c['nonce']); action='replay'
                    replay_before=inspect(f); replay_hashes={n:a.digest((path.parent/n).read_bytes()) for n in ('challenge.json','decision.json','consumed.json','review-terminal.json')}
                else:
                    assert_no_effect(cid+'-first',first,before,f); assert_review(cid+'-first',f,before)
                    assert not (OUT/(cid+'-first')/'decision.json').exists() and not (OUT/(cid+'-first')/'consumed.json').exists()
            report=run(cid,f,action,policy=policy,mode=mode,fault=fault,overrides=overrides,stale_nonce=stale_nonce); after=inspect(f)
            put(OUT/(cid+'-readback.json'),{'before':before,'after':after,'report':report})
            # An incomplete assertion is not qualified by merely running a command.
            reason=report.get('reason',report.get('result',{}).get('outcome'))
            if cid=='S01.15' and 'config' in report.get('result',{}): reason='enrolled'
            if cid=='A03d': assert reason=='cancelled' and mode=='redirect'
            else: assert reason==row['reason'],(cid,reason,row['reason'])
            if row['reason']!='committed': assert 'binding_write' not in report['trace']
            if cid.startswith(('S01.','S02.')) and cid not in ('S01.15','S02.07'):
                assert 'protected_read' not in report['trace']
            if cid not in ('S03.07','S03.10','S03.11') and row['reason']!='committed':
                assert before['metadata']==after['metadata'] and before['sources']==after['sources'] and before['records']==after['records'] and before['fts']==after['fts']
            if row['reason']=='committed':
                assert_bound(cid,f,report,before,after)
                if cid in ('S03.01','S03.11'):
                    reread=run(cid+'-read',f,'read'); assert reread['result']['status']=='ready' and [r['id'] for r in reread['result']['records']]==[IDS['acme.txt']]
            if cid=='S01.15':
                result=report['result']; assert result['config']['collection_id']==f['collection_id'] and result['pin']==a.digest(a.encoded(result['config']))
                rules=result['config']['rules']; assert len(rules)==1 and (rules[0]['actor_id'],rules[0]['target'],rules[0]['capability'],rules[0]['operation'],rules[0]['decision'])==(ACTOR,f['collection_id'],'memory.write','bind_policy','allow')
                config=Path(f['root'])/'admin.json'; config.write_bytes(a.encoded(result['config'])); f.update(config=str(config),pin=result['pin'])
                refused=run(cid+'-read',f,'read'); assert refused['reason']=='collection_not_ready' and 'protected_read' not in refused['trace']; assert_no_effect(cid+'-read',refused,before,f)
            if cid in ('S03.06','S03.07','S03.08','S03.09'):
                assert_consumed(cid,f,before)
                assert a.read(OUT/cid/'consumed.json')[0]['outcome']=='approved' and dict(after['metadata'])['r2_authority']=='unbound'
                assert a.read(OUT/cid/'review-terminal.json')[0]['outcome']=='approved'
                barrier,_=a.read(OUT/cid/'scope-fault-barrier.json'); assert barrier['fault']==fault and barrier['consumed_sha256']==a.digest((OUT/cid/'consumed.json').read_bytes())
                consumed,_=a.read(OUT/cid/'consumed.json'); terminal,_=a.read(OUT/cid/'review-terminal.json'); assert consumed['consumed_at']<=terminal['at']<=barrier['at']
                if cid=='S03.06': assert json.loads(cfg.read_bytes())['actor']=='foreign' and a.digest(cfg.read_bytes())!=f['pin']
                if cid=='S03.08':
                    changed=json.loads((OUT/cid/'policy.json').read_bytes()); expected=[dict(r) for r in POLICY]; expected[1]['decision']='deny'; assert changed==expected
            if cid=='S03.07':
                assert before['records']==after['records'] and before['fts']==after['fts'] and before['metadata']==after['metadata']
                assert len(before['sources'])==len(after['sources'])
                for (_,old),(_,new) in zip(before['sources'],after['sources']):
                    expected=json.loads(old); expected['retention']='fixture_changed'; assert json.loads(new)==expected
            if cid=='S03.10':
                assert replay_before==after and dict(after['metadata'])['r2_authority'].startswith('bound:')
                assert all(a.digest((path.parent/n).read_bytes())==h for n,h in replay_hashes.items())
            if cid=='S03.11':
                old,_=a.read(OUT/(cid+'-first')/'challenge.json'); new,_=a.read(OUT/cid/'challenge.json'); assert old['nonce']!=new['nonce'] and old['challenge_id']!=new['challenge_id'] and not (OUT/(cid+'-first')/'consumed.json').exists()
                assert a.read(OUT/(cid+'-first')/'review-terminal.json')[0]['outcome']=='expired'
            if cid=='S02.07':
                assert_review(cid,f,before); assert not (OUT/cid/'decision.json').exists() and not (OUT/cid/'consumed.json').exists()
            if cid in ('S03.02','S03.05'):
                assert_consumed(cid,f,before,'denied')
                if cid=='S03.05':
                    new,_=a.read(OUT/cid/'challenge.json'); decision,_=a.read(OUT/cid/'decision.json')
                    assert new['challenge_id']!=old_challenge['challenge_id'] and new['nonce']!=stale_nonce and decision['answer']==stale_nonce
            if cid in ('S01.16','S01.17','S01.18','S01.19'): assert 'result' not in report
            if cid=='S01.19':
                owner=Ownership(Path(f['state']),Path(f['parent']))
                with owner.acquire((Path(f['target']),),profile=f['profile']):
                    phases=AdmissionJournal(owner,Path(f['target']),profile=f['profile'],require_supervisor=False)._records()[incomplete.operation_id]
                    assert set(phases)=={'started'} and phases['started']['identity']==vars(incomplete)
            if cid in ('A06a','A06b'):
                assert_persistence_fault(cid,f,report,before,fault)
                companion=fixture(OUT/(cid+'-readback-fixture'),'populated'); initial=inspect(companion)
                readback_fault='consume_readback' if cid=='A06a' else 'terminal_readback'
                second=run(cid+'-readback',companion,'bind',mode='approve',fault=readback_fault)
                assert_persistence_fault(cid+'-readback',companion,second,initial,readback_fault)
                record='consumed.json' if cid=='A06a' else 'review-terminal.json'
                assert not (OUT/cid/record).exists() and (OUT/(cid+'-readback')/record).is_file()
                for label in (cid,cid+'-readback'):
                    root=OUT/label; files={p.name:a.digest(p.read_bytes()) for p in root.glob('*.json')}; c,_=a.read(root/'challenge.json')
                    try: a.submit(root/'challenge.json',c['nonce'],run_root=OUT)
                    except ValueError as exc: assert str(exc)=='review_unavailable'
                    else: raise AssertionError('fault_replay_accepted')
                    assert files=={p.name:a.digest(p.read_bytes()) for p in root.glob('*.json')}
            if cid in ('A05a','A05b'):
                assert (OUT/cid/'terminal-lock-held.json').is_file() and (OUT/cid/'late-helper-ready.json').is_file()
                assert 'review_unavailable' in (OUT/cid/'late-helper.txt').read_text()
                held,_=a.read(OUT/cid/'terminal-lock-held.json'); ready,_=a.read(OUT/cid/'late-helper-ready.json'); terminal,tr=a.read(OUT/cid/'review-terminal.json'); published,_=a.read(OUT/cid/'terminal-published.json')
                assert terminal['at']<=held['at']<=ready['at']<=published['at'] and published['sha256']==a.digest(tr)
            if row['reason']!='committed' and cid not in ('S03.10',):
                assert dict(after['metadata']).get('r2_authority')==dict(before['metadata']).get('r2_authority')
            if cid in ('S03.02','S03.04','S03.05','A03a','A03b','A03c','A04'):
                term,_=a.read(OUT/cid/'review-terminal.json'); assert term['outcome']==('denied' if cid in ('S03.02','S03.05') else 'refused')
                if cid in ('S03.04','A04'): assert not (OUT/cid/'display-receipt.json').exists()
            if cid in ('S03.03','S02.07','A05a','A05b','A03d'):
                terminal,_=a.read(OUT/cid/'review-terminal.json'); c,cr,_,_=assert_review(cid,f,before)
                assert terminal['outcome']==('expired' if cid in ('S03.03','A05a') else 'cancelled') and terminal['challenge_sha256']==a.digest(cr) and terminal['decision_sha256'] is None
                assert not (OUT/cid/'decision.json').exists() and not (OUT/cid/'consumed.json').exists()
            if row['reason']!='committed' and cid not in ('S03.06','S03.07','S03.08','S03.09','A06a','A06b'):
                consume=OUT/cid/'consumed.json'; assert not consume.exists() or a.read(consume)[0]['outcome']!='approved'
            if cid.startswith(('S01.','S02.')) and cid not in ('S01.15','S02.07'): assert not (OUT/cid/'challenge.json').exists()
            if cid not in ('S01.15','S03.10') and row['reason']!='committed': assert before['pending']==after['pending']
            if cid in ('S01.09','S01.10'):
                assert a.digest(Path(f['target']).read_bytes())==fixture_db_sha
            evidence={str(p.relative_to(OUT)):a.digest(p.read_bytes()) for entry in OUT.iterdir() if (entry.name==cid or entry.name.startswith(cid+'-')) and not (getattr(entry.lstat(),'st_file_attributes',0)&1024) for p in ([entry] if entry.is_file() else sorted(entry.rglob('*'))) if p.is_file() and not p.is_symlink() and not (getattr(p.lstat(),'st_file_attributes',0)&1024)}
            put(OUT/(cid+'-acceptance.json'),{'id':cid,'reason':reason,'evidence':evidence,'passed':True})
            passed.append(cid); print(cid,'PASS',flush=True)
        current_case=None
        complete=True
    except BaseException as exc:
        failure={'case':current_case,'error':type(exc).__name__,'detail':str(exc)}; raise
    finally:
        try:
            integrity_verified=r1_history()==history and all(a.digest(Path(p).read_bytes())==h for p,h in sources.items()) and a.digest(SOURCE_FREEZE.read_bytes())==freeze_sha
        except Exception as exc:
            integrity_verified=False
            if failure is None: failure={'case':None,'error':type(exc).__name__,'detail':str(exc)}
        if not integrity_verified and failure is None: failure={'case':None,'error':'IntegrityFailure','detail':'final source or R1 history differs'}
        complete=complete and integrity_verified
        put(OUT/'results.json',{'complete':complete,'integrity_verified':integrity_verified,'passed':passed if integrity_verified else [],'observed_passes':passed,'not_passed':[r['id'] for r in value['cases'] if not integrity_verified or r['id'] not in passed],'failure':failure})
        if not integrity_verified: raise RuntimeError('final_integrity_failed')


if __name__=='__main__': raise SystemExit(main())
