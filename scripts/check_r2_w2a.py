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
OUT=ROOT/'.codex-build/r2-w2a-authority-1'
PY=ROOT/'.codex-build/maya-r1-l6-default-off-1-checks/extracted/Maya-R1-L6-Default-Off-1/python/python.exe'


def mapping():
    value=json.loads(MATRIX.read_bytes())
    ids=[row['id'] for row in value['cases']]
    expected=[f'S01.{i:02}' for i in range(1,20)]+[f'S02.{i:02}' for i in range(1,8)]+[f'S03.{i:02}' for i in range(1,12)]+['A01','A02','A03a','A03b','A03c','A03d','A04','A05a','A05b','A06a','A06b']
    if ids!=expected: raise ValueError('mapping_inventory')
    return value


def main():
    value=mapping()
    if sys.argv[1:]==['--inventory']:
        print(json.dumps({'count':len(value['cases']),'unmapped':[r['id'] for r in value['cases'] if not r['executable']]})); return 0
    if sys.argv[1:]!=['--execute-reviewed']: raise SystemExit('Execution requires separate W2-A approval')
    if value['status']!='approved for execution': raise SystemExit('W2-A source review required')
    if any(not r['executable'] for r in value['cases']): raise SystemExit('W2-A incomplete mapping')
    execute(value)


