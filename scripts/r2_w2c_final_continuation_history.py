"""Bind the accepted Window B results to the final 20-case continuation."""
from project_maya.memory.r2_recovery import read, sha
from r2_w2c_q01_history_v2 import pinned_json, verify_inventory
from r2_w2c_window_b_history import verify_history
from r2_w2c_window_b_scope import QUAL, QUAL_FREEZE, QUAL_APPROVAL, ROOT


SOURCE_PIN='880e9eec23990ab24cc715fe337dd96a65ac826d9598777b63fd900da2640387'
FIRST_PIN='303d468507cedc129e90f759ae893d9d60aebff585133e9793c4825e4d046447'
RESULT_PIN='848e39d2ba11ba02bae3decaa759654fe72a31032193e2ca5bf1336f01f1a10e'
APPROVAL_PIN='ee88e6cd8b629b842e6d77fda0f6da00e5b77b5b2dc423a55c915e0ebc2dcf57'
IDS=[f'BQ{i:02}' for i in range(1,7)]
BUILD=ROOT/'.codex-build'


def verify_accepted_window_b(provenance):
    frozen=pinned_json(QUAL_FREEZE,SOURCE_PIN)
    archive=BUILD/'r2-w2c-before-final-continuation'
    assert sha(archive/QUAL_FREEZE.relative_to(ROOT))==SOURCE_PIN
    verify_inventory(archive,frozen['files'],count=157)
    # Only the gate runner changes after the six-control qualification.
    assert all(sha(ROOT/p)==h for p,h in frozen['files'].items() if p!='scripts/check_r2_w2c.py'),'qualified_source_changed'
    assert sha(QUAL_APPROVAL)==APPROVAL_PIN and read(QUAL_APPROVAL)=={'approved':True,'source_freeze_sha256':SOURCE_PIN}
    history=verify_history()
    prior=pinned_json(BUILD/'r2-w2c-continuation-1/results.json',history['prior_qualification_pins']['r2-w2c-continuation-1'])
    assert prior['runtime']==provenance,'qualified_runtime_changed'
    for root,pin,count in ((BUILD/'r2-w2c-window-b-qualification-1-first-run',FIRST_PIN,21),(QUAL,RESULT_PIN,79)):
        result=pinned_json(root/'results.json',pin)
        verify_inventory(root,result['evidence'],count=count)
        assert {str(p.relative_to(root)) for p in root.rglob('*') if p.is_file()}==set(result['evidence'])|{'results.json'},'qualification_evidence_inventory'
        assert result['source_freeze_sha256']==SOURCE_PIN and result['history']==history,'qualification_history_binding'
        if root!=QUAL:
            assert result['passed']==['BQ01'] and result['not_passed']==IDS[1:] and result['failure']=={'id':'BQ02','reason':'operator_helper_transcript','type':'AssertionError'}
        else:
            assert result['passed']==IDS and result['not_passed']==[] and result['failure'] is None,'window_b_not_accepted'
    from r2_w2c_gate_prefix import RESULT_PIN as PREFIX_RESULT, EVIDENCE_PIN as PREFIX_INDEX
    prefix={'result_sha256':PREFIX_RESULT,'evidence_index_sha256':PREFIX_INDEX,'accepted_ids':history['accepted_prefix_ids'],'historical_failed_id':'C05a','evidence_count':history['prefix_evidence_count']}
    return {'source_freeze_sha256':SOURCE_PIN,'first_result_sha256':FIRST_PIN,'accepted_result_sha256':RESULT_PIN,'accepted_ids':IDS,'history':history,'accepted_prefix':prefix}
