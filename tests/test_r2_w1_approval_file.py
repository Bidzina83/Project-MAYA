"""Source-only local approval fixtures; no workflow or provider execution."""
from pathlib import Path
import sys
from threading import Event
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import r2_w1_approval_file as a


def fixture(tmp_path):
    root=tmp_path/'W03'; root.mkdir()
    scripts=tmp_path/'scripts'; scripts.mkdir(); sources={}
    for name in ('check_r2_w1_approval_file.py','r2_w1_approval_file.py','r2_w1_submit_decision.py','check_r2_w1.py','r2_w1_workflow.py'):
        p=scripts/name; p.write_bytes(b'# fixture\n'); sources[str(p)]=a.digest(p.read_bytes())
    a.publish(tmp_path/'freeze.json',{'revision':6,'run_id':'fixture','sources':sources})
    config=tmp_path/'config.json'; raw=a.publish(config,{'actor':'synthetic'})
    a.publish(root/'command.json',{'approval_file':True,'run_id':'fixture','label':'W03','config_pin':a.digest(raw),'config':str(config)})
    return root


@pytest.mark.parametrize('mode,expected', [('approve','approved'),('deny','denied'),('stale','denied'),('malformed','refused'),('foreign','refused'),('early','refused'),('expired','expired'),('missing','expired'),('cancel','cancelled'),('changed','refused'),('duplicate','approved'),('consume_failure','refused')])
def test_decision_controls(tmp_path,monkeypatch,mode,expected):
    root=fixture(tmp_path); now=[100.0]; cancelled=Event(); sent=[]
    def clock(): return now[0]
    def sleep(_):
        if not sent:
            sent.append(True); _,c,raw=a.current(root/'challenge.json',tmp_path)
            if mode=='cancel': cancelled.set(); return
            if mode=='missing': now[0]=130; return
            if mode!='early': a.display_receipt(root,c,raw,clock())
            if mode=='expired':
                now[0]=130
                with pytest.raises(ValueError): a.submit(root/'challenge.json','1234abcd',run_root=tmp_path,source_root=tmp_path,clock=clock)
                return
            if mode in ('malformed','foreign','early'):
                if mode=='malformed': (root/'decision.json').write_bytes(b'{'); return
                value={'schema':1,'challenge':c,'challenge_sha256':a.digest(raw),'decision':'approve','answer':'1234abcd','submitted_at':clock()}
                if mode=='foreign': value['challenge_sha256']='wrong'
                a.publish(root/'decision.json',value); return
            if mode=='consume_failure':
                original=a.publish
                def fail(path,value):
                    if path.name=='consumed.json': raise OSError('fixture failure')
                    return original(path,value)
                monkeypatch.setattr(a,'publish',fail)
            a.submit(root/'challenge.json','n' if mode=='deny' else 'deadbeef' if mode=='stale' else '1234abcd',run_root=tmp_path,source_root=tmp_path,clock=clock)
            if mode=='duplicate':
                with pytest.raises(ValueError): a.submit(root/'challenge.json','n',run_root=tmp_path,source_root=tmp_path,clock=clock)
            if mode=='changed': (root/'challenge.json').write_bytes(b'{}')
        now[0]+=.01
    result=a.await_decision(root,{'actor':'synthetic'},'1234abcd',130,cancelled=cancelled,run_root=tmp_path,clock=clock,sleep=sleep)
    terminal,_=a.read(root/'review-terminal.json'); assert terminal['outcome']==expected
    assert result==('1234abcd' if expected=='approved' else '')
    if expected in ('approved','denied'): assert a.read(root/'consumed.json')[0]['outcome']==expected
    else: assert not (root/'consumed.json').exists()
    with pytest.raises((ValueError,KeyError)): a.submit(root/'challenge.json','1234abcd',run_root=tmp_path,source_root=tmp_path,clock=clock)


def test_wrong_path_refused(tmp_path):
    fixture(tmp_path)
    with pytest.raises(ValueError,match='challenge_path'): a.scope(tmp_path/'W05'/'challenge.json',tmp_path)


def test_wrong_run_refused(tmp_path):
    root=fixture(tmp_path); (root/'command.json').write_bytes(a.encoded({'approval_file':True,'run_id':'foreign','label':'W03'}))
    with pytest.raises(ValueError,match='command_scope'): a.scope(root/'challenge.json',tmp_path)


def test_publish_never_replaces(tmp_path):
    p=tmp_path/'record.json'; original=a.publish(p,{'one':1})
    with pytest.raises(FileExistsError): a.publish(p,{'one':2})
    assert p.read_bytes()==original


def test_changed_config_refused(tmp_path):
    root=fixture(tmp_path); (tmp_path/'config.json').write_bytes(a.encoded({'actor':'changed'}))
    with pytest.raises(ValueError,match='config_binding'): a.scope(root/'challenge.json',tmp_path)


def test_changed_frozen_source_refused(tmp_path):
    fixture(tmp_path); freeze,_=a.read(tmp_path/'freeze.json')
    (tmp_path/'scripts'/'r2_w1_submit_decision.py').write_bytes(b'# changed\n')
    with pytest.raises(ValueError,match='source_binding'): a.verify_frozen_sources(freeze,source_root=tmp_path)


def test_incomplete_source_inventory_refused(tmp_path):
    fixture(tmp_path); freeze,_=a.read(tmp_path/'freeze.json'); freeze['sources'].pop(str(tmp_path/'scripts'/'r2_w1_workflow.py'))
    with pytest.raises(ValueError,match='source_inventory_incomplete'): a.verify_frozen_sources(freeze,source_root=tmp_path)


def test_terminal_wins_publication_race(tmp_path,monkeypatch):
    from contextlib import contextmanager
    root=fixture(tmp_path); now=[100.0]; sent=[]; real_lock=a.decision_lock
    def sleep(_):
        if not sent:
            sent.append(True); _,c,raw=a.current(root/'challenge.json',tmp_path); a.display_receipt(root,c,raw,100)
            @contextmanager
            def race(path):
                with real_lock(path):
                    a.publish(root/'review-terminal.json',{'outcome':'expired'}); yield
            monkeypatch.setattr(a,'decision_lock',race)
            with pytest.raises(ValueError,match='review_unavailable'): a.submit(root/'challenge.json','1234abcd',run_root=tmp_path,source_root=tmp_path,clock=lambda:100)
            assert not (root/'decision.json').exists()
            monkeypatch.setattr(a,'decision_lock',real_lock)
            now[0]=130
    # Pre-existing terminal record intentionally makes the host's final write fail closed.
    with pytest.raises(FileExistsError): a.await_decision(root,{},'1234abcd',130,cancelled=Event(),run_root=tmp_path,clock=lambda:now[0],sleep=sleep)
    assert not (root/'consumed.json').exists()


def test_decision_lock_excludes_concurrent_writer(tmp_path):
    from threading import Thread
    root=fixture(tmp_path); observed=[]
    def contender():
        try:
            with a.decision_lock(root,seconds=.03): observed.append('entered')
        except TimeoutError: observed.append('refused')
    with a.decision_lock(root):
        thread=Thread(target=contender); thread.start(); thread.join(timeout=1)
        assert not thread.is_alive() and observed==['refused']
    with a.decision_lock(root): pass