def execute(value):
    from r2_w2a_authority import fixture,fixture_assertions,inspect,put,POLICY,ACTOR,IDS
    import r2_w1_approval_file as a
    from r2_w1_manual_input import release_process_handle
    from check_r2_w1 import r1_history
    OUT.mkdir(); run_id=uuid4().hex; passed=[]
    history=r1_history()
    sources={str(p):a.digest(p.read_bytes()) for p in [*sorted((ROOT/'src/project_maya').rglob('*.py')),*(ROOT/'scripts'/n for n in ('check_r2_w2a.py','r2_w2a_authority.py','r2_w2a_submit.py','r2_w1_approval_file.py','r2_w1_manual_input.py','check_r2_w1.py')),MATRIX]}
    interactive=[r['id'] for r in value['cases'] if r['action']=='bind']+['S03.05-first','S03.10-first','S03.11-first','S02.07-review','S03.11-second','A06a-readback','A06b-readback']
    put(OUT/'freeze.json',{'revision':'W2-A','run_id':run_id,'interactive':interactive,'sources':sources,'r1_history':history,'cases':value['cases']})
    def run(label,f,action,*,policy=None,mode=None,fault=None,overrides=None,stale_nonce=None):
        root=OUT/label; root.mkdir(); policy=POLICY if policy is None else policy
        policy_path=root/'policy.json'; put(policy_path,policy)
        req={'fixture':f,'action':action,'policy':policy,'policy_path':str(policy_path),'policy_pin':a.digest(policy_path.read_bytes()),'approval_file':mode is not None,'run_id':run_id,'label':label,'config':f['config'],'config_pin':f['pin'],'fault':fault,**(overrides or {})}
        put(root/'command.json',req)
        put(root/'fixture-before.json',inspect(f))
        start=time.monotonic(); limit=start+90; handled=False; count=0; observed=None; submit_errors=[]; helpers=[]; exitcode=None; expiry_notice=None; challenge=None; late_attempt=False
        with (root/'console.txt').open('xb') as out,(root/'stderr.txt').open('xb') as err:
            p=subprocess.Popen([str(PY),'-I','-B',str(ROOT/'scripts/r2_w2a_authority.py'),str(root),f['pin'],req['policy_pin']],stdin=subprocess.DEVNULL,stdout=out,stderr=err)
            try:
                while p.poll() is None:
                    raw=(root/'console.txt').read_bytes(); print(raw[count:].decode('utf-8'),end='',flush=True); count=len(raw)
                    if expiry_notice is None and b'Approval expired.' in raw: expiry_notice=time.monotonic()
                    path=root/'challenge.json'
                    if mode and not handled and path.exists():
                        handled=True; _,c,cr=a.current(path,OUT); challenge=c
                        observed=time.monotonic()
                        if mode=='early':
                            a.publish(root/'decision.json',{'schema':1,'challenge':c,'challenge_sha256':a.digest(cr),'decision':'approve','answer':c['nonce'],'submitted_at':observed})
                        else:
                            a.display_receipt(root,c,cr,observed)
                            if mode=='human': print(f"Submit-W2ADecision '{path}' '{c['nonce']}'",flush=True)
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
                    if time.monotonic()>=limit: raise TimeoutError('command_deadline')
                    time.sleep(.02)
                exitcode=p.returncode
                raw=(root/'console.txt').read_bytes(); print(raw[count:].decode(),end='',flush=True)
            finally:
                if p.poll() is None: p.kill(); p.wait(timeout=10)
                for helper in helpers:
                    if helper.poll() is None:
                        try: helper.wait(timeout=2)
                        except subprocess.TimeoutExpired: helper.kill(); helper.wait(timeout=5); submit_errors.append('forced')
                    submit_errors.append('published' if helper.returncode==0 else 'refused'); release_process_handle(helper)
                release_process_handle(p)
        report=json.loads((root/'report.json').read_bytes()); put(root/'runner.json',{'exit':exitcode,'elapsed':time.monotonic()-start,'displayed':observed,'notification':expiry_notice,'submission_results':submit_errors,'handle_closed':True})
        assert exitcode in (0,2) and time.monotonic()-start<=90 and report['pid']==p.pid and report['cleanup_verified']
        if 'open' in report['trace'] and action!='legacy': assert report['trace'].index('lock')<report['trace'].index('open')
        if mode=='duplicate': assert sorted(submit_errors)==['published','refused']
        if mode in ('expire','expiry_race'):
            if expiry_notice is None and b'Approval expired.' in raw: expiry_notice=time.monotonic()
            assert challenge and expiry_notice and challenge['deadline']<=expiry_notice<=challenge['opened']+34 and time.monotonic()<=challenge['opened']+45 and not (root/'decision.json').exists()
        if mode in ('expiry_race','cancel_race'):
            assert late_attempt and submit_errors==['refused'] and not (root/'decision.json').exists()
        if mode=='redirect': assert submit_errors==['redirected_path']
        put(root/'fixture-after.json',inspect(f))
        return report
    try:
        for row in value['cases']:
            cid=row['id']; f=fixture(OUT/(cid+'-fixture'),row['fixture']); before=fixture_assertions(f,row['fixture']); fixture_db_sha=a.digest(Path(f['target']).read_bytes()); cfg=Path(f['config']); policy=list(POLICY); overrides={}; fault=None; mode=None
            print(cid,flush=True)
            def admin_change(**kw):
                raw=json.loads(cfg.read_bytes()); raw.update(kw); cfg.write_bytes(a.encoded(raw)); f['pin']=a.digest(cfg.read_bytes())
            if cid=='S01.01': cfg.rename(cfg.with_suffix('.missing'))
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
                from project_maya.memory.r2_snapshot_owner import Ownership,AdmissionJournal
                owner=Ownership(Path(f['state']),Path(f['parent'])); target=Path(f['target'])
                with owner.acquire((target,),profile=f['profile']): AdmissionJournal(owner,target,profile=f['profile'],require_supervisor=False).begin(ACTOR,f['pin'])
            elif cid in ('S02.02','S02.05'):
                raw=json.loads(cfg.read_bytes()); rules=raw['rules']; rules[0]['target']='*' if cid=='S02.02' else rules[0]['target']
                if cid=='S02.05': rules.insert(0,{**rules[0],'decision':'deny'})
                admin_change(rules=rules)
            elif cid=='S02.03': policy.append({**policy[0],'capability':'memory.write','operation':'bind_policy','target':f['collection_id']})
            elif cid=='S02.04': policy.append({**policy[1],'target':'*'})
            elif cid=='S02.06': policy.append({'bad':'rule'})
            else:
                mode={'S02.07':'cancel','S03.01':'human','S03.02':'deny','S03.03':'expire','S03.04':'early','S03.05':'stale','S03.06':'approve','S03.07':'approve','S03.08':'approve','S03.09':'approve','A01':'approve','A02':'duplicate','A03a':'foreign_run','A03b':'foreign_command','A03c':'foreign_target','A03d':'redirect','A04':'early','A05a':'expiry_race','A05b':'cancel_race','A06a':'approve','A06b':'approve'}.get(cid)
                fault={'S03.06':'config_change','S03.07':'data_change','S03.08':'policy_change','S03.09':'cancel_after','A05a':'terminal_race','A05b':'terminal_race','A06a':'consume_write','A06b':'terminal_write'}.get(cid)
            action=row['action']; stale_nonce=None
            if cid=='S03.05':
                first=run(cid+'-first',f,'bind',mode='deny'); assert first.get('reason')=='operator_denied'
                stale_nonce=a.read(OUT/(cid+'-first')/'challenge.json')[0]['nonce']
            if cid in ('S03.10','S03.11'):
                first=run(cid+'-first',f,'bind',mode='approve' if cid=='S03.10' else 'expire')
                assert first.get('result',{}).get('outcome')=='committed' if cid=='S03.10' else first.get('reason')=='approval_expired'
                mode=None if cid=='S03.10' else 'human'
                if cid=='S03.10':
                    path=OUT/(cid+'-first')/'challenge.json'; c,_=a.read(path); overrides.update(replay_path=str(path),replay_nonce=c['nonce']); action='replay'
                    replay_before=inspect(f); replay_hashes={n:a.digest((path.parent/n).read_bytes()) for n in ('challenge.json','decision.json','consumed.json','review-terminal.json')}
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
                assert report['trace'].count('binding_write')==1 and not after['pending']
                assert before['sources']==after['sources'] and before['records']==after['records'] and before['fts']==after['fts']
                if cid in ('S03.01','S03.11','A01','A02'):
                    d,dr=a.read(OUT/cid/'decision.json'); c,cr=a.read(OUT/cid/'challenge.json'); consumed,_=a.read(OUT/cid/'consumed.json'); terminal,_=a.read(OUT/cid/'review-terminal.json')
                    assert consumed['outcome']==terminal['outcome']=='approved' and consumed['decision_sha256']==terminal['decision_sha256']==a.digest(dr) and consumed['challenge_sha256']==a.digest(cr)
                    events=[json.loads(line) for line in (OUT/cid/'audit.jsonl').read_bytes().splitlines()]; assert [e['event_type'] for e in events]==['r2.memory.intent','r2.memory.decision','r2.memory.terminal'] and len({e['idempotency_key'] for e in events})==1
                    assert dict(after['metadata'])['r2_authority']==c['review']['scope']['binding']
                if cid in ('S03.01','S03.11'):
                    reread=run(cid+'-read',f,'read'); assert reread['result']['status']=='ready' and [r['id'] for r in reread['result']['records']]==[IDS['acme.txt']]
            if cid=='S01.15':
                result=report['result']; assert result['config']['collection_id']==f['collection_id'] and result['pin']==a.digest(a.encoded(result['config']))
                assert run(cid+'-read',f,'read')['reason']=='collection_not_ready'
            if cid in ('S03.06','S03.07','S03.08','S03.09'):
                assert a.read(OUT/cid/'consumed.json')[0]['outcome']=='approved' and dict(after['metadata'])['r2_authority']=='unbound'
            if cid=='S03.07':
                assert before['records']==after['records'] and before['fts']==after['fts'] and before['metadata']==after['metadata']
                for (_,old),(_,new) in zip(before['sources'],after['sources']):
                    expected=json.loads(old); expected['retention']='fixture_changed'; assert json.loads(new)==expected
            if cid=='S03.10':
                assert replay_before==after and dict(after['metadata'])['r2_authority'].startswith('bound:')
                assert all(a.digest((path.parent/n).read_bytes())==h for n,h in replay_hashes.items())
            if cid=='S03.11':
                old,_=a.read(OUT/(cid+'-first')/'challenge.json'); new,_=a.read(OUT/cid/'challenge.json'); assert old['nonce']!=new['nonce'] and old['challenge_id']!=new['challenge_id'] and not (OUT/(cid+'-first')/'consumed.json').exists()
            if cid=='S02.07':
                challenge,_=a.read(OUT/cid/'challenge.json'); assert challenge['review']['scope']['collection_id']==f['collection_id'] and not (OUT/cid/'decision.json').exists()
            if cid in ('S01.16','S01.17','S01.18','S01.19'): assert 'result' not in report
            if cid in ('A06a','A06b'):
                companion=fixture(OUT/(cid+'-readback-fixture'),'populated'); initial=inspect(companion)
                second=run(cid+'-readback',companion,'bind',mode='approve',fault='consume_readback' if cid=='A06a' else 'terminal_readback')
                assert second.get('reason')=='audit_pre_effect_failed' and 'binding_write' not in second['trace'] and inspect(companion)==initial
                record='consumed.json' if cid=='A06a' else 'review-terminal.json'
                assert not (OUT/cid/record).exists() and (OUT/(cid+'-readback')/record).is_file()
            if cid in ('A05a','A05b'):
                assert (OUT/cid/'terminal-lock-held.json').is_file() and (OUT/cid/'late-helper-ready.json').is_file()
                assert 'review_unavailable' in (OUT/cid/'late-helper.txt').read_text()
            if row['reason']!='committed' and cid not in ('S03.10',):
                assert dict(after['metadata']).get('r2_authority')==dict(before['metadata']).get('r2_authority')
            if cid in ('S03.02','S03.04','S03.05','A03a','A03b','A03c','A04'):
                term,_=a.read(OUT/cid/'review-terminal.json'); assert term['outcome'] in ('denied','refused')
            if cid in ('S01.09','S01.10'):
                assert a.digest(Path(f['target']).read_bytes())==fixture_db_sha
            passed.append(cid); print(cid,'PASS',flush=True)
        assert r1_history()==history and all(a.digest(Path(p).read_bytes())==h for p,h in sources.items())
    finally: put(OUT/'results.json',{'passed':passed,'not_passed':[r['id'] for r in value['cases'] if r['id'] not in passed]})


if __name__=='__main__': raise SystemExit(main())
