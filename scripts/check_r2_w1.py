"""Execute the frozen W01-W12 gate once, retaining partial evidence on failure."""
from r2_w1_workflow import *
from project_maya.memory.r2_host import _rules
import re
import msvcrt
from uuid import uuid4

OUT=ROOT/'.codex-build/r2-w1-ordinary-4'
PINS={}


def lock_available(path):
    # Probe the same existing byte-range lock without opening the business DB.
    with path.open('r+b') as stream:
        try: msvcrt.locking(stream.fileno(),msvcrt.LK_NBLCK,1)
        except OSError: return False
        msvcrt.locking(stream.fileno(),msvcrt.LK_UNLCK,1)
        return True


def command(label, profile, config, action, *, console=None, expected=0, **extra):
    root=OUT/label; root.mkdir()
    pin=PINS[config]; assert digest(config.read_bytes())==pin
    write(root/'command.json',dict(profile_root=str(profile),config=str(config),action=action,**extra))
    args=[str(PY),'-I','-B',str(ROOT/'scripts/r2_w1_workflow.py'),str(root),pin]
    started=time.monotonic(); prompt_at=None; review_open=None; notification_at=None; input_count=0; pending_lock=None
    exitcode=None; exited_at=None; closed_at=None; console_closed=False
    if console is None:
        with (root/'stdout.txt').open('wb') as stdout,(root/'stderr.txt').open('wb') as stderr:
            p=subprocess.Popen(args,stdout=stdout,stderr=stderr,stdin=subprocess.DEVNULL)
            try: exitcode=p.wait(timeout=90)
            except BaseException: p.kill(); p.wait(timeout=10); raise
    else:
        from r2_console_adapter import run_console
        def pending_probe():
            cfg=json.loads(config.read_bytes()); lock=profile/'state/ownership'/('profile-'+digest(cfg['profile'].encode())+'.owner')
            return not lock_available(lock)
        observation=run_console(args,root,console,deadline=started+90,on_notification=pending_probe if console=='timeout' else None)
        review_open=observation['review_open']; prompt_at=observation['prompt_observed']; notification_at=observation['notification_observed']
        input_count=observation['input_count']; pending_lock=observation['pending_lock_refused']; exitcode=observation['exit']
        exited_at=observation['host_exit_observed']; closed_at=observation['console_closed_at']; console_closed=observation['console_closed']
        assert console_closed, ('console_cleanup_unverified',observation)
        assert prompt_at is not None, 'console_prompt_missing'
    report=json.loads((root/'report.json').read_bytes())
    elapsed=time.monotonic()-started
    write(root/'exit.json',{'exit':exitcode,'elapsed':elapsed,'console_automation':console,'prompt_to_exit':exited_at-prompt_at if console else None,'prompt_to_close':closed_at-prompt_at if console else None})
    assert exitcode==expected, (label,exitcode,report)
    assert report['cleanup_verified'] and elapsed<=90
    trace=report['trace']; opens=[i for i,x in enumerate(trace) if x[0]=='open']; closes=[i for i,x in enumerate(trace) if x[0]=='close']
    if opens: assert len(closes)>=len(opens) and any(x[0]=='lock' for x in trace[:opens[0]]) and min(closes)>min(opens)
    if console=='timeout':
        t=report['timing']; deadline=report['result']['approval_deadline']; effect=report['effects']
        assert review_open is not None and abs(review_open-t['review_open'])<.00001 and deadline==t['review_open']+30
        assert input_count==0 and t['review_open']<=t['prompt']<=prompt_at<=deadline
        assert deadline<=t['expiry_observed']<=t['expiry_notified']<=notification_at<=min(review_open+34,started+90), 'notification_bound'
        assert effect['expiry_authority_invalid'] and effect['pending_admission_refusal']=='turn_unavailable' and pending_lock
        assert t['review_return']>=deadline and t['review_return']<=deadline+.25
        assert console_closed and closed_at<=min(review_open+45,started+90), 'cleanup_bound'
        assert t['child_exit']<=t['terminal']<=t['review_threads_closed']<=t['servers_closed']<=t['ports_verified']<=t['database_closed']<=t['lock_release_verified']<=t['owner_closed']<=exited_at<=closed_at
        cfg=json.loads(config.read_bytes()); lock=profile/'state/ownership'/('profile-'+digest(cfg['profile'].encode())+'.owner')
        assert lock_available(lock)
    return report


