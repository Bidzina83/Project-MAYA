"""Synthetic W1 decision exchange; local files are not same-user isolation."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import math
import time
from contextlib import contextmanager
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.codex-build/r2-w1-approval-file-3'
LIMIT=65536
INTERACTIVE={'W03','W04-stale','W04','W06','W07','W08','W09','W11'}
W2A_OUT=ROOT/'.codex-build/r2-w2a-authority-1'
W2B_OUT=ROOT/'.codex-build/r2-w2b-lifecycle-1'
W2C_OUT=ROOT/'.codex-build/r2-w2c-gate-continuation-2'


def encoded(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()


def digest(raw): return hashlib.sha256(raw).hexdigest()


@contextmanager
def decision_lock(root, *, seconds=.5):
    import msvcrt
    end=time.monotonic()+seconds
    with canonical(root/'decision.owner').open('a+b') as f:
        while True:
            f.seek(0)
            try: msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1); break
            except OSError:
                if time.monotonic()>=end: raise TimeoutError('decision_lock_busy')
                time.sleep(.005)
        try: yield
        finally:
            f.seek(0); msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)


def canonical(path):
    path=Path(os.path.abspath(path))
    for part in (path,*path.parents):
        if part.exists() or part.is_symlink():
            s=part.lstat()
            if part.is_symlink() or getattr(s,'st_file_attributes',0)&getattr(stat,'FILE_ATTRIBUTE_REPARSE_POINT',0): raise ValueError('redirected_path')
    if path.resolve()!=path: raise ValueError('redirected_path')
    return path


def read(path):
    path=canonical(path)
    with path.open('rb') as f: raw=f.read(LIMIT+1)
    if len(raw)>LIMIT: raise ValueError('oversized_file')
    value=json.loads(raw)
    if type(value) is not dict or encoded(value)!=raw: raise ValueError('noncanonical_file')
    return value,raw


def publish(path,value):
    path=canonical(path); raw=encoded(value)
    if len(raw)>LIMIT: raise ValueError('oversized_file')
    tmp=path.with_name(path.name+'.'+uuid4().hex+'.tmp')
    with tmp.open('xb',buffering=0) as f:
        if f.write(raw)!=len(raw): raise OSError('short_write')
        os.fsync(f.fileno())
    # Windows rename refuses an existing destination. Preserve failed temp evidence.
    if path.exists(): raise FileExistsError(path)
    if os.name=='nt': tmp.rename(path)
    else:
        os.link(tmp,path); tmp.unlink()
    if read(path)[1]!=raw: raise OSError('readback_failed')
    return raw


def scope(path,run_root=OUT):
    base=canonical(run_root); path=canonical(path)
    if path.name!='challenge.json' or path.parent.parent!=base: raise ValueError('challenge_path')
    freeze,freeze_raw=read(base/'freeze.json')
    allowed=INTERACTIVE if freeze.get('revision')==6 else set(freeze.get('interactive',[])) if freeze.get('revision') in ('W2-A','W2-B','W2-C') else set()
    if path.parent.name not in allowed: raise ValueError('challenge_path')
    if not isinstance(freeze.get('run_id'),str): raise ValueError('run_scope')
    command,command_raw=read(path.parent/'command.json')
    if command.get('approval_file') is not True or command.get('run_id')!=freeze['run_id'] or command.get('label')!=path.parent.name or not isinstance(command.get('config_pin'),str): raise ValueError('command_scope')
    config=canonical(command['config'])
    if not config.is_relative_to(base) or digest(read(config)[1])!=command['config_pin']: raise ValueError('config_binding')
    return base,path.parent,freeze,command,digest(freeze_raw),digest(command_raw)


def current(path,run_root=OUT):
    base,root,freeze,command,fh,ch=scope(path,run_root)
    value,raw=read(path)
    keys={'schema','run_id','command','challenge_id','freeze_sha256','command_sha256','config_sha256','review','review_sha256','nonce','opened','deadline'}
    if (set(value)!=keys or type(value['schema']) is not int or value['schema']!=1 or value['run_id']!=freeze['run_id'] or value['command']!=root.name or value['freeze_sha256']!=fh or value['command_sha256']!=ch or value['config_sha256']!=command['config_pin'] or not re.fullmatch('[0-9a-f]{32}',value['challenge_id']) or not re.fullmatch('[0-9a-f]{8}',value['nonce']) or digest(encoded(value['review']))!=value['review_sha256'] or type(value['opened']) not in (int,float) or not math.isfinite(value['opened']) or value['deadline']!=value['opened']+30): raise ValueError('challenge_binding')
    return root,value,raw


def verify_frozen_sources(freeze,*,source_root=ROOT):
    sources=freeze.get('sources')
    if type(sources) is not dict or not sources: raise ValueError('source_inventory_missing')
    required=({'check_r2_w2b.py','r2_w2b_host.py','r2_w2b_submit.py','r2_w1_approval_file.py'} if freeze.get('revision')=='W2-B' else {'check_r2_w2a.py','r2_w2a_authority.py','r2_w2a_submit.py','r2_w1_approval_file.py'} if freeze.get('revision')=='W2-A' else {'check_r2_w1_approval_file.py','r2_w1_approval_file.py','r2_w1_submit_decision.py','check_r2_w1.py','r2_w1_workflow.py'})
    if freeze.get('revision')=='W2-C': required={'check_r2_w2c.py','r2_w2c_host.py','r2_w2c_submit.py','r2_w1_approval_file.py'}
    seen=set()
    for name,expected in sources.items():
        path=canonical(name)
        if not path.is_relative_to(canonical(source_root)) or not isinstance(expected,str) or not re.fullmatch('[0-9a-f]{64}',expected) or digest(path.read_bytes())!=expected: raise ValueError('source_binding')
        if path.parent==canonical(source_root/'scripts'): seen.add(path.name)
    if not required<=seen: raise ValueError('source_inventory_incomplete')


def display_receipt(root,challenge,raw,now):
    if not challenge['opened']<=now<challenge['deadline']: raise ValueError('display_deadline')
    return publish(root/'display-receipt.json',{'challenge_sha256':digest(raw),'review_sha256':challenge['review_sha256'],'displayed_at':now})


def check_display(root,challenge,raw,now):
    receipt,_=read(root/'display-receipt.json')
    if set(receipt)!={'challenge_sha256','review_sha256','displayed_at'} or receipt['challenge_sha256']!=digest(raw) or receipt['review_sha256']!=challenge['review_sha256'] or not challenge['opened']<=receipt['displayed_at']<=now<challenge['deadline']: raise ValueError('display_binding')
    return receipt


def submit(path,answer,*,run_root=OUT,source_root=ROOT,clock=time.monotonic,before_lock=None):
    root,c,raw=current(path,run_root)
    freeze,_=read(canonical(run_root)/'freeze.json')
    verify_frozen_sources(freeze,source_root=source_root)
    if before_lock is not None: before_lock(root)
    with decision_lock(root):
        now=clock()
        if (root/'consumed.json').exists() or (root/'review-terminal.json').exists() or (root/'decision.json').exists(): raise ValueError('review_unavailable')
        if current(path,run_root)[2]!=raw: raise ValueError('challenge_changed')
        check_display(root,c,raw,now)
        if answer!='n' and not re.fullmatch('[0-9a-f]{8}',answer): raise ValueError('decision_format')
        value={'schema':1,'challenge':c,'challenge_sha256':digest(raw),'decision':'deny' if answer=='n' else 'approve','answer':answer,'submitted_at':clock()}
        if value['submitted_at']>=c['deadline']: raise ValueError('submission_expired')
        publish(root/'decision.json',value)
        return value


def await_decision(root,review,nonce,expires,*,cancelled,run_root=OUT,clock=time.monotonic,sleep=time.sleep):
    root=canonical(root); path=root/'challenge.json'
    _,_,freeze,command,fh,ch=scope(path,run_root)
    c={'schema':1,'run_id':freeze['run_id'],'command':root.name,'challenge_id':uuid4().hex,'freeze_sha256':fh,'command_sha256':ch,'config_sha256':command['config_pin'],'review':review,'review_sha256':digest(encoded(review)),'nonce':nonce,'opened':expires-30,'deadline':expires}
    raw=publish(path,c); result='unresolved'; decision_hash=None
    try:
        while clock()<expires and not cancelled.is_set():
            if not (root/'decision.json').exists(): sleep(.01); continue
            try:
                now=clock(); receipt=check_display(root,c,raw,now)
                if current(path,run_root)[2]!=raw: raise ValueError('challenge_changed')
                d,dr=read(root/'decision.json'); decision_hash=digest(dr)
                if set(d)!={'schema','challenge','challenge_sha256','decision','answer','submitted_at'} or type(d['schema']) is not int or d['schema']!=1 or encoded(d['challenge'])!=raw or d['challenge_sha256']!=digest(raw) or not receipt['displayed_at']<=d['submitted_at']<=now<expires: raise ValueError('decision_binding')
                answer=d['answer']
                if not (d['decision']=='deny' and answer=='n' or d['decision']=='approve' and isinstance(answer,str) and re.fullmatch('[0-9a-f]{8}',answer)): raise ValueError('decision_format')
                result='approved' if d['decision']=='approve' and answer==nonce else 'denied'
                if clock()>=expires or cancelled.is_set(): result='expired_or_cancelled'; return ''
                publish(root/'consumed.json',{'challenge_sha256':digest(raw),'decision_sha256':decision_hash,'outcome':result,'consumed_at':clock()})
                if clock()>=expires or cancelled.is_set(): result='expired_or_cancelled'; return ''
                return answer if result=='approved' else ''
            except (ValueError,TypeError,KeyError,OSError): result='refused'; return ''
        result='cancelled' if cancelled.is_set() else 'expired'; return ''
    finally:
        # Failure to durably record the terminal decision raises, denying authority.
        with decision_lock(root):
            publish(root/'review-terminal.json',{'challenge_sha256':digest(raw),'decision_sha256':decision_hash,'outcome':result,'at':clock()})
