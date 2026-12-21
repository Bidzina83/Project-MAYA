"""W2-C evidence-only checks shared by remaining controls and parent observer."""
import os
import re
import msvcrt
from contextlib import contextmanager
from pathlib import Path

from project_maya.memory.r2_store import canonical, digest


def require(ok,reason):
    if not ok: raise ValueError(reason)


def validate_file_events(events, originals, scratch, *, allowed_wal=None):
    original={os.path.normcase(str(p)+s) for p in originals for s in ('','-wal','-shm','-journal')}
    scratch=os.path.normcase(str(scratch))
    def role(path):
        path=os.path.normcase(os.path.abspath(path))
        return 'original' if path in original else 'scratch' if path==scratch or path.startswith(scratch+os.sep) else None
    writes=[]; probes={}; writable=os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND
    for e in events:
        require(type(e) is dict and type(e.get('path')) is str and e.get('role')==role(e['path']),'file_event_scope')
        name=e.get('event'); r=e['role']
        if name in ('open','os.mkdir','os.remove','os.rmdir','os.rename'):
            require(set(e)=={'event','role','path','destination_role','flags'},'file_event_shape')
            require(e['destination_role'] in (None,'original','scratch') and (r is not None or e['destination_role'] is not None),'file_event_endpoint')
            if name=='os.rename': require(r!='original' and e['destination_role']!='original' and e['flags'] is None,'original_rename')
            else:
                require(e['destination_role'] is None and r is not None,'file_event_endpoint')
                require(type(e['flags']) is int if name=='open' else e['flags'] is None,'file_event_flags')
                if r=='original' and (name!='open' or e['flags']&writable): writes.append(e)
        elif name in ('exclusive_probe_attempt','exclusive_probe_closed'):
            require(set(e)=={'event','role','path'} and r=='original','probe_shape')
            key=e['path']; probes[key]=probes.get(key,0)+(1 if name.endswith('attempt') else -1)
            require(probes[key]>=0,'probe_order')
        elif name=='access_boundary_verified':
            require(set(e)=={'event','role','path','sha256'} and r=='scratch' and isinstance(e['sha256'],str) and re.fullmatch('[0-9a-f]{64}',e['sha256']),'boundary_shape')
        else: raise ValueError('unknown_file_event')
    require(not any(probes.values()),'probe_unclosed')
    if allowed_wal is None: require(not writes,'original_write_attempt')
    else:
        require(len(writes)==1 and writes[0]['event']=='open' and os.path.normcase(writes[0]['path'])==os.path.normcase(str(allowed_wal)) and writes[0]['flags']&os.O_CREAT,'original_fault_write')


def restart_label(owner,target): return 'restart-'+owner.key(target)


def verify_restart_labels(owner,targets):
    result={str(p):restart_label(owner,p) for p in targets}
    require(len(result)==len(targets) and len(set(result.values()))==len(targets),'restart_label_collision')
    return result


def verify_restart_scope(label,key,target,grant,records):
    require(label=='restart-'+key and grant['targets']==[str(target)],'restart_authority_scope')
    require(len(records)==1 and records[0]['target']==str(target) and records[0]['idempotency_key']==grant['id'] and records[0]['decision']=='allow','restart_audit_scope')


@contextmanager
def observe_owner_locks(owner,targets,profile,closure):
    keys=sorted({owner.key(p) for p in targets}|{'profile-'+digest(profile.encode())})
    acquired=[]; released=[]; descriptors=[]; original=msvcrt.locking
    def locking(fd,mode,count):
        result=original(fd,mode,count)
        require(count==1,'observer_lock_size')
        if mode==msvcrt.LK_NBLCK:
            require(len(acquired)<len(keys),'observer_lock_count')
            acquired.append(keys[len(acquired)]); descriptors.append(fd)
        elif mode==msvcrt.LK_UNLCK:
            require(bool(descriptors) and fd==descriptors.pop(),'observer_lock_pair')
            released.append(acquired[len(acquired)-1-len(released)])
        else: raise ValueError('observer_lock_mode')
        return result
    msvcrt.locking=locking
    try: yield
    finally:
        msvcrt.locking=original
        closure.update(locks=acquired,unlocks=released,closed=not descriptors and not owner._held and not owner._stores and not owner.unresolved)
