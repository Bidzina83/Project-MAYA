"""Bind accepted, unchanged Revision 2 evidence without executing its runners."""
from pathlib import Path

from r2_w2c_completion_history import verify_prior, ACCEPTED
from r2_w2c_q01_history_v2 import pinned_json, verify_inventory
from project_maya.memory.r2_recovery import sha, read

ROOT=Path(__file__).resolve().parents[1]; DOC=ROOT/'docs/architecture'
OLD=ROOT/'.codex-build/r2-w2c-remaining-2'
DATA=ROOT/'.codex-build/r2-w2c-completion-data-2'
PARENT_SHA='2ba4e9afcf198dd08e9493fe10de3c210ea3c7bb023c77c5c1f4ab45f290a5bc'
DATA_SHA='9612610628f09f8c121685242667293778f3928eac7e587d7f87086eb56332ce'
OLD_SHA='2f8483f4c64c7f5176b1bd4a9383d9f6faa1a15ec7a1735042551e99a4bf2efc'
APPROVAL_SHA='bd6fb271c18eb09a9574363be4f559957b7c321f309d1f558a4f50676c154775'
PRIOR_IDS=[f'R3-Q{i:02}' for i in range(2,8)]
REMAINING_IDS=['R3-Q08','R3-Q09','R3-Q10']
CHANGED={'scripts/r2_w2c_host.py','scripts/check_r2_w2c_readonly.py','scripts/check_r2_w2c.py','scripts/r2_w2c_completion_history.py','scripts/r2_w1_approval_file.py'}


def verify_accepted(provenance):
    assert verify_prior()==ACCEPTED
    parent=pinned_json(DOC/'maya_r2_w2c_completion_source_freeze_v2.json',PARENT_SHA)
    assert len(parent['files'])==135
    for path,expected in parent['files'].items():
        if path not in CHANGED: assert sha(ROOT/path)==expected,'qualified_mechanism_changed:'+path
    for name in ('completion_data_approval_v2','remaining_approval_v2'):
        path=DOC/('maya_r2_w2c_'+name+'.json')
        assert sha(path)==APPROVAL_SHA and read(path)=={'approved':True,'source_freeze_sha256':PARENT_SHA},'prior_approval'
    data=pinned_json(DATA/'results.json',DATA_SHA)
    assert data['source_freeze_sha256']==PARENT_SHA and data['q01']==ACCEPTED and data['failure'] is None and data['passed']==[f'F{i:02}' for i in range(1,7)],'accepted_data'
    verify_inventory(DATA,data['evidence'],count=6)
    data_mapping=pinned_json(DOC/'maya_r2_w2c_completion_data_mapping_v2.json',parent['files']['docs/architecture/maya_r2_w2c_completion_data_mapping_v2.json'])
    for control in data_mapping['controls']:
        assert read(DATA/(control['id']+'.json'))=={'control':control,'passed':True},'accepted_data_row'
    prior=pinned_json(OLD/'results.json',OLD_SHA)
    assert prior['source_freeze_sha256']==PARENT_SHA and prior['runtime']==provenance and prior['q01']==ACCEPTED and prior['pure_data_sha256']==DATA_SHA,'prior_binding'
    assert prior['passed'] is False and prior['failure']['id']=='R3-Q08' and prior['failure']['error']=='FileNotFoundError' and prior['not_passed']==REMAINING_IDS,'prior_stop'
    assert [row['id'] for row in prior['controls']]==PRIOR_IDS,'prior_inventory'
    verify_inventory(OLD,prior['evidence'],count=40)
    for row in prior['controls']:
        assert row['passed'] is True and read(OLD/(row['id']+'.json'))==row,'prior_row'
    failed=read(OLD/'R3-Q08.json'); assert failed['passed'] is False and failed['failure']==prior['failure'],'prior_failure'
    root=OLD/'R3-Q08/admission/Q08-admission-001-initialize'
    runner=read(root/'runner.json')
    assert runner['exit']==1 and runner['forced'] is False and runner['handle_closed'] is True and runner['capture_closed'] is True,'prior_exit'
    assert b'ActionDeniedError: record_format' in (root/'stderr.txt').read_bytes() and not (root/'report.json').exists(),'prior_failure_boundary'
    assert not (OLD/'R3-Q09').exists() and not (OLD/'R3-Q10').exists(),'unexpected_prior_execution'
    return {'source_freeze_sha256':PARENT_SHA,'pure_data_sha256':DATA_SHA,'prior_results_sha256':OLD_SHA,'accepted_prior_ids':PRIOR_IDS,'prior_failed_id':'R3-Q08'}
