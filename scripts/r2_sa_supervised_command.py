"""Offline fixture supervisor for the S-A one-command process."""
import json
import os
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from project_maya.memory.r2_snapshot_owner import Ownership, AdmissionJournal, OperationIdentity, encoded, digest
from project_maya.memory.r2_snapshot_supervisor import supervise


def run(root):
    root=root.resolve()
    request=json.loads((root/'command.json').read_bytes())
    configuration=(root/'configuration.json').read_bytes()
    if digest(configuration)!=request['config_pin'] or request['mode']!='synthetic-sa':
        raise ValueError('offline_command_binding')
    config=json.loads(configuration)
    if request['action']=='bind' and not sys.stdin.isatty():
        raise ValueError('console_required')
    env={k:os.environ[k] for k in ('SYSTEMROOT','WINDIR','PATH','TEMP','TMP') if k in os.environ}
    observation=supervise([sys.executable,'-I','-B',str(ROOT/'scripts/r2_sa_owner_command.py'),str(root)],
        cwd=root,env=env,deadline=time.monotonic()+90,request_stop=lambda:(root/'stop.requested').touch(exist_ok=False),
        interactive=request['action']=='bind')
    with (root/'supervisor.json').open('xb') as stream: stream.write(encoded(vars(observation)))
    if observation.cleanup_unresolved or observation.forced or observation.exit_code!=0:
        return False
    report=json.loads((root/'command-result.json').read_bytes())
    if not report['clean']: return False
    oid=report['result'].get('operation_id')
    if not oid: return True
    records=[json.loads(line) for line in (root/'audit.jsonl').read_bytes().splitlines()]
    owner=Ownership(root/'state',root/'collections')
    targets=[Path(config['destination'])]
    if request['action'] in ('backup','restore'):
        targets.append(root/'collections'/request['destination']/'business.sqlite3')
    if request['action']=='restore': targets.append(root/'collections'/request['backup']/'business.sqlite3')
    with owner.acquire(targets,profile=request['profile']):
        # Read back actual pending state after the exact owner process exited.
        store=owner.open(targets[0],read_only=True)
        if store.pending(): raise ValueError('operation_unresolved')
        for target in targets:
            journal=AdmissionJournal(owner,target,profile=request['profile'])
            ident=OperationIdentity(request['profile'],journal.key,oid,config['actor'],request['config_pin'])
            journal.observe_closed(ident,audit_records=records,exit_verified=True,cleanup_verified=True)
    return True


if __name__=='__main__':
    raise SystemExit(0 if run(Path(sys.argv[1])) else 2)
