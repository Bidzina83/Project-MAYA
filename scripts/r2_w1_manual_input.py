"""Manual W1 input: display acknowledgement is not approval authority."""
import hashlib
import json
import math
import re
import time
from pathlib import Path


def discard_console_input(*, kbhit, getwch, limit=1024):
    """Discard, never interpret, pending characters; bound continuous input."""
    count=0
    while count<limit and kbhit():
        getwch(); count+=1
    return {'discarded':count,'empty':not kbhit()}


def release_process_handle(process):
    """Release the exact Windows Popen-owned handle after observing exit."""
    if process.returncode is None: raise RuntimeError('process_exit_unobserved')
    handle=process._handle
    handle.Close()
    if not handle.closed: raise RuntimeError('process_handle_unclosed')
    return True


def prompt_info(raw):
    lines=raw.splitlines()
    if len(lines)<2: raise ValueError('missing_review')
    match=re.fullmatch(rb'Type ([0-9a-f]{8}) to approve or n to deny \(30 seconds\)\.',lines[-1])
    if not match: raise ValueError('missing_prompt')
    if lines[-2].startswith(b'W1_REVIEW_OPEN=') and len(lines)<3: raise ValueError('missing_review')
    review_line=lines[-2] if not lines[-2].startswith(b'W1_REVIEW_OPEN=') else lines[-3]
    review=json.loads(review_line)
    deadline=review.get('deadline') if 'scope' in review else None
    if deadline is None:
        deadline=float(lines[-2].split(b'=',1)[1])+30
    return {'nonce':match[1].decode(),'deadline':deadline,'review_sha256':hashlib.sha256(review_line).hexdigest(),'prompt_sha256':hashlib.sha256(lines[-1]).hexdigest()}


def read_manual(root, expires, *, kbhit, getwch, cancelled, clock=time.monotonic, sleep=time.sleep, announce=print):
    """Use the real host console only; acknowledgement carries no decision."""
    root=Path(root); info=prompt_info((root/'console.txt').read_bytes())
    if abs(info['deadline']-expires)>0.000001: raise ValueError('review_deadline_mismatch')
    info['deadline']=expires
    evidence={**{k:v for k,v in info.items() if k!='nonce'},'input_count':0,'early_input_count':0,'decision':'unresolved'}
    chars=[]
    last_display=None
    def display():
        nonlocal last_display
        seconds=max(0,math.ceil(expires-clock()))
        current=(seconds,''.join(chars))
        if current!=last_display:
            # Whole lines are displayed by the parent's ordinary output reader.
            # Show only the editable approval text, never discarded keystrokes.
            announce(f'[{seconds:02d}s remaining] Decision: {current[1]}',flush=True)
            last_display=current
    def early():
        while kbhit():
            getwch(); evidence['early_input_count']+=1
            if evidence['early_input_count']>=64: break
        return evidence['early_input_count']>0
    def finish(decision,answer=''):
        evidence.update(decision=decision,decision_at=clock(),answer_sha256=hashlib.sha256(answer.encode()).hexdigest())
        return answer
    try:
        ack=root/'display-receipt.json'
        while clock()<expires and not cancelled.is_set():
            if early(): return finish('early_input_refused')
            if ack.is_file():
                observed=json.loads(ack.read_bytes())
                if (observed.get('prompt_sha256')!=info['prompt_sha256'] or observed.get('review_sha256')!=info['review_sha256'] or not expires-30<=observed.get('displayed_at',-1)<expires):
                    return finish('display_receipt_refused')
                if early(): return finish('early_input_refused')
                evidence['displayed_at']=observed['displayed_at']; evidence['input_open']=clock()
                announce('Review displayed. Enter your decision now.',flush=True)
                display()
                break
            sleep(.01)
        else: return finish('cancelled' if cancelled.is_set() else 'expired')
        while clock()<expires and not cancelled.is_set():
            display()
            if not kbhit(): sleep(.01); continue
            char=getwch(); evidence['input_count']+=1
            evidence.setdefault('first_input_at',clock())
            if clock()>=expires: return finish('expired')
            if char in ('\r','\n'):
                answer=''.join(chars).strip()
                return finish('approved' if answer==info['nonce'] else 'denied',answer)
            if char=='\x03': cancelled.set(); return finish('cancelled')
            if char=='\b':
                if chars: chars.pop()
            elif len(chars)<8 and char.lower() in '0123456789abcdefn': chars.append(char)
            else: return finish('invalid_input')
            display()
        return finish('cancelled' if cancelled.is_set() else 'expired')
    finally:
        unused=discard_console_input(kbhit=kbhit,getwch=getwch)
        evidence['unused_input_count']=unused['discarded']
        evidence['input_buffer_empty']=unused['empty']
        with (root/'manual-input.json').open('x',encoding='utf-8') as stream: json.dump(evidence,stream,sort_keys=True)
