"""Fixed Window B entry routes and shared PowerShell command formatting."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]; DOC=ROOT/'docs/architecture'
QUAL=ROOT/'.codex-build/r2-w2c-window-b-qualification-1'
BAD_SOURCE=QUAL/'BQ06-source-fixture'
GATE=ROOT/'.codex-build/r2-w2c-gate-continuation-2'
PY=ROOT/'.codex-build/maya-r1-l6-default-off-1-checks/extracted/Maya-R1-L6-Default-Off-1/python/python.exe'
SUBMIT=ROOT/'scripts/r2_w2c_submit.py'
QUAL_FREEZE=DOC/'maya_r2_w2c_window_b_source_freeze.json'
QUAL_APPROVAL=DOC/'maya_r2_w2c_window_b_approval.json'
GATE_FREEZE=DOC/'maya_r2_w2c_gate_continuation_source_freeze_v2.json'
GATE_APPROVAL=DOC/'maya_r2_w2c_gate_continuation_approval_v2.json'
QUAL_LABELS={'BQ02-review','BQ04-review','BQ05-review'}


def digest(raw): return hashlib.sha256(raw).hexdigest()


def canonical_json(raw):
    def pairs(items):
        result={}
        for key,value in items:
            if key in result: raise ValueError('duplicate_key')
            result[key]=value
        return result
    def bad(value): raise ValueError('nonfinite')
    value=json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,parse_constant=bad)
    if type(value) is not dict: raise ValueError('manifest_shape')
    return value


def authorized_metadata(root):
    if root in (QUAL,BAD_SOURCE): freeze,approval=QUAL_FREEZE,QUAL_APPROVAL
    elif root==GATE: freeze,approval=GATE_FREEZE,GATE_APPROVAL
    else: raise ValueError('qualification_scope')
    raw=freeze.read_bytes(); grant=approval.read_bytes()
    expected={'approved':True,'source_freeze_sha256':digest(raw)}
    if grant!=json.dumps(expected,sort_keys=True,separators=(',',':')).encode(): raise ValueError('entry_approval')
    data=canonical_json(raw)
    if not isinstance(data.get('files'),dict): raise ValueError('source_inventory_missing')
    return data


def route(challenge):
    path=Path(challenge)
    if not path.is_absolute() or path!=path.resolve() or path.name!='challenge.json': raise ValueError('challenge_path')
    root=path.parent.parent
    if root==QUAL and path.parent.name in QUAL_LABELS: return root
    if root==BAD_SOURCE and path.parent.name=='BQ06-source-review': return root
    if root==GATE and path.parent.name=='C05a-003-bind': return root
    raise ValueError('qualification_scope')


def submission_args(challenge,answer):
    return [str(PY),'-B',str(SUBMIT),'--challenge',str(challenge),'--decision',answer]


def submission_command(challenge,answer):
    args=submission_args(challenge,answer)
    def quoted(value): return "'"+value.replace("'","''")+"'"
    return '& '+quoted(args[0])+' -B '+quoted(args[2])+' --challenge '+quoted(args[4])+' --decision '+quoted(args[6])
