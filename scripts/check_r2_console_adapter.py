"""Standalone synthetic Windows console qualification; no Maya or Hermes imports."""
import json
import msvcrt
from pathlib import Path
import secrets
import subprocess
import sys
import time
from hashlib import sha256

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.codex-build/r2-console-adapter-qualification-1'
PY=ROOT/'.codex-build/maya-r1-l6-default-off-1-checks/extracted/Maya-R1-L6-Default-Off-1/python/python.exe'


def child(root, nested):
    assert sys.stdin.isatty()
    if nested:
        p=subprocess.Popen([sys.executable,'-I','-B','-c','print("ordinary nested child",flush=True)'],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        assert p.wait(timeout=10)==0
    code=secrets.token_hex(4); start=time.monotonic(); end=start+30
    print(f'W1_REVIEW_OPEN={start:.9f}',flush=True)
    print(f'Type {code} to approve or n to deny (30 seconds).',flush=True)
    chars=[]
    while time.monotonic()<end:
        if not msvcrt.kbhit(): time.sleep(.02); continue
        c=msvcrt.getwch()
        if c in ('\r','\n'): break
        chars.append(c)
    now=time.monotonic()
    outcome='expired' if now>=end else 'approved' if ''.join(chars)==code else 'denied'
    if outcome=='expired': print('Approval expired. No request sent. Cleanup in progress.',flush=True)
    # Keep terminal output/exit separate from the review boundary.
    time.sleep(.3)
    (root/'child-result.json').write_text(json.dumps({'outcome':outcome,'start':start,'end':end,'decision':now,'nested':nested,'code':code}),encoding='utf-8')
    print('W1_RESULT',flush=True)
    return 0 if outcome!='denied' else 2


def main():
    from r2_console_adapter import run_console
    OUT.mkdir(); results=[]
    cases=[('approve',False,'approved'),('deny',False,'denied'),('stale',False,'denied'),('approve',True,'approved'),('deny',True,'denied'),('timeout',True,'expired'),('approve',True,'approved')]
    freeze={'cases':cases,'sources':{str(p):sha256(p.read_bytes()).hexdigest() for p in (Path(__file__),Path(__file__).with_name('r2_console_adapter.py'))},'python':str(PY),'python_sha256':sha256(PY.read_bytes()).hexdigest()}
    (OUT/'freeze.json').write_text(json.dumps(freeze,indent=2),encoding='utf-8')
    stale=None
    try:
        for i,(mode,nested,expected) in enumerate(cases):
            root=OUT/f'C{i+1:02}'; root.mkdir(); begin=time.monotonic()
            r=run_console([str(PY),'-I','-B',str(Path(__file__).resolve()),'--child',str(root),str(int(nested))],root,'stale:'+stale if mode=='stale' else mode,deadline=begin+90)
            assert r['console_closed'],r
            c=json.loads((root/'child-result.json').read_bytes()); assert c['outcome']==expected and r['exit']==(2 if expected=='denied' else 0)
            assert r['prompt_observed']>=c['start'] and r['input_count']==int(mode!='timeout')
            assert r['host_exit_observed']<=r['console_closed_at']<=begin+90
            if mode=='timeout':
                assert c['end']==c['start']+30 and c['decision']>=c['end']
                assert c['end']<=r['notification_observed']<=c['start']+34 and r['console_closed_at']<=c['start']+45
            if stale is None: stale=c['code']
            assert 'W1_RESULT' in (root/'console.txt').read_text(encoding='utf-8')
            results.append({'case':root.name,'mode':mode,'nested':nested,'result':r}); print(root.name,'PASS',flush=True)
    finally:
        (OUT/'results.json').write_text(json.dumps(results,indent=2),encoding='utf-8')


if __name__=='__main__':
    if len(sys.argv)>1: raise SystemExit(child(Path(sys.argv[2]),bool(int(sys.argv[3]))))
    main()
