"""Test-only console automation. A disposable worker owns the native PTY."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time


def _worker(root):
    from winpty import PTY, Backend, WinptyError
    request=json.loads((root/'adapter-request.json').read_bytes())
    args=request['args']; end=request['deadline']; mode=request['mode']
    transcript=''; prompted=False; notified=False; opening=None
    def event(kind,**fields):
        with (root/'adapter-events.jsonl').open('a',encoding='utf-8') as stream:
            stream.write(json.dumps({'kind':kind,'at':time.monotonic(),**fields})+'\n')
    pty=PTY(240,40,backend=Backend.ConPTY)
    pty.spawn(args[0],cmdline=' '+subprocess.list2cmdline(args[1:]))
    event('spawn',pid=pty.pid)
    try:
        while time.monotonic()<end:
            try: part=pty.read(4096,blocking=False)
            except WinptyError:
                if pty.isalive() or not pty.iseof(): raise
                part=''
            if part:
                transcript+=part
                if opening is None:
                    match=re.search(r'W1_REVIEW_OPEN=(\d+\.\d+)\r?\n',transcript)
                    if match:
                        opening=float(match[1]); event('review_open',value=opening)
                match=re.search(r'Type ([0-9a-f]{8}) to approve or n to deny',transcript)
                if match and not prompted:
                    prompted=True; event('prompt',code=match[1])
                    if mode!='timeout':
                        answer=match[1] if mode=='approve' else mode.removeprefix('stale:') if mode.startswith('stale:') else 'n'
                        pty.write(answer+'\r'); event('input')
                if not notified and 'Approval expired. No request sent. Cleanup in progress.' in transcript:
                    notified=True; event('notification')
            if not pty.isalive() and pty.iseof():
                event('host_exit',exit=pty.get_exitstatus()); break
            time.sleep(.01)
        else:
            event('deadline',alive=pty.isalive()); return 2
    finally:
        (root/'console.txt').write_text(transcript,encoding='utf-8')
    event('terminal_eof',eof=pty.iseof(),alive=pty.isalive())
    # No socket bridge, polling thread or in-process PTY survives worker exit.
    return 0


def run_console(args, root, mode, *, deadline, on_notification=None):
    root=Path(root).resolve()
    (root/'adapter-request.json').write_text(json.dumps({'args':args,'mode':mode,'deadline':deadline}),encoding='utf-8')
    events=[]; callback_result=None; observed_notification=None
    worker_exit=None; forced=False
    with (root/'adapter-stderr.txt').open('wb') as err:
        worker=subprocess.Popen([sys.executable,'-I','-B',str(Path(__file__).resolve()),'--worker',str(root)],stdin=subprocess.DEVNULL,stdout=err,stderr=err)
        def collect():
            nonlocal callback_result,observed_notification,events
            path=root/'adapter-events.jsonl'
            if not path.exists(): return
            raw=path.read_bytes(); complete=raw[:raw.rfind(b'\n')+1]
            current=[json.loads(line) for line in complete.splitlines()]
            for e in current[len(events):]:
                if e['kind']=='notification':
                    observed_notification=time.monotonic()
                    if on_notification: callback_result=on_notification()
            events=current
        try:
            while worker.poll() is None and time.monotonic()<deadline:
                collect(); time.sleep(.02)
            collect()
            if worker.poll() is None:
                forced=True; worker.kill()
            worker_exit=worker.wait(timeout=5)
        finally:
            if worker.poll() is None:
                forced=True; worker.kill(); worker.wait(timeout=5)
    closed_at=time.monotonic()
    def one(kind):
        matches=[e for e in events if e['kind']==kind]
        return matches[0] if len(matches)==1 else {}
    eof=one('terminal_eof'); exit_event=one('host_exit')
    result={'review_open':one('review_open').get('value'),'prompt_observed':one('prompt').get('at'),
            'notification_observed':observed_notification,'native_notification_observed':one('notification').get('at'),
            'host_exit_observed':exit_event.get('at'),'console_closed_at':closed_at,'exit':exit_event.get('exit'),
            'input_count':sum(e['kind']=='input' for e in events),'pending_lock_refused':callback_result,
            'worker_pid':worker.pid,'worker_exit':worker_exit,'worker_forced':forced,'terminal_eof':eof.get('eof'),
            'terminal_child_alive':eof.get('alive'),'host_pid':one('spawn').get('pid'),
            'console_closed':worker_exit==0 and not forced and eof.get('eof') is True and eof.get('alive') is False and exit_event.get('exit') is not None}
    (root/'console-timing.json').write_text(json.dumps(result,sort_keys=True),encoding='utf-8')
    return result


if __name__=='__main__':
    if len(sys.argv)!=3 or sys.argv[1]!='--worker': raise SystemExit(2)
    raise SystemExit(_worker(Path(sys.argv[2])))
