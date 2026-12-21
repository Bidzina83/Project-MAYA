"""Standalone qualification of the exact Window B entry, no business operation."""
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import threading
import time
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'scripts')); sys.path.insert(0,str(ROOT/'src'))
import r2_w1_approval_file as approval
from r2_w1_manual_input import release_process_handle
from r2_w2c_window_b_scope import QUAL, BAD_SOURCE, PY, SUBMIT, QUAL_FREEZE, QUAL_APPROVAL, authorized_metadata, route, submission_args, submission_command

DOC=ROOT/'docs/architecture'; MAP=DOC/'maya_r2_w2c_window_b_mapping.json'; SELF=Path(__file__).resolve()
CONTROLS=[
    {'id':'BQ01','function':'help_control','expected':'help_exit_0_exact_module_origin'},
    {'id':'BQ02','function':'positive','expected':'human_fresh_approval_consumed_once'},
    {'id':'BQ03','function':'replay','expected':'review_unavailable_no_change'},
    {'id':'BQ04','function':'denial','expected':'explicit_denial_no_approval'},
    {'id':'BQ05','function':'expiry','expected':'expired_then_stale_refusal'},
    {'id':'BQ06','function':'negative','expected':'qualification_scope_and_source_binding_refusals'},
]


def sha(path): return approval.digest(path.read_bytes())
def read(path): return approval.read(path)[0]
def publish(path,value): approval.publish(path,value)


def no_effects(event,args):
    if event.startswith(('sqlite3.connect','socket.')) or event in ('os.system','os.startfile'):
        raise RuntimeError('qualification_effect_forbidden')


def source_inventory():
    from r2_w2c_q01_history_v2 import verify_inventory
    frozen=authorized_metadata(QUAL)
    assert frozen['observation_count']==6 and frozen['file_count']==len(frozen['files'])
    verify_inventory(ROOT,frozen['files'],count=frozen['file_count'])
    return {str(ROOT/p):h for p,h in frozen['files'].items()}


def verifier(root):
    sys.addaudithook(no_effects)
    def no_children(event,args):
        if event=='subprocess.Popen': raise RuntimeError('qualification_child_forbidden')
    sys.addaudithook(no_children)
    root=approval.canonical(root); base=root.parent
    assert base in (QUAL,BAD_SOURCE) and route(root/'challenge.json')==base
    source_inventory()
    assert root.exists() and not (root/'challenge.json').exists()
    nonce=secrets.token_hex(4); deadline=time.monotonic()+30
    review={'scope':{'case':root.name,'actor':'synthetic-operator','effect':'none'},'nonce':nonce,'deadline':deadline}
    print(approval.encoded(review).decode(),flush=True)
    answer=approval.await_decision(root,review,nonce,deadline,cancelled=threading.Event(),run_root=base)
    terminal=read(root/'review-terminal.json')
    if terminal['outcome']=='expired': print('Approval expired.',flush=True)
    publish(root/'verifier-result.json',{'pid':os.getpid(),'approved':answer==nonce,'outcome':terminal['outcome'],'effect_count':0})
    return 0


class Owned:
    def __init__(self,args,root,label):
        self.root=root; self.label=label; self.start=time.monotonic()
        self.stdout=root/(label+'-stdout.txt'); self.stderr=root/(label+'-stderr.txt')
        self.out=self.stdout.open('xb'); self.err=self.stderr.open('xb')
        try: self.p=subprocess.Popen(args,cwd=ROOT,stdin=subprocess.DEVNULL,stdout=self.out,stderr=self.err)
        except BaseException:
            self.out.close(); self.err.close(); raise
        self.args=args; self.closed=False

    def finish(self,deadline):
        forced=False
        try:
            self.p.wait(timeout=max(0,deadline-time.monotonic()))
        finally:
            if self.p.poll() is None: forced=True; self.p.kill(); self.p.wait(timeout=10)
            handle=release_process_handle(self.p); self.out.close(); self.err.close(); self.closed=True
            now=time.monotonic(); publish(self.root/(self.label+'-process.json'),{'args':self.args,'pid':self.p.pid,'exit':self.p.returncode,'forced':forced,'handle_closed':handle,'capture_closed':self.out.closed and self.err.closed,'start':self.start,'closed_at':now,'deadline':deadline})
        assert not forced and handle and self.out.closed and self.err.closed and now<=deadline,'owned_process_cleanup'
        return self.p.returncode,self.stdout.read_text(encoding='utf-8'),self.stderr.read_text(encoding='utf-8')


def helper(args,root,label,deadline,code,reason=None):
    p=Owned(args,root,label); exitcode,out,err=p.finish(deadline)
    assert exitcode==code and not err,(label,exitcode,err)
    if reason: assert out.splitlines()[-1]=='Submission refused: '+reason,(label,out)
    return out


