"""Verify retained bytes; accepted Q01 mechanism is not a passing run."""
from r2_w2c_q01_history_v2 import verify_prior as verify_previous, pinned_json, verify_inventory
from project_maya.memory.r2_recovery import sha, sidecars
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]; DOC=ROOT/'docs/architecture'; BUILD=ROOT/'.codex-build'
Q01=BUILD/'r2-w2c-q01-feasibility-2'
STOP_SHA256='f3f11add025e1eb9203f1c9afd1303095095a1cd006444e5da92a691a26b5176'
ACCEPTED={'status':'accepted_mechanism_only','passed':False,'independent_P7_observed':False,
          'result_sha256':'19a7aee57968325a68fa3e29720ae345fcf70e05555d2425780b7648b427669b',
          'worker_sha256':'95871e09b2c6e4ff07c04d4b83b1d6913d13719b3cf5bf4f78ad680246fb3d0d'}


def verify_prior():
    verify_previous()
    archive=BUILD/'r2-w2c-before-completion-correction'
    parent=pinned_json(archive/'docs/architecture/maya_r2_w2c_source_freeze_v3_corrected.json','59da3daaaaecc5bc5ad08f883ec15a898d3a54c0bad96446b5733eb8f6d153b5')
    verify_inventory(archive,parent['files'],count=113)
    archive=BUILD/'r2-w2c-completion-before-correction'
    parent=pinned_json(archive/'docs/architecture/maya_r2_w2c_completion_source_freeze.json','273ca4ff410b35ba41d13c5f688b5ae8f2f884e2546fcac1f9e530c45a7e16ae')
    verify_inventory(archive,parent['files'],count=130)
    archive=BUILD/'r2-w2c-completion-v2-before-continuation'
    parent=pinned_json(archive/'docs/architecture/maya_r2_w2c_completion_source_freeze_v2.json','2ba4e9afcf198dd08e9493fe10de3c210ea3c7bb023c77c5c1f4ab45f290a5bc')
    verify_inventory(archive,parent['files'],count=135)
    v2=pinned_json(DOC/'maya_r2_w2c_q01_feasibility_freeze_v2.json','dde17d8031d075da685320bd01c8def129bc3fcd3aaf1d16f6dda7e4591f39a6')
    verify_inventory(ROOT,v2['files'],count=6)
    assert sha(DOC/'maya_r2_w2c_q01_feasibility_approval_v2.json')=='bd62d3faceefb26f53f2edfc3c376963376b8a27631ceaf640f068d8222db515'
    assert sha(DOC/'maya_r2_w2c_q01_feasibility_v2_stop.md')==STOP_SHA256
    assert sha(DOC/'maya_r2_w2c_q01_acceptance_and_completion_proposal.md')=='818178a086034b68a4153a5fb8ab1d7f56f97158adc4a14aa019bae923c2cb04'
    result=pinned_json(Q01/'results.json',ACCEPTED['result_sha256']); worker=pinned_json(Q01/'worker-result.json',ACCEPTED['worker_sha256'])
    verify_inventory(Q01,result['evidence'],count=22)
    assert result['passed'] is False and worker['passed'] is False and 'observer_locks' not in result
    assert result['process']['exit']==2 and worker['row']['failure']['reason']=="'destination_role'"
    db=Q01/'R3-Q01/collections/a.sqlite3'
    assert sha(db)=='efe9222c49023a95f5989dc85d020986beb883819e2113354a1c77c3646c9452' and not sidecars(db)
    assert not list((db.parent/'.r2-inspection').iterdir())
    return ACCEPTED.copy()
