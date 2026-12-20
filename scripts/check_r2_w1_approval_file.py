"""Revision 6 operator-run W1; no console input or automatic submission."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import check_r2_w1 as gate
from r2_w1_approval_file import OUT,current,display_receipt,read,digest
from r2_w1_manual_input import release_process_handle, prompt_info

EXPIRY=b'Approval expired. No request sent. Cleanup in progress.'


def command(label,profile,config,action,*,console=None,expected=0,**extra):
    root=OUT/label; root.mkdir(); pin=gate.PINS[config]
    assert gate.digest(config.read_bytes())==pin
    freeze=json.loads((OUT/'freeze.json').read_bytes())
    gate.write(root/'command.json',dict(profile_root=str(profile),config=str(config),config_pin=pin,action=action,approval_file=console is not None,run_id=freeze['run_id'],label=label,**extra))
    args=[str(gate.PY),'-I','-B',str(gate.ROOT/'scripts/r2_w1_workflow.py'),str(root),pin]
    print(f'\n{label}: '+('No submission required.' if console is None else 'Do not submit during W09.' if console=='timeout' else 'Review the complete request before submitting in window B.'),flush=True)
    started=time.monotonic(); deadline=started+90; process=None; exitcode=None; exited=None; forced=False; handle_closed=False
    info=None; challenge_raw=None; displayed=None; notification=None; pending=None; error=None; marker=False
    output=root/'console.txt'; cursor=0; lines=b''; prompt_seen=False
    def poll():
        nonlocal cursor,lines,marker,prompt_seen,info,challenge_raw,displayed,notification,pending,deadline
        with output.open('rb') as stream:
            stream.seek(cursor); chunk=stream.read(65536); cursor+=len(chunk)
        lines+=chunk
        while b'\n' in lines:
            raw,lines=lines.split(b'\n',1); raw=raw.rstrip(b'\r'); print(raw.decode('utf-8'),flush=True)
            if raw.startswith(b'Type ') and b'to approve or n to deny' in raw: prompt_seen=True
            if raw==EXPIRY:
                notification=time.monotonic(); cfg=json.loads(config.read_bytes()); lock=profile/'state/ownership'/('profile-'+gate.digest(cfg['profile'].encode())+'.owner'); pending=not gate.lock_available(lock)
            if raw==b'W1_RESULT': marker=True
        if console and prompt_seen and info is None and (root/'challenge.json').exists():
            _,info,challenge_raw=current(root/'challenge.json')
            captured=output.read_bytes()[:cursor-len(lines)]; prompt=prompt_info(captured)
            review_lines=captured.splitlines(); review=json.loads(review_lines[-3] if review_lines[-2].startswith(b'W1_REVIEW_OPEN=') else review_lines[-2])
            assert prompt['nonce']==info['nonce'] and abs(prompt['deadline']-info['deadline'])<.000001
            assert all(info['review'].get(k)==v for k,v in review.items())
            displayed=time.monotonic(); display_receipt(root,info,challenge_raw,displayed)
            if console=='timeout': deadline=min(deadline,info['deadline']+15); print('W09: do not submit any decision.',flush=True)
            else:
                answer=info['nonce'] if console=='approve' else console.removeprefix('stale:') if console.startswith('stale:') else 'n'
                print(f"Submit-MayaDecision '{root/'challenge.json'}' '{answer}'",flush=True)
        return len(chunk)
    try:
        with output.open('xb') as stdout,(root/'stderr.txt').open('xb') as stderr:
            env={k:os.environ[k] for k in ('SYSTEMROOT','WINDIR','PATH','TEMP','TMP','USERPROFILE','LOCALAPPDATA','APPDATA','HOME') if k in os.environ}
            process=subprocess.Popen(args,executable=str(gate.PY),stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,env=env)
            while True:
                poll()
                if process.poll() is not None:
                    exitcode=process.returncode; exited=time.monotonic()
                    while poll(): pass
                    break
                if console=='timeout' and info and notification is None and time.monotonic()>=info['deadline']+4: raise TimeoutError('notification_deadline')
                if time.monotonic()>=deadline: raise TimeoutError('host_deadline')
                time.sleep(.01)
    except BaseException as exc:
        error=type(exc).__name__+': '+str(exc)
        if process is not None and process.poll() is None:
            forced=True; process.kill()
            try: exitcode=process.wait(timeout=10); exited=time.monotonic()
            except subprocess.TimeoutExpired: error+='; host_exit_unobserved'
        raise
    finally:
        try:
            if process is not None and exited is not None: handle_closed=release_process_handle(process)
        finally:
            closed=time.monotonic(); gate.write(root/'file-lifecycle.json',{'pid':process.pid if process else None,'exit':exitcode,'forced':forced,'host_exit_observed':exited,'capture_closed':closed,'handle_closed':handle_closed,'review_displayed':displayed,'notification_observed':notification,'pending_lock_refused':pending,'deadline':deadline,'error':error})
    assert exitcode==expected and not forced and handle_closed and closed<=deadline and marker and not lines
    report=json.loads((root/'report.json').read_bytes()); assert report['pid']==process.pid and report['cleanup_verified']
    trace=report['trace']; opens=[i for i,x in enumerate(trace) if x[0]=='open']; closes=[i for i,x in enumerate(trace) if x[0]=='close']
    if opens: assert len(closes)>=len(opens) and any(x[0]=='lock' for x in trace[:opens[0]]) and min(closes)>min(opens)
    if console:
        assert info and displayed is not None
        terminal,_=read(root/'review-terminal.json'); assert terminal['challenge_sha256']==digest(challenge_raw)
        if console=='timeout':
            t=report['timing']; effect=report['effects']; expiry=report['result']['approval_deadline']
            assert not (root/'decision.json').exists() and not (root/'consumed.json').exists() and terminal['outcome']=='expired'
            assert expiry==info['deadline']==t['review_open']+30 and expiry<=terminal['at']<=expiry+.25
            assert expiry<=t['expiry_observed']<=t['expiry_notified']<=notification<=min(t['review_open']+34,started+90)
            assert effect['expiry_authority_invalid'] and effect['pending_admission_refusal']=='turn_unavailable' and pending
            assert t['child_exit']<=t['terminal']<=t['review_threads_closed']<=t['servers_closed']<=t['ports_verified']<=t['database_closed']<=t['lock_release_verified']<=t['owner_closed']<=exited<=closed
        else:
            d,dr=read(root/'decision.json'); consumed,_=read(root/'consumed.json'); wanted=info['nonce'] if console=='approve' else console.removeprefix('stale:') if console.startswith('stale:') else 'n'
            outcome='approved' if console=='approve' else 'denied'
            assert d['answer']==wanted and d['challenge']==info and d['challenge_sha256']==digest(challenge_raw)
            assert consumed['decision_sha256']==terminal['decision_sha256']==digest(dr) and consumed['challenge_sha256']==digest(challenge_raw)
            assert consumed['outcome']==terminal['outcome']==outcome and displayed<=d['submitted_at']<=consumed['consumed_at']<=terminal['at']<info['deadline']
    else: assert not any((root/n).exists() for n in ('challenge.json','decision.json','consumed.json'))
    cfg=json.loads(config.read_bytes()); lock=profile/'state/ownership'/('profile-'+gate.digest(cfg['profile'].encode())+'.owner'); assert gate.lock_available(lock)
    return report


def main():
    if not sys.stdout.isatty(): raise SystemExit('Ordinary operator display required')
    gate.main(output=OUT,run_command=command,revision=6,extra_sources=tuple(Path(__file__).with_name(n).resolve() for n in ('check_r2_w1_approval_file.py','r2_w1_approval_file.py','r2_w1_submit_decision.py')))


if __name__=='__main__': main()