def prepare(base,label,sources):
    if not (base/'freeze.json').exists():
        flags=['BQ02-review','BQ04-review','BQ05-review'] if base==QUAL else ['BQ06-source-review']
        publish(base/'freeze.json',{'revision':'W2-C','run_id':uuid4().hex,'interactive':flags,'sources':sources})
    root=base/label; root.mkdir(); publish(root/'config.json',{'synthetic':True,'scope':label,'effect':'none'})
    publish(root/'command.json',{'approval_file':True,'run_id':read(base/'freeze.json')['run_id'],'label':label,'config':str(root/'config.json'),'config_pin':sha(root/'config.json')})
    return root


def start_review(root):
    p=Owned([str(PY),'-I','-B',str(SELF),'--verifier',str(root)],root,'verifier')
    try:
        end=p.start+90
        while not (root/'challenge.json').exists():
            assert p.p.poll() is None and time.monotonic()<end,'verifier_start'
            time.sleep(.02)
        _,c,raw=approval.current(root/'challenge.json',root.parent)
        text=p.stdout.read_bytes(); assert approval.encoded(c['review']) in text.splitlines(),'review_display_identity'
        print(approval.encoded(c['review']).decode(),flush=True)
        approval.display_receipt(root,c,raw,time.monotonic())
        return p,c
    except BaseException:
        if not p.closed: p.finish(time.monotonic())
        raise


def finish_review(p,c,expected):
    root=p.root; note=None; limit=min(p.start+90,c['opened']+45)
    try:
        while p.p.poll() is None:
            if note is None and b'Approval expired.' in p.stdout.read_bytes():
                print('Approval expired.',flush=True); note=time.monotonic()
            assert time.monotonic()<limit,'verifier_close_deadline'; time.sleep(.02)
        if note is None and b'Approval expired.' in p.stdout.read_bytes():
            print('Approval expired.',flush=True); note=time.monotonic()
        code,out,err=p.finish(limit); assert code==0 and not err,'verifier_exit'
    finally:
        if not p.closed: p.finish(time.monotonic())
    result=read(root/'verifier-result.json'); terminal=read(root/'review-terminal.json'); lifecycle=read(root/'verifier-process.json')
    assert result=={'pid':lifecycle['pid'],'approved':expected=='approved','outcome':expected,'effect_count':0}
    assert terminal['outcome']==expected and terminal['challenge_sha256']==sha(root/'challenge.json')
    if expected=='expired':
        assert terminal['at']>=c['deadline'] and terminal['decision_sha256'] is None and note is not None and note<=c['opened']+34
        assert not (root/'decision.json').exists() and not (root/'consumed.json').exists()
        publish(root/'expiry-observation.json',{'notification_at':note,'opened':c['opened'],'closed_at':lifecycle['closed_at']})
    else:
        decision=read(root/'decision.json'); consumed=read(root/'consumed.json'); display=read(root/'display-receipt.json')
        assert decision['challenge']==c and decision['challenge_sha256']==terminal['challenge_sha256']==consumed['challenge_sha256']==display['challenge_sha256']
        assert sha(root/'decision.json')==terminal['decision_sha256']==consumed['decision_sha256'] and consumed['outcome']==expected
        assert c['opened']<=display['displayed_at']<=decision['submitted_at']<=consumed['consumed_at']<=terminal['at']<c['deadline']
        assert decision['answer']==(c['nonce'] if expected=='approved' else 'n') and decision['decision']==('approve' if expected=='approved' else 'deny')
    assert len(list(root.glob('decision.json')))==(0 if expected=='expired' else 1)
    return result


def help_control(sources):
    out=helper([str(PY),'-B',str(SUBMIT),'--help'],QUAL,'BQ01',time.monotonic()+90,0)
    origin=ROOT/'scripts/r2_w1_approval_file.py'
    assert 'Approval module: '+str(origin) in out and 'Approval module SHA256: '+sources[str(origin)] in out and '--challenge' in out and '--decision' in out
    assert not list(QUAL.rglob('decision.json'))


def positive(sources):
    root=prepare(QUAL,'BQ02-review',sources)
    print('BQ02 MANUAL APPROVAL NEXT. Prepare Window B. No challenge is open.',flush=True)
    assert input('Type READY: ').strip()=='READY','operator_not_ready'
    ready=time.monotonic(); publish(root/'readiness.json',{'at':ready})
    p,c=start_review(root)
    try:
        assert ready<=p.start<=c['opened']
        command=submission_command(root/'challenge.json',c['nonce'])
        publish(root/'displayed-command.json',{'command':command,'args':submission_args(root/'challenge.json',c['nonce']),'challenge_sha256':sha(root/'challenge.json')})
        print(command,flush=True)
        finish_review(p,c,'approved')
    finally:
        if not p.closed: p.finish(time.monotonic())
    print('After successful Window B submission, copy its three output lines and actual exit code into Window A when prompted.',flush=True)
    transcript=[input('Window B output line '+str(i)+': ') for i in range(1,4)]
    exitcode=input('Window B exit code: ').strip()
    publish(root/'operator-report.json',{'exit_code_text':exitcode,'origin':'operator_reported','output_lines':transcript,'decision_sha256':sha(root/'decision.json')})
    assert exitcode=='0','operator_helper_exit'
    origin=ROOT/'scripts/r2_w1_approval_file.py'
    assert transcript==['Approval module: '+str(origin),'Approval module SHA256: '+sources[str(origin)],'Decision submitted; host verification required.'],'operator_helper_transcript'


