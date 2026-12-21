"""Independent human submission through one fixed, approved W2-C route."""
import argparse
import hashlib
import sys
from pathlib import Path

SCRIPTS=Path(__file__).resolve().parent
sys.path.insert(0,str(SCRIPTS))
from r2_w2c_window_b_scope import ROOT, QUAL, BAD_SOURCE, PY, route, authorized_metadata


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--challenge',required=True); parser.add_argument('--decision',required=True)
    try:
        help_only=sys.argv[1:]==['--help']
        args=None if help_only else parser.parse_args()
        root=QUAL if help_only else route(args.challenge)
        if Path(sys.executable).resolve()!=PY.resolve(): raise ValueError('runtime_binding')
        frozen=authorized_metadata(root)
        for name in ('r2_w2c_submit.py','r2_w2c_window_b_scope.py','r2_w1_approval_file.py'):
            path=SCRIPTS/name
            if hashlib.sha256(path.read_bytes()).hexdigest()!=frozen['files']['scripts/'+name]: raise ValueError('submitter_source_binding')
        import r2_w1_approval_file as approval
        origin=Path(approval.__file__).resolve(); expected=SCRIPTS/'r2_w1_approval_file.py'
        if origin!=expected: raise ValueError('approval_module_origin')
        module_hash=hashlib.sha256(origin.read_bytes()).hexdigest()
        if module_hash!=frozen['files']['scripts/r2_w1_approval_file.py']: raise ValueError('approval_module_hash')
        print('Approval module: '+str(origin),flush=True)
        print('Approval module SHA256: '+module_hash,flush=True)
        if help_only: parser.print_help(); return 0
        run_freeze,_=approval.read(root/'freeze.json')
        expected_sources={str(ROOT/p):h for p,h in frozen['files'].items()}
        if root==BAD_SOURCE: expected_sources[str(ROOT/'scripts/check_r2_w2c.py')]='0'*64
        if run_freeze.get('sources')!=expected_sources: raise ValueError('source_inventory_binding')
        approval.submit(Path(args.challenge),args.decision,run_root=root)
    except (ValueError,OSError,KeyError,TypeError) as exc:
        print('Submission refused: '+str(exc)); return 2
    print('Decision submitted; host verification required.')
    return 0


if __name__=='__main__': raise SystemExit(main())
