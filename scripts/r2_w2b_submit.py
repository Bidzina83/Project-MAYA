"""Independent operator submission for the reviewed W2-B run only."""
import argparse
from pathlib import Path
from r2_w1_approval_file import submit, W2B_OUT

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--challenge',required=True)
    parser.add_argument('--decision',required=True)
    args=parser.parse_args()
    try:
        submit(Path(args.challenge),args.decision,run_root=W2B_OUT)
    except (ValueError,OSError) as exc:
        print('Submission refused: '+str(exc)); raise SystemExit(2)
    print('Decision submitted; host verification required.')