def fixture(name):
    profile=OUT/name; profile.mkdir(); (profile/'state/ownership').mkdir(parents=True); (profile/'collections').mkdir(); (profile/'documents').mkdir()
    for n,raw in CORPUS.items(): (profile/'documents'/n).write_bytes(raw)
    target=profile/'collections/business.sqlite3'
    config=profile/'provision.json'
    write(config,dict(profile=name,actor=ACTOR,destination=str(target),operation='initialize',rules=_rules(PolicyAuthorizationGateway((PolicyRule('memory.write',str(target),'initialize',ACTOR),))),state_root=str(profile/'state'),allowed_parent=str(profile/'collections')))
    PINS[config]=digest(config.read_bytes())
    return profile,config


def enroll(label,profile,config,receipt,provision_label):
    result=command(label,profile,config,'enroll',receipt=receipt,provision_audit=str(OUT/provision_label/'audit.jsonl'))['result']
    enrolled=profile/'enrolled.json'; write(enrolled,result['config']); assert digest(enrolled.read_bytes())==result['pin']; PINS[enrolled]=result['pin']; return enrolled


def joined(label,oid,kinds):
    events=[r for r in records(OUT/label/'audit.jsonl') if r['idempotency_key']==oid]
    assert [r['event_type'] for r in events]==kinds and all(r['actor_id']==ACTOR for r in events)
    return events


def r1_history():
    base=ROOT/'.codex-build'; binding=base/'maya-r1-l6-default-off-1/binding.json'
    assert digest(binding.read_bytes())=='e4b59b8146f63e2200999af8c2c66dfa7cd8d6979fe67cee3b8029aed0027e6c'
    scope=json.loads(binding.read_bytes())['scope']
    paths=[Path(v) for k,v in scope.items() if k.endswith('_state')]+[base/'maya-r1-l6-default-off-1-state']
    assert len(set(paths))==9
    inventory={}; count=0
    for path in paths:
        ledger=path/'campaign.sqlite3'
        with closing(sqlite3.connect(ledger.as_uri()+'?mode=ro&immutable=1',uri=True)) as db: n=db.execute('select count(*) from reservations').fetchone()[0]
        count+=n; assert n in (0,1) and not any(path.glob('*approval.json')) and not any(p.is_file() for p in (path/'secrets').rglob('*'))
        inventory[str(path)]={'sha256':digest(ledger.read_bytes()),'reservations':n}
    assert count==8
    return inventory


