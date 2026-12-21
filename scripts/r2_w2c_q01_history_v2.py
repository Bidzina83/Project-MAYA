"""Hash-bound historical evidence reading, without canonical-record encoding."""
import re
from pathlib import Path

from project_maya.memory.r2_recovery import sha, sidecars, digest
from project_maya.memory.r2_store import canonical
from project_maya.pilot_model_gate import strict_json


ROOT=Path(__file__).resolve().parents[1]
DOC=ROOT/'docs/architecture'
BUILD=ROOT/'.codex-build'


def require(ok,reason):
    if not ok: raise RuntimeError(reason)


def pinned_json(path,expected):
    raw=canonical(path).read_bytes()
    require(digest(raw)==expected,'historical_manifest_hash:'+path.name)
    value=strict_json(raw)
    require(type(value) is dict,'historical_manifest_object:'+path.name)
    return value


def verify_inventory(root,items,*,count=None):
    root=canonical(root)
    require(type(items) is dict and bool(items) and (count is None or len(items)==count),'historical_inventory_shape')
    for relative,expected in items.items():
        p=canonical(root/relative)
        require(not Path(relative).is_absolute() and p.is_relative_to(root) and p!=root,'historical_inventory_scope')
        require(type(expected) is str and re.fullmatch('[0-9a-f]{64}',expected),'historical_inventory_digest')
        require(sha(p)==expected,'historical_inventory_mismatch:'+relative)


def verify_prior():
    # These pins are unchanged from the reviewed W2-C verifier. Read each
    # historical manifest only after its exact byte hash has been verified.
    for relative,expected in (
        ('r2-w1-approval-file-3/results.json','0f572e67c3a23fb4c59ac34540852ccd7a77a7f0a5bb1a60d54c8eff8deef1cc'),
        ('r2-w1-approval-file-3/freeze.json','ccf796939dc430c7468bfbf113dd19606c74341f9b7b7b51b07bdfef9e53cabb'),
        ('r2-w2a-authority-1/results.json','3fa14b350912a7a88c88807725db00b2feecf00e352a01106f282843a37996b3'),
        ('r2-w2a-authority-1/freeze.json','98742fae760179bd3da4d76dd59e7a22499cb1db6edb19687ed0e56b7915f8f1'),
        ('r2-w2b-lifecycle-1/results.json','aaf80fe4adcbf7ca9e01c84d93e78bd4b32551350bfa700a2aa856531cf09773'),
        ('r2-w2b-evidence-qualification-1/results.json','5d2b5c1bb3bf5b8c11e0bcd22b258e3bd6684157bb440dd8c27255f13ce9ed22')):
        require(sha(BUILD/relative)==expected,'historical_evidence_hash:'+relative)
    frozen=pinned_json(BUILD/'r2-w2b-lifecycle-1/freeze.json','a2685f397fbcda754dc1b1671b2e6d80b6a80dac6771d01d0c09d8c9ff7fc16c')
    history=frozen['r1_history']
    require(type(history) is dict and len(history)==9 and sum(v['reservations'] for v in history.values())==8,'r1_campaign_inventory')
    for directory,v in history.items():
        path=canonical(Path(directory)); ledger=path/'campaign.sqlite3'
        require(path.is_relative_to(BUILD) and path!=BUILD,'r1_campaign_scope')
        require(v['reservations'] in (0,1) and sha(ledger)==v['sha256'] and not sidecars(ledger),'r1_campaign_changed')
        require(not any(path.glob('*approval.json')) and not any(p.is_file() for p in (path/'secrets').rglob('*')),'r1_campaign_cleanup_changed')
    for folder,manifest,expected,count in (
        ('r2-w2c-w2b-source-before','maya_r2_w2b_source_freeze.json','b6c0495bbdfe332c7ae0ee4deb9a9a3e69cd713b80e7f302f85afee4fd95893d',85),
        ('r2-w2c-source-before-correction','maya_r2_w2c_source_freeze.json','83f0e42c29908b28c41554509eab8269d3e90fc97d241b36d7c4d3dbf70b5054',95),
        ('r2-w2c-revision2-source-before','docs/architecture/maya_r2_w2c_source_freeze.json','3ad1c1f86393e579f70b133ecea37ecea08e9fddf726d067c3e486318fa6bd73',103),
        ('r2-w2c-revision3-source-before-correction','docs/architecture/maya_r2_w2c_source_freeze_v3.json','63685284adf3f9565d5a78e00d559e74af4f9f5a7afdb4c599d41d4dde280518',109)):
        archive=BUILD/folder
        verify_inventory(archive,pinned_json(archive/manifest,expected)['files'],count=count)
    q=BUILD/'r2-w2c-readonly-qualification-1'
    verify_inventory(q,pinned_json(q/'results.json','212c788033a49ecb23564e7df0ca31091ad50ffeed25dea51ea13e093875e31e')['evidence'],count=3)
    previous=pinned_json(DOC/'maya_r2_w2c_q01_feasibility_freeze.json','a83fffbc9fe7253a3da51acddd33a1f1b422f0e8822d11bb80d882c827963acc')
    verify_inventory(ROOT,previous['files'],count=4)
    require(sha(DOC/'maya_r2_w2c_q01_feasibility_approval.json')=='bf505e9936d27571e5e04ac6055bd6be3f74ab68ab73ccf486f6ee970425d6e4','spent_q01_approval_changed')
    require(sha(DOC/'maya_r2_w2c_q01_feasibility_stop.md')=='41ac66a417bc88b0990e85ac5a6e4e4247d60f6c76ef0faf8586f2445ee49f38','q01_stop_record_changed')
    require(not (BUILD/'r2-w2c-q01-feasibility-1').exists(),'spent_q01_output_unexpected')
