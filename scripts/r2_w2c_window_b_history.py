"""Read-only evidence binding for the separate Window B qualification."""
from pathlib import Path

from project_maya.memory.r2_recovery import sha, read
from r2_w2c_q01_history_v2 import pinned_json, verify_inventory
from r2_w2c_completion_history import verify_prior, ACCEPTED
from r2_w2c_cases import IDS

ROOT=Path(__file__).resolve().parents[1]; DOC=ROOT/'docs/architecture'; BUILD=ROOT/'.codex-build'
PARENT='9e0b91b074ba240e29ea6723ecff8f216fd3c07ccd4476dedba659927fb486aa'
CHANGED={'scripts/r2_w2c_submit.py','scripts/r2_w1_approval_file.py','scripts/check_r2_w2c.py'}
RUNS=(('r2-w2c-continuation-1','57009951f2b832c4259f306828d798a85e62d52966aa6566b0dfb76dfbb3afc6',119),('r2-w2c-remaining-2','2f8483f4c64c7f5176b1bd4a9383d9f6faa1a15ec7a1735042551e99a4bf2efc',40),('r2-w2c-completion-data-2','9612610628f09f8c121685242667293778f3928eac7e587d7f87086eb56332ce',6))


def verify_history():
    assert verify_prior()==ACCEPTED
    parent=pinned_json(DOC/'maya_r2_w2c_gate_continuation_source_freeze.json',PARENT)
    archive=BUILD/'r2-w2c-before-window-b-qualification'
    assert sha(archive/'docs/architecture/maya_r2_w2c_gate_continuation_source_freeze.json')==PARENT
    verify_inventory(archive,parent['files'],count=150)
    assert all(sha(ROOT/p)==h for p,h in parent['files'].items() if p not in CHANGED),'qualified_source_changed'
    for folder,name,pin,count in (
        ('r2-w2c-continuation-before-protocol-correction','maya_r2_w2c_continuation_source_freeze.json','681ccdf96d6c6a710201f664351373b1d1823533a39801bffe200f492ed5a22b',141),
        ('r2-w2c-gate-before-manual-continuation','maya_r2_w2c_gate_source_freeze.json','524c3bed5319dcc8e29354fb3b4636c5bda30b5bcceec1a27af50bf7d93c7849',144)):
        archived=BUILD/folder
        manifest=pinned_json(archived/'docs/architecture'/name,pin)
        verify_inventory(archived,manifest['files'],count=count)
    for name,pin,count in RUNS:
        root=BUILD/name; result=pinned_json(root/'results.json',pin)
        verify_inventory(root,result['evidence'],count=count)
        if name=='r2-w2c-continuation-1':
            assert result['passed'] is True and result['failure'] is None and not result['not_passed']
            assert [row['id'] for row in result['controls']]==['R3-Q08','R3-Q09','R3-Q10']
        elif name=='r2-w2c-remaining-2':
            assert [row['id'] for row in result['controls']]==[f'R3-Q{i:02}' for i in range(2,8)] and all(row['passed'] for row in result['controls'])
            assert result['passed'] is False and result['not_passed']==['R3-Q08','R3-Q09','R3-Q10']
        else: assert result['passed']==[f'F{i:02}' for i in range(1,7)] and result['failure'] is None
    old=BUILD/'r2-w2c-completion-3'; index=pinned_json(DOC/'maya_r2_w2c_gate_prefix_evidence.json','11abfc123c7eeb3cd0e7f35389fb49f427d23cbad0a2cec0e341a557a04ca98d')
    result=pinned_json(old/'results.json','1886619ca83fdcba215f2d30ce8de456d7029905b0d6964a019e40caab1c505f')
    assert result['passed']==index['accepted_ids']==IDS[:74] and result['not_passed']==IDS[74:] and result['complete'] is False and result['failure']['case']=='C05a'
    verify_inventory(old,index['evidence'],count=75)
    total=0
    for name,pin in index['evidence'].items():
        record=pinned_json(old/name,pin); verify_inventory(old,record['files']); total+=len(record['files'])
    assert total==12700
    assert sha(old/'freeze.json')=='2695c1176d1cb67b38525f1b35e22d23861acfbebfc3234ed6201b5b49d5de57'
    assert sha(DOC/'maya_r2_w2c_gate_approval.json')=='d1795c5a396d881ba89aa614cd6771c02a88326656e1a5b670c6d67bbf92a311'
    failed=BUILD/'r2-w2c-gate-continuation-1'; terminal=pinned_json(failed/'results.json','b6bb1ceaa4de37c507b803db2329ba0b4b16413615771072be4ff1ab2b2ac9a7')
    assert terminal['complete'] is False and terminal['consolidated_passed']==IDS[:74] and not terminal['passed'] and terminal['failure']=={'case':'C05a','reason':'approval_expired','type':'AssertionError'}
    evidence=pinned_json(failed/'C05a-evidence.json','5c5259eef251bcb16772fbcd6006f10eab777495bf345d1a60f3d3f5f0217bde')
    verify_inventory(failed,evidence['files'],count=56)
    assert sha(failed/'freeze.json')=='04199f2dcf5c803b6d766ddac738b43930d88ad2f0caf4e0590e8f9e3e702227'
    assert sha(DOC/'maya_r2_w2c_gate_continuation_approval.json')=='48e8a00a2e0604f95172e35c47754ef256e3b93542f89682ffac1d0bdf65e15a'
    for root in (old/'C05a-003-bind',failed/'C05a-003-bind'):
        review=read(root/'review-terminal.json'); runner=read(root/'runner.json'); report=read(root/'report.json'); challenge=read(root/'challenge.json')
        assert review['outcome']=='expired' and review['decision_sha256'] is None and not (root/'decision.json').exists()
        assert runner['exit']==2 and not runner['forced'] and runner['handle_closed'] and runner['capture_closed'] and runner['closed_at']<=challenge['opened']+45
        assert report['reason']=='approval_expired' and report['operation_id'] is None and report['cleanup_verified'] and not any(x['event'] in ('bind_commit','bind_commit_attempt') for x in report['trace'])
    return {'accepted_prefix_ids':IDS[:74],'prefix_evidence_count':12700,'failed_continuation_evidence_count':56,'q01':ACCEPTED,'prior_qualification_pins':{name:pin for name,pin,_ in RUNS},'historical_failed_attempts':2}
