"""Revision 5 manual-operator entry; never invoked by source verification."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

import check_r2_w1 as gate
from r2_w1_manual_input import prompt_info, discard_console_input, release_process_handle
import msvcrt

OUT=gate.ROOT/'.codex-build/r2-w1-manual-3'
EXPIRY=b'Approval expired. No request sent. Cleanup in progress.'


def command(label,profile,config,action,*,console=None,expected=0,**extra):
    root=OUT/label; root.mkdir()
    pin=gate.PINS[config]; assert gate.digest(config.read_bytes())==pin
    gate.write(root/'command.json',dict(profile_root=str(profile),config=str(config),action=action,manual_review=console is not None,**extra))
    args=[str(gate.PY),'-I','-B',str(gate.ROOT/'scripts/r2_w1_workflow.py'),str(root),pin]
    instruction=('Enter the current displayed code.' if console=='approve' else 'Enter n.' if console=='deny' else 'Do not press any key.' if console=='timeout' else 'Enter the previous code '+console.removeprefix('stale:')+'.' if console else 'No input required.')
    print(f'\n{label}: {instruction} Wait for Review displayed before entering input.',flush=True)
    before_input=discard_console_input(kbhit=msvcrt.kbhit,getwch=msvcrt.getwch)
    gate.write(root/'pre-command-input.json',before_input)
    if not before_input['empty'] or before_input['discarded']: raise RuntimeError('unexpected_buffered_input_before_command')
    started=time.monotonic(); deadline=started+90; info=None; displayed=None; notification=None; pending=None
    process=None; exitcode=None; exited=None; closed=None; forced=False; marker=False; error=None; handle_closed=False; after_input=None
    output=root/'console.txt'; cursor=0; lines=b''
    def poll():
        nonlocal cursor,lines,info,displayed,notification,pending,marker,deadline
        with output.open('rb') as stream:
            stream.seek(cursor); chunk=stream.read(65536); cursor+=len(chunk)
        lines+=chunk
        while b'\n' in lines:
            raw,lines=lines.split(b'\n',1); raw=raw.rstrip(b'\r')
            print(raw.decode('utf-8',errors='strict'),flush=True)
            if console and info is None and re.fullmatch(rb'Type [0-9a-f]{8} to approve or n to deny \(30 seconds\)\.',raw):
                with output.open('rb') as stream:
                    info=prompt_info(stream.read(cursor-len(lines)))
                displayed=time.monotonic()
                if console=='timeout': deadline=min(deadline,info['deadline']+15)
                # Atomic publication, only display timing and hashes, never an approval.
                tmp=root/'display-receipt.tmp'; gate.write(tmp,{'prompt_sha256':info['prompt_sha256'],'review_sha256':info['review_sha256'],'displayed_at':displayed}); tmp.rename(root/'display-receipt.json')
            if raw==EXPIRY:
                notification=time.monotonic()
                cfg=json.loads(config.read_bytes()); lock=profile/'state/ownership'/('profile-'+gate.digest(cfg['profile'].encode())+'.owner')
                pending=not gate.lock_available(lock)
            if raw==b'W1_RESULT': marker=True
        return len(chunk)
    try:
        with output.open('xb') as stdout,(root/'stderr.txt').open('xb') as stderr:
            env={k:os.environ[k] for k in ('SYSTEMROOT','WINDIR','PATH','TEMP','TMP','USERPROFILE','LOCALAPPDATA','APPDATA','HOME') if k in os.environ}
            env['PYTHONIOENCODING']='utf-8'
            process=subprocess.Popen(args,executable=str(gate.PY),stdin=None if console else subprocess.DEVNULL,stdout=stdout,stderr=stderr,env=env)
            while True:
                poll()
                if process.poll() is not None:
                    exitcode=process.returncode; exited=time.monotonic()
                    while poll(): pass
                    break
                if console=='timeout' and info is not None and notification is None and time.monotonic()>=info['deadline']+4:
                    raise TimeoutError('notification_deadline')
                if time.monotonic()>=deadline:
                    raise TimeoutError('host_deadline')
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
            if process is not None and exited is not None:
                handle_closed=release_process_handle(process)
                after_input=discard_console_input(kbhit=msvcrt.kbhit,getwch=msvcrt.getwch)
        finally:
            closed=time.monotonic()
            evidence={'pid':process.pid if process else None,'exit':exitcode,'natural_exit':exited is not None and not forced,'forced':forced,'host_exit_observed':exited,'capture_closed':closed,'process_handle_closed':handle_closed,'post_command_input':after_input,'review_displayed':displayed,'notification_observed':notification,'pending_lock_refused':pending,'marker_observed':marker,'deadline':deadline,'error':error}
            gate.write(root/'manual-lifecycle.json',evidence)
    assert exitcode==expected and not forced and handle_closed and closed<=deadline and marker and not lines
    assert after_input['empty'] and after_input['discarded']==0
    report=json.loads((root/'report.json').read_bytes()); assert report['pid']==process.pid and report['cleanup_verified']
    trace=report['trace']; opens=[i for i,x in enumerate(trace) if x[0]=='open']; closes=[i for i,x in enumerate(trace) if x[0]=='close']
    if opens: assert len(closes)>=len(opens) and any(x[0]=='lock' for x in trace[:opens[0]]) and min(closes)>min(opens)
    if console:
        actual=json.loads((root/'manual-input.json').read_bytes())
        assert actual['input_buffer_empty'] and actual['unused_input_count']==0
        assert info and displayed is not None and actual['displayed_at']==displayed and actual['review_sha256']==info['review_sha256'] and actual['prompt_sha256']==info['prompt_sha256']
        assert actual['early_input_count']==0 and displayed<=actual['input_open']<=actual['decision_at']
        if console=='timeout':
            t=report['timing']; expiry=report['result']['approval_deadline']; effect=report['effects']
            assert actual['input_count']==0 and actual['decision']=='expired' and expiry==t['review_open']+30 and actual['deadline']==expiry
            assert t['review_open']<=t['prompt']<=displayed<=expiry
            assert expiry<=t['expiry_observed']<=t['expiry_notified']<=notification<=min(t['review_open']+34,started+90)
            assert effect['expiry_authority_invalid'] and effect['pending_admission_refusal']=='turn_unavailable' and pending
            assert expiry<=t['review_return']<=expiry+.25 and closed<=min(t['review_open']+45,started+90)
            assert t['child_exit']<=t['terminal']<=t['review_threads_closed']<=t['servers_closed']<=t['ports_verified']<=t['database_closed']<=t['lock_release_verified']<=t['owner_closed']<=exited<=closed
        else:
            wanted=info['nonce'] if console=='approve' else console.removeprefix('stale:') if console.startswith('stale:') else 'n'
            if console.startswith('stale:'): assert wanted!=info['nonce']
            assert actual['input_count']>0 and actual['input_open']<=actual['first_input_at']<=actual['decision_at']<actual['deadline']
            assert actual['answer_sha256']==hashlib.sha256(wanted.encode()).hexdigest() and actual['decision']==('approved' if console=='approve' else 'denied')
    cfg=json.loads(config.read_bytes()); lock=profile/'state/ownership'/('profile-'+gate.digest(cfg['profile'].encode())+'.owner')
    assert gate.lock_available(lock)
    return report


def main():
    if not sys.stdin.isatty() or not sys.stdout.isatty(): raise SystemExit('Ordinary interactive console required')
    gate.main(output=OUT,run_command=command,revision=5,extra_sources=(Path(__file__).resolve(),Path(__file__).with_name('r2_w1_manual_input.py').resolve()))


if __name__=='__main__': main()
