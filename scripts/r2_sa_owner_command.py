"""Synthetic-only one-command host entry for S-A fixture orchestration."""
import json
from pathlib import Path
import sys
import threading

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from project_maya.memory.r2_snapshot_owner import SnapshotHost, provision_collection, encoded
from project_maya.pilot_model_gate import DurablePilotAudit


def main(root):
    root=root.resolve()
    request=json.loads((root/'command.json').read_bytes())
    if request.get('mode')!='synthetic-sa' or request.get('action') not in ('initialize','bind','import','refresh','remove','verify','backup','restore'):
        raise ValueError('offline_command_required')
    def guard(event,args):
        if event.startswith('socket.') or event in ('subprocess.Popen','os.system','os.startfile'):
            raise PermissionError('offline_no_network_or_child')
    sys.addaudithook(guard)
    state=root/'state'; parent=root/'collections'
    config=root/'configuration.json'
    audit=DurablePilotAudit(root/'audit.jsonl')
    cancel=threading.Event()
    done=threading.Event()
    def watch():
        while not done.wait(.025):
            if (root/'stop.requested').exists():
                cancel.set(); return
    watcher=threading.Thread(target=watch); watcher.start()
    try:
        action=request['action']
        if action=='initialize':
            result=provision_collection(config,request['config_pin'],state_root=state,allowed_parent=parent,audit=audit)
        else:
            host=SnapshotHost(config,request['config_pin'],state_root=state,allowed_parent=parent,profile=request['profile'],
                              console=sys.stdin,output=sys.stdout,cancelled=cancel,audit=audit,documents_root=root/'documents',
                              approved_names=tuple(request['names']))
            policy=encoded(request['policy'])
            if action=='bind': result=host.bind(request['collection_id'],request['policy_version'],policy)
            elif action=='verify': result=host.verify_collection(policy,request['policy_version'])
            elif action=='backup': result=host.backup(policy,request['policy_version'],parent/request['destination'])
            elif action=='restore': result=host.restore(policy,request['policy_version'],parent/request['backup'],parent/request['destination'])
            else: result=host.mutate(policy,request['policy_version'],request['name'],operation=action,expected_revision=request.get('expected_revision'))
            if not isinstance(result,dict): result={k:str(v) if isinstance(v,Path) else v for k,v in vars(result).items()}
        report={'result':result,'clean':not result.get('audit_unresolved',False)}
    except Exception as exc:
        report={'error_type':type(exc).__name__,'reason':str(exc),'clean':False}
    finally:
        done.set(); watcher.join(); audit.close()
    with (root/'command-result.json').open('xb') as stream: stream.write(encoded(report)); stream.flush()
    return 0 if report['clean'] else 2


if __name__=='__main__':
    raise SystemExit(main(Path(sys.argv[1])))