def main(*, output=None, run_command=None, revision=4, extra_sources=()):
    global OUT, command
    if output is not None: OUT=output
    if run_command is not None: command=run_command
    OUT.mkdir(); passed=[]
    manifest=json.loads((PACKAGE/'manifest.json').read_bytes())['files']
    pins={n:h for n,h in manifest.items() if n in ('python/python.exe',*(f'python/Lib/site-packages/{n}' for n in ('run_agent.py','agent/memory_provider.py','agent/memory_manager.py','agent/turn_context.py','agent/conversation_loop.py')))}
    sources=[ROOT/'scripts/check_r2_w1.py',ROOT/'scripts/r2_console_adapter.py',ROOT/'scripts/r2_w1_workflow.py',ROOT/'scripts/r2_snapshot_probe.py',*sorted((ROOT/'src/project_maya').rglob('*.py')),ROOT/'src/project_maya/r1_system_instruction.txt']
    sources.extend(extra_sources)
    freeze={'cases':[f'W{i:02}' for i in range(1,13)],'revision':revision,'w09_limits':{'approval':30,'notification':34,'cleanup':45,'overall':90},'sources':{str(p):digest(p.read_bytes()) for p in sources},'runtime':pins,'corpus':{n:digest(raw) for n,raw in CORPUS.items()},'expected_positive':['W06','W07']}
    if revision==6: freeze['run_id']=uuid4().hex
    freeze['r1_history']=r1_history(); write(OUT/'freeze.json',freeze)
    assert len(pins)==6 and all(digest((PACKAGE/n).read_bytes())==h for n,h in pins.items())
    def accept(case):
        passed.append(case); write(OUT/(case+'-passed.json'),{'case':case,'passed':True}); print(case,'PASS',flush=True)
    try:
        profile,config=fixture('positive'); receipt=command('W01',profile,config,'initialize')['result']
        assert receipt['outcome']=='unbound' and receipt['config_sha256']==PINS[config]
        before=command('W01-inspect',profile,config,'inspect')['result']; assert before['schema']=='3' and before['authority']=='unbound' and before['collection_id']==receipt['collection_id'] and not before['pending'] and not before['logical']['records']
        events=joined('W01',receipt['operation_id'],['r2.memory.intent','r2.memory.terminal']); assert events[-1]['metadata']['receipt_sha256']==digest(encoded(receipt)) and digest(encoded(before['logical']))==receipt['logical_sha256']; accept('W01')
        inert=profile/'inert.json'; cfg=json.loads(config.read_bytes()); cfg.pop('operation'); cfg.update(version=1,collection_id=receipt['collection_id'],rules=[]); write(inert,cfg)
        PINS[inert]=digest(inert.read_bytes())
        refusal=command('W02',profile,inert,'read',expected=2); assert refusal['reason']=='collection_not_ready' and not any(x[0]=='protected_query' for x in refusal['trace']); accept('W02')
        enrolled=enroll('W03-enroll',profile,config,receipt,'W01')
        bound=command('W03',profile,enrolled,'bind',console='approve')['result']; assert bound['outcome']=='committed' and not bound['audit_unresolved']
        ev=joined('W03',bound['operation_id'],['r2.memory.intent','r2.memory.decision','r2.memory.terminal']); assert [r['decision'] for r in ev]==['prepared','allow','committed'] and len({r['metadata']['review_sha256'] for r in ev})==1
        bound_state=command('W03-inspect',profile,enrolled,'inspect')['result']; assert bound_state['authority']=='bound:'+ev[-1]['metadata']['binding_sha256'] and not bound_state['pending'] and bound_state['logical']==before['logical']
        transcript=(OUT/'W03/console.txt').read_text(encoding='utf-8'); stale=re.search(r'Type ([0-9a-f]{8}) to approve',transcript)[1]; assert all(k in transcript for k in ('collection_id','destination','actor','rules','binding'))
        accept('W03')
        negative,negcfg=fixture('negative'); negreceipt=command('W04-initialize',negative,negcfg,'initialize')['result']; negenroll=enroll('W04-enroll',negative,negcfg,negreceipt,'W04-initialize')
        negbefore=command('W04-before',negative,negenroll,'inspect')['result']
        stale_result=command('W04-stale',negative,negenroll,'bind',console='stale:'+stale,expected=2); assert stale_result['reason']=='operator_denied' and not any(x[0]=='binding_write' for x in stale_result['trace'])
        denied=command('W04',negative,negenroll,'bind',console='deny',expected=2); assert denied['reason']=='operator_denied' and not any(x[0]=='binding_write' for x in denied['trace'])
        assert command('W04-inspect',negative,negenroll,'inspect')['result']==negbefore; accept('W04')
        for i,name in enumerate(CORPUS):
            result=command(f'W05-{i}',profile,enrolled,'import',name=name)['result']; assert result['outcome']=='committed' and not result['audit_unresolved']
            ev=joined(f'W05-{i}',result['operation_id'],['r2.memory.intent','r2.memory.terminal']); assert [r['decision'] for r in ev]==['prepared','committed']
        baseline=command('W05-inspect',profile,enrolled,'inspect')['result']; assert not baseline['pending'] and len(baseline['logical']['records'])==2
        for name,raw in CORPUS.items():
            src=next(s for s in baseline['logical']['sources'] if s['source_path']==name); rec=next(r for r in baseline['logical']['records'] if r['source_path']==name)
            assert src['original_sha256']==rec['source_hash']==digest(raw) and src['revision']==rec['revision']==1 and rec['id']==IDS[name] and rec['content']==raw.decode() and rec['start']==0 and rec['end']==len(raw)
        accept('W05')
        turns={}
        for case,mode in [('W06','approve'),('W07','approve'),('W08','deny'),('W09','timeout'),('W10',None),('W11','approve')]:
            host_report=command(case,profile,enrolled,'ask',case=case,console=mode,**({'old':turns['W06']['snapshot']} if case=='W10' else {})); report=host_report['result']; turns[case]=report; report['host_pid']=host_report['pid']
            positive=case in ('W06','W07'); expected=int(positive); result=report['result']
            assert report['child_exit']==0 and report['listeners_closed'] and report['canary_absent']
            assert report['natural_exit'] and report['review_threads_closed'] and all(x[1]=='MainThread' for x in host_report['trace'] if x[0]=='protected_query')
            assert report['native']['calls']==1 and report['native']['initialized'] and report['native']['names']==['maya_pilot_read']
            assert report['native']['tools']==report['native']['retries']==0 and report['native']['budget']==1 and report['native']['builtin'] is False
            assert Path(report['native']['origin']).resolve()==PACKAGE/'python/Lib/site-packages/run_agent.py'
            assert len(report['receipts'])==len(report['reservations'])==result['dispatches']==expected and result['delivery_committed']==positive
            assert report['reviews']==int(case!='W10') and report['native_requests']==1
            assert sum(e['event_type']=='pilot.terminal_outcome' for e in report['events'])==1
            terminal=report['events'][-1]; assert terminal['decision']==result['outcome'] and terminal['metadata']['turn']==report['turn'] and terminal['metadata']['session']==report['session'] and terminal['metadata']['dispatches']==str(expected)
            assert report['native']['runtime']['reviewed_commit']=='b13e2fd6948a59eeb59fe618914147d97a2ee90a'
            assert all(e['metadata']['body_sha256']==report['wire_sha256'] and e['metadata']['campaign']==report['campaign'] for e in report['events']) or case=='W10'
            for payload,h in zip(report['review_payloads'],report['review_sha256']): assert digest(encoded(payload))==h==report['wire_sha256'] and CANARY.encode() not in encoded(payload) and IDS['denied.txt'].encode() not in encoded(payload)
            if positive:
                assert result['outcome']=='completed' and json.loads(result['answer'])==ANSWER and report['receipts'][0]['valid']
                assert report['receipts'][0]['sha256']==report['wire_sha256']==report['reservations'][0][1]
                assert report['native']['returned_sha256']==report['context_sha256']
                assert host_report['effects']['reservation_readback']==report['reservations'] and report['reservations'][0][0]==report['turn']
                assert [e['event_type'] for e in report['events']]==['pilot.model_request_validated','pilot.policy_decision','pilot.operator_decision','pilot.dispatch_intent','pilot.dispatch_outcome','pilot.response_delivery','pilot.terminal_outcome']
            else:
                assert result['answer'] is None and result['reason']=={'W08':'operator_denied','W09':'approval_expired','W10':'memory_context_mismatch','W11':'audit_pre_effect_failed'}[case]
            if case=='W07':
                assert all(report[k]!=turns['W06'][k] for k in ('session','turn','campaign','nonce')) and report['context_sha256']==turns['W06']['context_sha256']
                assert report['host_pid']!=turns['W06']['host_pid'] and report['proof_sha256']!=turns['W06']['proof_sha256']
            if case=='W11': assert host_report['effects']['intent_readback_fault'] and 'reservation_readback' not in host_report['effects']
            accept(case)
        final=command('W12',profile,enrolled,'inspect')['result']; assert final==baseline
        assert sum(len(t['receipts']) for t in turns.values())==sum(len(t['reservations']) for t in turns.values())==2
        for case,t in turns.items():
            with closing(sqlite3.connect((OUT/case/'campaign.sqlite3').as_uri()+'?mode=ro&immutable=1',uri=True)) as db:
                assert [list(r) for r in db.execute('select turn,wire_hash from reservations')]==t['reservations']
            assert [e for e in records(OUT/case/'audit.jsonl') if e['idempotency_key']==t['turn']]==t['events']
            assert json.loads((OUT/case/'effects.json').read_bytes())['receipts']==t['receipts']
            assert all(CANARY.encode() not in encoded(x) for x in t['review_payloads'])
        assert all((profile/'documents'/n).read_bytes()==raw for n,raw in CORPUS.items())
        assert r1_history()==freeze['r1_history']
        assert all(digest(Path(n).read_bytes())==h for n,h in freeze['sources'].items()) and all(digest((PACKAGE/n).read_bytes())==h for n,h in pins.items())
        if revision in (5,6):
            write(OUT/'reconciliation.json',{'receipts':sum(len(t['receipts']) for t in turns.values()),'reservations':sum(len(t['reservations']) for t in turns.values()),'business_unchanged':True,'r1_history_unchanged':True,'terminal_events_joined':True,'sources_unchanged':True})
        accept('W12')
    finally:
        write(OUT/'results.json',{'passed':passed,'not_passed':[c for c in freeze['cases'] if c not in passed]})


if __name__=='__main__': main()
