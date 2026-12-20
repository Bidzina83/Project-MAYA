"""Source-only input contract tests; no native host, console, DB or network."""
import json
from pathlib import Path
import sys
from threading import Event

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from r2_w1_manual_input import prompt_info, read_manual, discard_console_input, release_process_handle
import pytest
from types import SimpleNamespace


def exercise(tmp_path, *, answer='', early=False, bad_ack=False, no_ack=False, displays=None):
    code='1234abcd'; deadline=130.0
    raw=b'{"scope":{},"deadline":130.0}\r\nType 1234abcd to approve or n to deny (30 seconds).\r\n'
    (tmp_path/'console.txt').write_bytes(raw); info=prompt_info(raw)
    now=[100.0]; queued=list(answer) if early else []; opened=[]
    if not no_ack:
        (tmp_path/'display-receipt.json').write_text(json.dumps({'review_sha256':info['review_sha256'],'prompt_sha256':'wrong' if bad_ack else info['prompt_sha256'],'displayed_at':100.0}))
    def sleep(seconds): now[0]+=max(seconds,.1)
    def announce(*a,**kw):
        if displays is not None: displays.append(a[0])
        if a[0]=='Review displayed. Enter your decision now.':
            opened.append(True); queued.extend(answer if not early else '')
    result=read_manual(tmp_path,deadline,kbhit=lambda:bool(queued),getwch=lambda:queued.pop(0),cancelled=Event(),clock=lambda:now[0],sleep=sleep,announce=announce)
    return result,json.loads((tmp_path/'manual-input.json').read_bytes()),opened


def test_current_code(tmp_path):
    answer,evidence,opened=exercise(tmp_path,answer='1234abcd\r')
    assert answer=='1234abcd' and evidence['decision']=='approved' and evidence['input_count']==9 and opened


def test_denial(tmp_path):
    answer,evidence,_=exercise(tmp_path,answer='n\r')
    assert answer=='n' and evidence['decision']=='denied'


def test_stale_code(tmp_path):
    answer,evidence,_=exercise(tmp_path,answer='deadbeef\r')
    assert answer=='deadbeef' and evidence['decision']=='denied'


def test_buffered_code_never_approves(tmp_path):
    answer,evidence,opened=exercise(tmp_path,answer='1234abcd\r',early=True)
    assert answer=='' and evidence['decision']=='early_input_refused' and not opened and evidence['early_input_count']==9


def test_missing_display_receipt_expires(tmp_path):
    answer,evidence,opened=exercise(tmp_path,no_ack=True)
    assert answer=='' and evidence['decision']=='expired' and not opened


def test_bad_receipt_never_approves(tmp_path):
    answer,evidence,opened=exercise(tmp_path,bad_ack=True,answer='1234abcd\r')
    assert answer=='' and evidence['decision']=='display_receipt_refused' and not opened


def test_no_input_expiry(tmp_path):
    answer,evidence,opened=exercise(tmp_path)
    assert answer=='' and evidence['decision']=='expired' and evidence['input_count']==0 and opened and evidence['decision_at']>=130


def test_native_review_prompt():
    raw=b'{"actor":"synthetic","payload":{}}\nW1_REVIEW_OPEN=100.000000000\nType 1234abcd to approve or n to deny (30 seconds).\n'
    assert prompt_info(raw)['deadline']==130


def test_unused_following_code_is_discarded(tmp_path):
    answer,evidence,_=exercise(tmp_path,answer='n\r1234abcd\r')
    assert answer=='n' and evidence['decision']=='denied'
    assert evidence['input_count']==2 and evidence['unused_input_count']==9 and evidence['input_buffer_empty']


def test_between_commands_discard_cannot_return_authority():
    queued=list('1234abcd\r')
    result=discard_console_input(kbhit=lambda:bool(queued),getwch=lambda:queued.pop(0))
    assert result=={'discarded':9,'empty':True} and not queued


def test_continuous_input_is_bounded_and_unresolved():
    assert discard_console_input(kbhit=lambda:True,getwch=lambda:'a',limit=4)=={'discarded':4,'empty':False}


def test_exact_process_handle_is_released_after_exit():
    class Handle:
        closed=False
        calls=0
        def Close(self): self.closed=True; self.calls+=1
    handle=Handle(); process=SimpleNamespace(returncode=0,_handle=handle)
    assert release_process_handle(process) is True and handle.closed and handle.calls==1


def test_unobserved_exit_does_not_release_handle():
    process=SimpleNamespace(returncode=None,_handle=None)
    with pytest.raises(RuntimeError,match='process_exit_unobserved'): release_process_handle(process)


def test_failed_handle_close_is_not_success():
    class Handle:
        closed=False
        def Close(self): raise OSError('fixture close failure')
    with pytest.raises(OSError,match='fixture close failure'): release_process_handle(SimpleNamespace(returncode=0,_handle=Handle()))


def test_handle_without_closed_state_fails():
    class Handle:
        closed=False
        def Close(self): pass
    with pytest.raises(RuntimeError,match='process_handle_unclosed'): release_process_handle(SimpleNamespace(returncode=0,_handle=Handle()))


def test_visible_edit_and_submission(tmp_path):
    displays=[]
    answer,evidence,_=exercise(tmp_path,answer='1234abce\bd\r',displays=displays)
    assert answer=='1234abcd' and evidence['decision']=='approved'
    assert '[30s remaining] Decision: 1234abce' in displays
    assert displays.count('[30s remaining] Decision: 1234abc')==2
    assert '[30s remaining] Decision: 1234abcd' in displays


def test_countdown_does_not_extend_expiry(tmp_path):
    displays=[]
    answer,evidence,_=exercise(tmp_path,displays=displays)
    assert answer=='' and evidence['decision']=='expired' and evidence['input_count']==0
    assert '[30s remaining] Decision: ' in displays and '[01s remaining] Decision: ' in displays
    assert 130<=evidence['decision_at']<130.2


def test_buffered_input_not_echoed(tmp_path):
    displays=[]
    answer,evidence,_=exercise(tmp_path,answer='1234abcd\r',early=True,displays=displays)
    assert answer=='' and evidence['decision']=='early_input_refused' and not displays
