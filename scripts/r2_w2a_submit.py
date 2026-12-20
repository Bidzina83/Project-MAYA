"""Operator submission for W2-A only."""
import argparse
from pathlib import Path
import os
import time
from r2_w1_approval_file import submit,W2A_OUT,publish

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--challenge',required=True); parser.add_argument('--decision',required=True)
    args=parser.parse_args()
    def before_lock(root):
        if root.name in ('A05a','A05b'): publish(root/'late-helper-ready.json',{'pid':os.getpid(),'at':time.monotonic()})
        if root.name=='A02':
            publish(root/f'contender-{os.getpid()}.json',{'pid':os.getpid()})
            until=time.monotonic()+5
            while len(list(root.glob('contender-*.json')))!=2:
                if time.monotonic()>=until: raise ValueError('contender_barrier_timeout')
                time.sleep(.01)
    try: submit(Path(args.challenge),args.decision,run_root=W2A_OUT,before_lock=before_lock)
    except (ValueError,OSError) as exc:
        print('Submission refused: '+str(exc)); raise SystemExit(2)
    print('Decision submitted; host verification required.')