def replay(sources):
    root=QUAL/'BQ02-review'; c=read(root/'challenge.json'); names=('decision.json','consumed.json','review-terminal.json')
    before={n:sha(root/n) for n in names}
    args=submission_args(root/'challenge.json',c['nonce'])
    assert read(root/'displayed-command.json')['args']==args
    helper(args,QUAL,'BQ03',time.monotonic()+90,2,'review_unavailable')
    assert before=={n:sha(root/n) for n in names},'replayed_decision_changed'


def denial(sources):
    root=prepare(QUAL,'BQ04-review',sources); p,c=start_review(root)
    try:
        helper(submission_args(root/'challenge.json','n'),root,'submit',c['deadline'],0)
        finish_review(p,c,'denied')
    finally:
        if not p.closed: p.finish(time.monotonic())


def expiry(sources):
    root=prepare(QUAL,'BQ05-review',sources); p,c=start_review(root)
    try:
        command=submission_command(root/'challenge.json',c['nonce'])
        publish(root/'displayed-command.json',{'command':command,'args':submission_args(root/'challenge.json',c['nonce']),'challenge_sha256':sha(root/'challenge.json')})
        print('BQ05: Do not submit this command. The runner will test stale refusal after expiry.',flush=True)
        print(command,flush=True)
        finish_review(p,c,'expired')
    finally:
        if not p.closed: p.finish(time.monotonic())
    before=sha(root/'review-terminal.json')
    helper(submission_args(root/'challenge.json',c['nonce']),root,'stale',time.monotonic()+90,2,'review_unavailable')
    assert not (root/'decision.json').exists() and sha(root/'review-terminal.json')==before


def negative(sources):
    wrong=QUAL/'BQ06-wrong-scope'/'challenge.json'
    helper(submission_args(wrong,'12345678'),QUAL,'BQ06-scope',time.monotonic()+90,2,'qualification_scope')
    assert not wrong.parent.exists()
    historical=ROOT/'.codex-build/r2-w2c-gate-continuation-1/C05a-003-bind/challenge.json'
    old_hash=sha(historical)
    helper(submission_args(historical,read(historical)['nonce']),QUAL,'BQ06-spent-scope',time.monotonic()+90,2,'qualification_scope')
    assert sha(historical)==old_hash and not (historical.parent/'decision.json').exists()
    BAD_SOURCE.mkdir(); corrupt=dict(sources); corrupt[str(ROOT/'scripts/check_r2_w2c.py')]='0'*64
    root=prepare(BAD_SOURCE,'BQ06-source-review',corrupt); p,c=start_review(root)
    try:
        helper(submission_args(root/'challenge.json',c['nonce']),root,'source-refusal',c['deadline'],2,'source_binding')
        finish_review(p,c,'expired')
    finally:
        if not p.closed: p.finish(time.monotonic())
    assert not (root/'decision.json').exists()


def main():
    if not __debug__ or sys.argv[1:]!=['--execute-reviewed'] or not QUAL_APPROVAL.is_file(): raise SystemExit('Window B qualification not authorized')
    assert Path(sys.executable).resolve()==PY.resolve()
    sys.addaudithook(no_effects)
    from r2_w2c_window_b_history import verify_history
    sources=source_inventory(); assert json.loads(MAP.read_bytes())['controls']==CONTROLS
    history=verify_history(); QUAL.mkdir(); passed=[]; failure=None
    for control in CONTROLS:
        try:
            print(control['id']+' START',flush=True); globals()[control['function']](sources); passed.append(control['id'])
        except Exception as exc: failure={'id':control['id'],'type':type(exc).__name__,'reason':str(exc)}
        publish(QUAL/(control['id']+'.json'),{'control':control,'passed':failure is None})
        if failure: break
        print(control['id']+' PASS',flush=True)
    assert source_inventory()==sources and verify_history()==history
    evidence={str(p.relative_to(QUAL)):sha(p) for p in QUAL.rglob('*') if p.is_file()}
    publish(QUAL/'results.json',{'source_freeze_sha256':sha(QUAL_FREEZE),'history':history,'passed':passed,'not_passed':[c['id'] for c in CONTROLS if c['id'] not in passed],'failure':failure,'evidence':evidence})
    return 0 if len(passed)==6 and failure is None else 2


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--verifier': raise SystemExit(verifier(Path(sys.argv[2])))
    raise SystemExit(main())
