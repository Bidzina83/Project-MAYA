"""Read-only binding of the accepted 74-case prefix and retained C05a failure."""
from pathlib import Path

from project_maya.memory.r2_recovery import read, sha, digest, encoded
from r2_w2c_q01_history_v2 import pinned_json, verify_inventory
from r2_w2c_cases import IDS

ROOT=Path(__file__).resolve().parents[1]; DOC=ROOT/'docs/architecture'
OLD=ROOT/'.codex-build/r2-w2c-completion-3'
SOURCE_PIN='524c3bed5319dcc8e29354fb3b4636c5bda30b5bcceec1a27af50bf7d93c7849'
RESULT_PIN='1886619ca83fdcba215f2d30ce8de456d7029905b0d6964a019e40caab1c505f'
EVIDENCE_PIN='11abfc123c7eeb3cd0e7f35389fb49f427d23cbad0a2cec0e341a557a04ca98d'
RUN_PIN='2695c1176d1cb67b38525f1b35e22d23861acfbebfc3234ed6201b5b49d5de57'
APPROVAL_PIN='d1795c5a396d881ba89aa614cd6771c02a88326656e1a5b670c6d67bbf92a311'


def verify_prefix():
    source=pinned_json(DOC/'maya_r2_w2c_gate_source_freeze.json',SOURCE_PIN)
    archive=ROOT/'.codex-build/r2-w2c-gate-before-manual-continuation'
    assert sha(archive/'docs/architecture/maya_r2_w2c_gate_source_freeze.json')==SOURCE_PIN
    verify_inventory(archive,source['files'],count=144)
    assert all(sha(ROOT/p)==h for p,h in source['files'].items() if p not in ('scripts/check_r2_w2c.py','scripts/r2_w1_approval_file.py')),'accepted_product_source_changed'
    approval=DOC/'maya_r2_w2c_gate_approval.json'
    assert sha(approval)==APPROVAL_PIN and read(approval)=={'approved':True,'source_freeze_sha256':SOURCE_PIN},'prefix_approval'
    run=pinned_json(OLD/'freeze.json',RUN_PIN)
    assert run['revision']=='W2-C' and run['sources']=={str(ROOT/p):h for p,h in source['files'].items()},'prefix_run_binding'
    result=pinned_json(OLD/'results.json',RESULT_PIN)
    assert result=={'complete':False,'integrity_verified':True,'passed':IDS[:74],'observed_passes':IDS[:74],'not_passed':IDS[74:],'failure':{'case':'C05a','reason':"'result'",'type':'KeyError'}},'prefix_result'
    index=pinned_json(DOC/'maya_r2_w2c_gate_prefix_evidence.json',EVIDENCE_PIN)
    assert index['prior_result_sha256']==RESULT_PIN and index['accepted_ids']==IDS[:74] and index['failed_id']=='C05a','prefix_index'
    assert set(index['evidence'])=={i+'-evidence.json' for i in IDS[:75]},'prefix_evidence_ids'
    verify_inventory(OLD,index['evidence'],count=75)
    total=0
    for name,pin in index['evidence'].items():
        manifest=pinned_json(OLD/name,pin); cid=name.removesuffix('-evidence.json')
        assert manifest['id']==cid and all(Path(p).parts[0].startswith(cid+'-') for p in manifest['files']),'prefix_case_scope'
        verify_inventory(OLD,manifest['files']); total+=len(manifest['files'])
    assert total==12700,'prefix_evidence_count'
    root=OLD/'C05a-003-bind'; challenge=read(root/'challenge.json'); terminal=read(root/'review-terminal.json'); runner=read(root/'runner.json'); rep=read(root/'report.json')
    assert terminal['outcome']=='expired' and terminal['decision_sha256'] is None and terminal['challenge_sha256']==digest(encoded(challenge)) and terminal['at']>=challenge['deadline'] and not (root/'decision.json').exists(),'prefix_expiry'
    assert challenge['deadline']==challenge['opened']+30 and runner['notification']<=challenge['opened']+34 and runner['closed_at']<=challenge['opened']+45 and runner['exit']==2 and not runner['forced'] and runner['handle_closed'] and runner['capture_closed'],'prefix_cleanup'
    assert rep['reason']=='approval_expired' and rep['cleanup_verified'] and rep['operation_id'] is None and 'result' not in rep and not rep['forbidden_attempts'] and not any(e['event'] in ('bind_commit','bind_commit_attempt') for e in rep['trace']),'prefix_no_effect'
    assert not any((OLD/(cid+'-fixture')).exists() for cid in IDS[75:]),'prefix_unexpected_case'
    return {'result_sha256':RESULT_PIN,'evidence_index_sha256':EVIDENCE_PIN,'accepted_ids':IDS[:74],'historical_failed_id':'C05a','evidence_count':total}
