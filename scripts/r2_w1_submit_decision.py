"""Operator-only W1 submission helper; no provider or business-store access."""
import argparse
from pathlib import Path
from r2_w1_approval_file import submit


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--challenge',required=True); parser.add_argument('--decision',required=True)
    args=parser.parse_args()
    try: submit(Path(args.challenge),args.decision)
    except Exception as exc:
        print('Submission refused:',type(exc).__name__,str(exc),flush=True); return 2
    print('Decision submitted; Maya must validate it independently.',flush=True); return 0


if __name__=='__main__': raise SystemExit(main())
