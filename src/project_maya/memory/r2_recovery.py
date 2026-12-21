"""W2-C journal extension for the ordinary, trusted local owner lifecycle.

The command's independently pinned startup authority is retained verbatim.
Historical records are immutable; only a target's reserved tip is replaced.
No inspection grants completion or repairs an incomplete operation.
"""
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import sqlite3
import time
from uuid import uuid4

from ..audit import AuditRecord
from ..governance import ActionDeniedError, ActionRequest, GovernanceDecision, PolicyAuthorizationGateway
from ..pilot_model_gate import strict_json
from .r2_host import _decode_rules
from .r2_business import R2BusinessMemory, EXTRACTOR, source_name
from .r2_snapshot_owner import AdmissionJournal, OperationIdentity, Ownership, encoded
from .r2_store import canonical, digest
from .r2_inspection import baseline, unchanged, copied_store, check_residue
from .r2_completion_receipt import validate_admission, observation_readback


def require(condition, reason):
    if not condition:
        raise ActionDeniedError(reason)


def read(path):
    raw=canonical(path).read_bytes()
    value=strict_json(raw)
    require(type(value) is dict and encoded(value)==raw,'record_format')
    return value


def checked(path,kind):
    require(path.is_file(),'missing_'+kind)
    try: return read(path)
    except (ValueError,TypeError,ActionDeniedError) as exc:
        raise ActionDeniedError(kind+'_format') from exc


def sha(path):
    return digest(canonical(path).read_bytes())


def publish(path,value,*,replace=False,step=lambda name:None):
    """Only publish a fully flushed, verified, closed temporary file."""
    path=canonical(path); raw=encoded(value); temp=path.with_name(path.name+'.tmp')
    with temp.open('xb',buffering=0) as stream:
        if step('short') is False:
            stream.write(raw[:max(1,len(raw)//2)]); raise OSError('short_write')
        step('write')
        if stream.write(raw)!=len(raw): raise OSError('short_write')
        step('flush'); stream.flush(); os.fsync(stream.fileno())
        check=step('temporary_readback')
        actual=temp.read_bytes()
        require(check is not False and actual==raw,'temporary_readback')
        step('close')
    step('rename')
    if replace: temp.replace(path)
    else: temp.rename(path)  # Windows refuses existing destination.
    step('renamed'); step('final_readback')
    require(path.read_bytes()==raw,'final_readback')


def sidecars(path):
    return {suffix:sha(Path(str(path)+suffix)) for suffix in ('-wal','-shm','-journal')
            if os.path.lexists(str(path)+suffix)}


def physical(path):
    require(not sidecars(path),'sidecar_unresolved')
    return sha(path) if path.is_file() else None


def facts(store):
    # Reuse the existing full provenance/chunk/index validator rather than
    # treating a digest of potentially inconsistent content as verification.
    verifier=R2BusinessMemory(store,PolicyAuthorizationGateway(()),'maintenance',
                              _InspectionAudit(),documents_root=store.path.parent,
                              approved_names=(),policy_version='inspection')
    logical=verifier._verify_collection()
    for source in logical['sources']:
        require(source['source_id']==digest(source_name(source['source_path']).encode()) and
                source['extractor_version']==EXTRACTOR and type(source['revision']) is int and source['revision']>=1 and
                type(source['active']) is bool and re.fullmatch('[0-9a-f]{64}',source['source_hash']) and
                re.fullmatch('[0-9a-f]{64}',source['original_sha256']),'source_provenance')
    return {'id':store.collection_id(),'authority':store.authority(),
            'pending':[r[0] for r in store.pending()], 'logical':digest(encoded(logical)),
            'manifest_logical':digest(json.dumps(logical,sort_keys=True).encode()),
            'integrity':store.integrity_check()}


class _InspectionAudit:
    def write(self,record):
        raise ActionDeniedError('inspection_unexpected_authorization')


def inspect_locked(owner,target,*,states=None,step=lambda *_:None,observe=None):
    owner.require(target)
    check_residue(owner,[owner.require(target)])
    target=canonical(target)
    states=baseline(owner,(target,)) if states is None else states
    require('' in states[target],'missing_effect_target')
    before=states[target]['']['sha256']
    with copied_store(owner,target,states=states,step=step,observe=observe or owner.inspection_observe) as store:
        state=facts(store)
    return {**state,'physical':before}


def inspect_set(owner,targets):
    targets=tuple(canonical(p) for p in targets)
    check_residue(owner,[owner.require(p) for p in targets])
    states=baseline(owner,targets)
    result={p:inspect_locked(owner,p,states=states) if states[p] else None for p in targets}
    unchanged(states,owner.inspection_deadline)
    return result


@dataclass(frozen=True)
class CommandAuthority:
    root: Path
    startup: Path
    pin: str

    def load(self):
        path=canonical(self.startup)
        require(path.is_relative_to(canonical(self.root)) and sha(path)==self.pin,'startup_scope')
        spec=read(path); command=read(path.parent/'command.json')
        require(digest(encoded(command))==spec['command_sha256'],'command_binding')
        f=spec['fixture']; config_path=canonical(f['config']); policy_path=canonical(spec['policy_path'])
        require(config_path.is_relative_to(canonical(self.root)) and policy_path==path.parent/'policy.json','startup_scope')
        require(command['config']==str(config_path) and command['config_pin']==f['pin'] and sha(config_path)==f['pin'],'config_pin')
        require(sha(policy_path)==spec['policy_pin'],'policy_pin')
        return spec,command


class History:
    def __init__(self,owner,evidence_root,*,step=lambda name:None):
        self.owner=owner; self.root=owner.directory; self.evidence_root=canonical(evidence_root); self.step=step

    def path(self,oid,kind):
        require(isinstance(oid,str) and re.fullmatch('[0-9a-f]{32}',oid),'operation_id')
        return self.root/f'w2c-{oid}-{kind}.json'

    def pointer(self,key,kind):
        require(re.fullmatch('[a-f0-9]{64}',key) is not None,'target_key')
        return self.root/f'w2c-target-{key}-{kind}.json'

    def manifest(self,oid):
        value=read(self.path(oid,'manifest'))
        require(value.get('schema')=='maya.r2.operation.v2' and value.get('id')==oid,'manifest_identity')
        members=value['members']; keys=[m['key'] for m in members]
        require(keys==sorted(set(keys)) and bool(keys),'affected_set')
        for member in members:
            require(self.owner.key(Path(member['path']))==member['key'],'target_identity')
        return value

    def manifests(self):
        # A partial manifest has no reliable target set. Fail closed across
        # this ownership namespace, including before an individual start.
        require(not list(self.root.glob('w2c-*-manifest.json.tmp')),'manifest_partial')
        result={}
        for p in self.root.glob('w2c-*-manifest.json'):
            oid=p.name.split('-')[1]; result[oid]=self.manifest(oid)
            # A manifest cannot hide a participant by omitting its key. The
            # independently retained command is the membership authority.
            m=result[oid]; spec,command=CommandAuthority(self.evidence_root,Path(m['startup']),m['startup_sha256']).load()
            targets=self.command_targets(spec,command)
            require(sorted(str(p) for p in targets)==sorted(x['path'] for x in m['members']),'affected_set')
        return result

    @staticmethod
    def command_targets(spec,command):
        targets=[Path(spec['fixture']['target'])]
        if command['action']=='backup': targets.append(Path(command['destination'])/'business.sqlite3')
        elif command['action']=='restore': targets.extend(Path(command[k])/'business.sqlite3' for k in ('backup','destination'))
        return targets

    def authority(self,m):
        startup=canonical(m['startup'])
        spec,command=CommandAuthority(self.evidence_root,startup,m['startup_sha256']).load()
        f=spec['fixture']; op=command['action']; operation=command.get('operation',op)
        require(m['actor']==f['actor'],'actor_identity')
        require(m['profile']==f['profile'] and m['config_sha256']==f['pin'],'config_identity')
        require(m['policy_sha256']==spec['policy_pin'],'policy_identity')
        require(m['command_sha256']==spec['command_sha256'],'command_identity')
        require(m['operation']==operation and m['collection_id']==f.get('collection_id'),'collection_identity')
        require(m['source_name']==command.get('name',''),'command_identity')
        require(m['audit']==str(startup.parent/'audit.jsonl'),'audit_locator')
        require(m['primary']==f['target'],'collection_identity')
        targets=self.command_targets(spec,command)
        require(sorted(str(p) for p in targets)==sorted(x['path'] for x in m['members']),'affected_set')
        return spec,command

    def events(self,m):
        p=canonical(m['audit']); require(p.is_relative_to(self.evidence_root),'audit_locator')
        raw=p.read_bytes()
        require(not raw or raw.endswith(b'\n'),'audit_format')
        try: records=[strict_json(line) for line in raw.splitlines()]
        except (ValueError,TypeError) as exc: raise ActionDeniedError('audit_format') from exc
        events=[r for r in records if r.get('idempotency_key')==m['id'] and str(r.get('event_type','')).startswith('r2.memory.')]
        require([e['event_type'] for e in events]==(['r2.memory.intent','r2.memory.decision','r2.memory.terminal'] if m['operation']=='bind' else ['r2.memory.intent','r2.memory.terminal']),'audit_sequence')
        op='bind_policy' if m['operation']=='bind' else m['operation']
        target=(m['collection_id'] if op=='bind_policy' else m['primary'] if op=='initialize' else
                digest(m['source_name'].encode()) if op in ('import','refresh','remove') else 'collection')
        require(all(e['actor_id']==m['actor'] and e['operation']==op and e['target']==target for e in events),'audit_identity')
        require(events[0]['decision']=='prepared' and events[-1]['decision'] in ('committed','unchanged') and
                (op!='bind_policy' or events[1]['decision']=='allow'),'audit_decision')
        require(events[-1]['metadata'].get('operation_sha256')==digest(encoded(m)),'terminal_identity')
        return events

    def joined(self,m,*,observed=True):
        oid=m['id']; self.authority(m); events=self.events(m); terminal=events[-1]
        files={self.path(oid,'manifest').name:sha(self.path(oid,'manifest'))}
        for member in m['members']:
            ident=vars(OperationIdentity(m['profile'],member['key'],oid,m['actor'],m['config_sha256']))
            for phase in ('started','closed'):
                p=self.root/f"{member['key']}-operation-{oid}-{phase}.json"
                r=checked(p,phase); require(r=={'identity':ident,'phase':phase,'terminal_sha256':None if phase=='started' else digest(encoded(terminal))},phase+'_identity')
                files[p.name]=sha(p)
        ack=self.path(oid,'ack'); a=read(ack)
        require(a=={'id':oid,'manifest_sha256':digest(encoded(m)),'pending':[]},'acknowledgement')
        files[ack.name]=sha(ack)
        suffix={'initialize':'provisioning','bind':'receipt','restore':'restore-receipt'}.get(m['operation'])
        if suffix and terminal['decision']=='committed':
            p=self.root/f"{self.owner.key(Path(m['primary']))}-operation-{oid}-{suffix}"
            receipt=checked(p,'receipt'); files[p.name]=sha(p)
            if suffix=='receipt':
                require(receipt=={'operation':oid,'review_sha256':terminal['metadata']['review_sha256'],'binding_sha256':terminal['metadata']['binding_sha256'],'outcome':'committed'},'binding_receipt')
                command_root=Path(m['startup']).parent
                c=read(command_root/'challenge.json'); d=read(command_root/'decision.json'); a=read(command_root/'consumed.json'); t=read(command_root/'review-terminal.json'); display=read(command_root/'display-receipt.json')
                review=dict(c['review']); review.pop('policy_sha256')
                require(digest(encoded(review))==receipt['review_sha256'] and c['review']['scope']['binding']=='bound:'+receipt['binding_sha256'] and d['challenge']==c and d['answer']==c['nonce'] and a['outcome']==t['outcome']=='approved' and a['decision_sha256']==t['decision_sha256']==digest(encoded(d)) and a['challenge_sha256']==t['challenge_sha256']==display['challenge_sha256']==digest(encoded(c)) and c['opened']<=display['displayed_at']<=d['submitted_at']<=a['consumed_at']<=t['at']<c['deadline'],'approval_join')
                require(c['review_sha256']==digest(encoded(c['review'])) and display['review_sha256']==c['review_sha256'] and c['config_sha256']==m['config_sha256'] and c['command_sha256']==m['command_sha256'] and c['review']['policy_sha256']==m['policy_sha256'],'approval_identity')
                for name in ('challenge.json','decision.json','consumed.json','review-terminal.json','display-receipt.json'):
                    files['approval/'+name]=sha(command_root/name)
            else:
                require(type(receipt.get('operation_id')) is str,'receipt_format')
                require(terminal['metadata']['receipt_sha256']==sha(p) and receipt['operation_id']==oid,'operation_receipt')
        base={'id':oid,'files':files,'audit_sha256':sha(Path(m['audit'])),'terminal_sha256':digest(encoded(terminal))}
        if m['operation']!='initialize' and terminal['decision']=='committed':
            ep=self.path(oid,'effect'); effect=checked(ep,'effect')
            require(effect['id']==oid and effect['manifest_sha256']==digest(encoded(m)),'effect_identity')
            files[ep.name]=sha(ep)
        # Historical joins use immutable publication evidence, not an unlocked
        # peer database or a later version of its manifest.
        if m['operation'] in ('backup','restore') and terminal['decision']=='committed':
            publication=checked(self.path(oid,'publication'),'publication')
            require(publication['id']==oid and publication['manifest_sha256']==digest(encoded(m)),'publication_identity')
            files['publication']=sha(self.path(oid,'publication'))
        if not observed: return base,terminal
        o=checked(self.path(oid,'observed'),'observed')
        require(o['join']==base and set(o['states'])=={x['key'] for x in m['members']},'observation_join')
        command_root=Path(m['startup']).parent
        require(o['owner_sha256']==sha(command_root/'owner-closed.json') and o['process_sha256']==sha(command_root/'runner.json'),'observer_identity')
        require(o['lifecycle_sha256']==sha(command_root/'owner-lifecycle.json'),'owner_lifecycle')
        require(o['maintenance_sha256']==sha(command_root/'observer-audit.jsonl') and o['owner_maintenance_sha256']==sha(command_root/'owner-close-audit.jsonl'),'observer_authority')
        if m['operation'] in ('backup','restore') and terminal['decision']=='committed':
            require(publication['members']=={k:{a:b for a,b in v.items() if a not in ('physical','pending')} for k,v in o['states'].items()},'publication_members')
        runner=read(command_root/'runner.json'); spec,_=self.authority(m)
        deadline=spec['inspection_deadline']
        if (command_root/'challenge.json').is_file(): deadline=min(deadline,read(command_root/'challenge.json')['opened']+45)
        require(runner['deadline']==deadline,'eligibility_deadline_identity')
        trace=read(command_root/'observer-inspections.json')
        validate_admission(checked(self.path(oid,'eligible'),'eligible'),self.eligibility_join(m,o),deadline,trace,self.observer_keys(m))
        return o

    def observer_keys(self,m):
        return sorted({member['key'] for member in m['members']}|{'profile-'+digest(m['profile'].encode())})

    def eligibility_join(self,m,o):
        root=Path(m['startup']).parent; oid=m['id']; trace=read(root/'observer-inspections.json')
        return {'operation_id':oid,'members':[member['key'] for member in m['members']],
                'manifest_sha256':sha(self.path(oid,'manifest')),'startup_sha256':sha(Path(m['startup'])),
                'runner_sha256':sha(root/'runner.json'),'terminal_sha256':o['join']['terminal_sha256'],
                'ack_sha256':sha(self.path(oid,'ack')),'observation_sha256':sha(self.path(oid,'observed')),
                'final_readback_sha256':trace['final_readback_sha256'],'observer_audit_sha256':sha(root/'observer-audit.jsonl'),
                'observer_trace_sha256':sha(root/'observer-inspections.json')}

    def issue_eligibility(self,m,timing):
        require(not self.owner._held and not self.owner.unresolved,'observer_cleanup')
        root=Path(m['startup']).parent; deadline=read(root/'runner.json')['deadline']
        o=read(self.path(m['id'],'observed')); join=self.eligibility_join(m,o)
        require(join['final_readback_sha256']==join['observation_sha256'],'observer_final_identity')
        actual=read(root/'observer-inspections.json')['timing']
        require(actual==timing,'observer_timing_identity')
        record={'join':join,'timing':dict(timing,deadline=deadline,authorized=time.monotonic())}
        validate_admission(record,join,deadline,read(root/'observer-inspections.json'),self.observer_keys(m))
        publish(self.path(m['id'],'eligible'),record)
        self.joined(m)

    def predecessors(self,m,manifests,joined,visiting):
        """Validate every member's operation-time history, not peer live tips."""
        oid=m['id']; require(oid not in visiting,'history_cycle')
        visiting.add(oid)
        try:
            for member in m['members']:
                key=member['key']; prior=member['previous']
                origin=checked(self.pointer(key,'origin'),'origin')
                if prior is None:
                    require(origin=={'key':key,'id':oid,'path':member['path']},'origin_identity')
                    require(sum(1 for candidate in manifests.values() for x in candidate['members'] if x['key']==key and x['previous'] is None)==1,'origin_fork')
                    continue
                require(prior['id'] in manifests,'history_gap')
                earlier=manifests[prior['id']]
                require(prior['sha256']==digest(encoded(earlier)) and any(x['key']==key for x in earlier['members']),'predecessor_identity')
                require(sum(1 for candidate in manifests.values() for x in candidate['members']
                            if x['key']==key and x['previous']==prior)==1,'history_fork')
                if prior['id'] not in joined:
                    self.predecessors(earlier,manifests,joined,visiting)
                    joined[prior['id']]=self.joined(earlier)
                require(key in joined[prior['id']]['states'],'predecessor_identity')
        finally: visiting.remove(oid)

    def prior_states(self,m):
        manifests=self.manifests(); joined={}
        self.predecessors(m,manifests,joined,set())
        return {x['key']:None if x['previous'] is None else joined[x['previous']['id']]['states'][x['key']] for x in m['members']}

    def chain(self,target,*,fresh=False):
        key=self.owner.require(target)
        check_residue(self.owner,[key]); manifests=self.manifests()
        applicable={oid:m for oid,m in manifests.items() if any(a['key']==key for a in m['members'])}
        tip=self.pointer(key,'tip'); origin=self.pointer(key,'origin')
        if not applicable:
            require(fresh and not target.exists() and not tip.exists() and not origin.exists() and not list(self.root.glob(key+'-operation-*')),'origin_missing')
            return None
        require(tip.exists() and origin.exists(),'origin_or_tip_missing')
        current=read(tip); first=read(origin); seen=set(); latest=None; joined={}
        while current is not None:
            oid=current['id']; require(oid in applicable and oid not in seen,'history_gap')
            m=applicable[oid]; require(current['sha256']==digest(encoded(m)),'tip_identity')
            obs=self.joined(m); member=next(a for a in m['members'] if a['key']==key)
            self.predecessors(m,manifests,joined,set()); joined[oid]=obs
            if latest is None: latest=obs['states'][key]
            seen.add(oid); current=member['previous']
            if current is None: require(first=={'key':key,'id':oid,'path':str(target)},'origin_identity')
        require(seen==set(applicable),'history_fork')
        for p in self.root.glob(key+'-operation-*.json'):
            require(any(p.name==key+'-operation-'+oid+'-'+phase+'.json' for oid in seen for phase in ('started','closed')),'unjoined_record')
        require(latest['physical']==physical(target),'physical_fingerprint')
        return read(tip)

    def publication_facts(self,m,states):
        """Check the actual published member and read-only inputs under all locks."""
        _,command=self.authority(m); primary=states[self.owner.key(Path(m['primary']))]
        dest_path=Path(command['destination'])/'business.sqlite3'; dest=states[self.owner.key(dest_path)]
        require(dest is not None and primary is not None and dest['authority']=='unbound' and not dest['pending'],'publication_authority')
        backup_path=Path(command['destination'] if m['operation']=='backup' else command['backup'])
        backup_db=backup_path/'business.sqlite3'; self.owner.require(backup_db); self.owner.require(dest_path)
        backup=states[self.owner.key(backup_db)]; require(backup is not None and backup['authority']=='unbound' and not backup['pending'],'backup_state')
        require({p.name for p in backup_path.iterdir()}=={'manifest.json','business.sqlite3'},'backup_inventory')
        manifest=strict_json(canonical(backup_path/'manifest.json').read_bytes())
        require(manifest.get('schema')=='maya.r2.backup.v1' and manifest.get('database_sha256')==physical(backup_db),'backup_fingerprint')
        require(manifest.get('logical_sha256')==backup['manifest_logical'],'backup_logical')
        if m['operation']=='backup': require(dest['logical']==primary['logical'],'backup_state')
        else:
            require(dest['logical']==backup['logical'] and dest['id'] not in (backup['id'],primary['id']),'restore_state')
            receipt=checked(self.root/f"{self.owner.key(Path(m['primary']))}-operation-{m['id']}-restore-receipt",'receipt')
            require(receipt['restored_id']==dest['id'] and receipt['restored_path']==str(dest_path) and receipt['restored_database_sha256']==physical(dest_path) and receipt['restored_logical_sha256']==dest['manifest_logical'] and receipt['backup_manifest_sha256']==sha(backup_path/'manifest.json') and receipt['backup_database_sha256']==physical(backup_db),'restore_receipt')
        return {'id':m['id'],'manifest_sha256':digest(encoded(m)), 'backup_manifest_sha256':sha(backup_path/'manifest.json'),
                'backup_database_sha256':physical(backup_db),'destination_sha256':physical(dest_path),
                'members':{x['key']:{k:v for k,v in states[x['key']].items() if k not in ('pending','physical')} for x in m['members']}}

    def begin(self,authority):
        spec,command=authority.load(); f=spec['fixture']; op=command['action']; oid=uuid4().hex
        targets=self.command_targets(spec,command)
        members=[]
        for target in targets:
            key=self.owner.require(target)
            # Initial admission ran before SQLite opened. Recheck the held
            # target's retained pointer without hashing a live database.
            tip=self.pointer(key,'tip'); previous=read(tip) if tip.exists() else None
            members.append({'key':key,'path':str(target),'previous':previous})
        m={'schema':'maya.r2.operation.v2','id':oid,'actor':f['actor'],'profile':f['profile'],
           'operation':command.get('operation',op),'source_name':command.get('name',''),'primary':f['target'],
           'config_sha256':f['pin'],'collection_id':f.get('collection_id'),'policy_sha256':spec['policy_pin'],
           'command_sha256':spec['command_sha256'],'startup':str(authority.startup),'startup_sha256':authority.pin,
           'audit':str(authority.startup.parent/'audit.jsonl'),'members':sorted(members,key=lambda x:x['key'])}
        publish(self.path(oid,'manifest'),m,step=lambda s:self.step('manifest_'+s))
        for member in m['members']:
            k=member['key']; p=self.pointer(k,'tip')
            if member['previous'] is None: publish(self.pointer(k,'origin'),{'key':k,'id':oid,'path':member['path']})
            publish(p,{'id':oid,'sha256':digest(encoded(m))},replace=p.exists())
        return m

    def complete(self,m,*,runner,owner_record,maintenance_audit,rules,before_observation,publication_evidence):
        """Called only by the launcher that observed this child exit."""
        command_root=Path(m['startup']).parent
        require(runner==read(command_root/'runner.json') and owner_record==read(command_root/'owner-closed.json'),'owner_observation')
        require(runner['forced'] is False and runner['handle_closed'] is True and runner['capture_closed'] is True and runner['exit'] in (0,2) and runner['pid']==owner_record['pid'] and owner_record['cleanup_verified'] is True and runner['start']<=runner['exit_observed']<=runner['closed_at']<=runner['deadline'],'owner_cleanup')
        base,terminal=self.joined(m,observed=False)
        require(owner_record['operation_id']==m['id'] and owner_record['startup_sha256']==m['startup_sha256'],'owner_operation')
        lifecycle=read(command_root/'owner-lifecycle.json')
        require(lifecycle['pid']==runner['pid'] and lifecycle['startup_sha256']==m['startup_sha256'] and lifecycle['operation_id']==m['id'] and lifecycle['connections']==sorted(lifecycle['closed']) and sorted(lifecycle['locks'])==sorted(lifecycle['unlocks']),'owner_lifecycle')
        targets=[Path(x['path']) for x in m['members']]
        spec,_=self.authority(m)
        require(rules==spec['observer_rules'],'observer_authority')
        authorize_inspection(m,targets,rules,maintenance_audit)
        before=self.prior_states(m); states={}
        observed=inspect_set(self.owner,targets)
        for member,target in zip(m['members'],targets):
            key=self.owner.require(target); require(read(self.pointer(key,'tip'))=={'id':m['id'],'sha256':digest(encoded(m))},'tip_identity')
            state=observed[canonical(target)]
            require(state is not None,'missing_effect_target')
            require(state['integrity']=='ok' and not state['pending'],'postconditions')
            states[key]=state
        require(states==owner_record['states'],'owner_postconditions')
        def stable(state): return {k:v for k,v in state.items() if k not in ('pending','physical')} if state is not None else None
        primary_key=self.owner.key(Path(m['primary']))
        if terminal['decision']=='unchanged':
            require(all(stable(states[k])==stable(before[k]) for k in states),'unchanged_postconditions')
        elif m['operation']=='initialize':
            require(before[primary_key] is None and states[primary_key]['logical']==digest(encoded({'sources':[],'records':[],'fts':[]})),'initialize_postconditions')
        elif m['operation']=='bind':
            require(before[primary_key]['authority']=='unbound' and states[primary_key]['id']==before[primary_key]['id'] and states[primary_key]['logical']==before[primary_key]['logical'],'binding_postconditions')
        elif m['operation'] in ('import','refresh','remove'):
            require(states[primary_key]['id']==before[primary_key]['id'] and states[primary_key]['authority']==before[primary_key]['authority'] and states[primary_key]['logical']!=before[primary_key]['logical'],'mutation_postconditions')
        elif m['operation'] in ('backup','restore'):
            require(all(stable(states[k])==stable(old) and (k==primary_key or states[k]['physical']==old['physical']) for k,old in before.items() if old is not None),'publication_input_changed')
            actual_publication=self.publication_facts(m,states)
            require(read(self.path(m['id'],'publication'))==actual_publication,'publication_postconditions')
        if m['operation']!='initialize' and terminal['decision']=='committed':
            effect=read(self.path(m['id'],'effect'))['state']
            actual=states[self.owner.key(Path(m['primary']))]
            require(all(actual.get(k)==v for k,v in effect.items() if k!='pending'),'effect_postconditions')
        if m['operation']=='initialize':
            state=states[self.owner.key(Path(m['primary']))]
            require(state['authority']=='unbound','initialize_state')
        elif m['operation']=='bind':
            require(states[self.owner.key(Path(m['primary']))]['authority']=='bound:'+terminal['metadata']['binding_sha256'],'binding_state')
        elif m['operation'] in ('backup','restore'):
            spec,command=self.authority(m); target=Path(command['destination'])/'business.sqlite3'
            dest=states[self.owner.key(target)]; primary=states[self.owner.key(Path(m['primary']))]
            require(dest['authority']=='unbound','publication_authority')
            if m['operation']=='backup': require(dest['logical']==primary['logical'],'backup_state')
            else:
                source=states[self.owner.key(Path(command['backup'])/'business.sqlite3')]
                require(dest['logical']==source['logical'] and dest['id'] not in (source['id'],primary['id']),'restore_state')
        require(terminal['decision']==owner_record['outcome'],'terminal_outcome')
        before_observation()
        final=self.path(m['id'],'observed'); value={'join':base,'states':states,'owner_sha256':sha(command_root/'owner-closed.json'),'process_sha256':sha(command_root/'runner.json'),'lifecycle_sha256':sha(command_root/'owner-lifecycle.json'),'maintenance_sha256':sha(command_root/'observer-audit.jsonl'),'owner_maintenance_sha256':sha(command_root/'owner-close-audit.jsonl')}
        timing=publication_evidence['timing']; raw=encoded(value)
        publication_evidence['expected_sha256']=digest(raw)
        def step(name):
            if name=='rename':
                timing['rename_started']=time.monotonic()
                require(timing['rename_started']<=runner['deadline'],'observation_rename_deadline')
            if name=='renamed': publication_evidence['rename_completed']=True
            return self.step('observation_'+name)
        try: publish(final,value,step=step)
        except Exception as exc:
            publication_evidence['publisher_error']=str(exc)
            publication_evidence['publisher_error_type']=type(exc).__name__
            if not isinstance(exc,OSError) or str(exc) not in ('observation_renamed','observation_final_readback'): raise
        try: actual=final.read_bytes()
        except OSError as exc:
            publication_evidence['readback_at']=time.monotonic()
            publication_evidence['readback_error']=str(exc)
            raise
        return observation_readback(publication_evidence,actual,raw,time.monotonic(),runner['deadline'])


class RecoveryJournal(AdmissionJournal):
    def __init__(self,owner,target,*,profile,authority,session):
        super().__init__(owner,target,profile=profile,require_supervisor=False)
        owner.verified_inspection=True
        owner.inspection_observe=session.inspection_observe
        owner.inspection_authorize=session.authorize_copy
        owner.inspection_deadline=session.inspection_deadline
        self.history=History(owner,authority.root,step=session.step); self.authority=authority; self.session=session

    def require_ready(self):
        try:
            spec,command=self.authority.load()
            self.session.owner=self.owner
            fresh=command['action']=='initialize' or command['action'] in ('backup','restore') and self.target==Path(command['destination'])/'business.sqlite3'
            self.history.chain(self.target,fresh=fresh)
        except (OSError,ValueError,KeyError,TypeError,ActionDeniedError) as exc:
            self.session.refusal=str(exc); self.session.refusal_target=str(self.target); raise ActionDeniedError('operation_unresolved') from exc

    def begin(self,actor,config_sha256,*,operation_id=None):
        if operation_id is None:
            self.session.manifest=self.history.begin(self.authority)
        m=self.session.manifest
        require(m['actor']==actor and m['config_sha256']==config_sha256 and (operation_id is None or operation_id==m['id']),'operation_identity')
        ident=OperationIdentity(self.profile,self.key,m['id'],actor,config_sha256)
        self.session.step('start_'+str(len(self.session.started)+1))
        self._write(ident,'started',None); self.session.started.append(self.key)
        return ident

    def commitment(self):
        return {'operation_sha256':digest(encoded(self.session.manifest))}

    def acknowledged(self,store,ident,*,initialization=False):
        self.session.step('ack_readback'); require(not store.pending(),'pending_remaining')
        publish(self.history.path(ident.operation_id,'ack'),{'id':ident.operation_id,'manifest_sha256':digest(encoded(self.session.manifest)),'pending':[]})

    def effect_readback(self,store,oid):
        # Called only after the actual owner transaction's verified effect.
        require(oid==self.session.manifest['id'] and self.owner.require(store.path)==self.key,'operation_identity')
        m=self.session.manifest
        spec,_=self.history.authority(m)
        authorize_inspection(m,[Path(x['path']) for x in m['members']],spec['observer_rules'],self.session.audit)
        state=facts(store)
        require(state['integrity']=='ok' and state['pending']==[oid],'effect_readback')
        publish(self.history.path(oid,'effect'),{'id':oid,'manifest_sha256':digest(encoded(self.session.manifest)),'state':state})
        if m['operation'] in ('backup','restore'):
            states={self.key:state}
            peers=[Path(member['path']) for member in m['members'] if member['key']!=self.key]
            for path,observed in inspect_set(self.owner,peers).items():
                states[self.owner.key(path)]=observed
            publish(self.history.path(oid,'publication'),self.history.publication_facts(m,states))

    def close(self,ident,*,audit,store,terminal):
        require(self.history.path(ident.operation_id,'ack').is_file(),'acknowledgement')
        self.session.step('close_'+str(len(self.session.closed)+1))
        p=self.root/(self.prefix+ident.operation_id+'-started.json')
        require(read(p)=={'identity':vars(ident),'phase':'started','terminal_sha256':None},'started_identity')
        records=[e for e in audit.read_operation(ident.operation_id) if e['event_type'].startswith('r2.memory.')]
        require(not store.pending() and records and records[-1]==terminal and sum(r['event_type']=='r2.memory.terminal' for r in records)==1,'terminal_readback')
        if self.session.step('close_drop_'+str(len(self.session.closed)+1)) is not False:
            self._write(ident,'closed',digest(encoded(terminal)))
        self.session.closed.append(self.key)

    def _records(self):
        # Enrollment needs the original operation identities, not a rewritten
        # association with the current profile.
        result={}
        for path in self.root.glob(self.prefix+'*.json'):
            value=read(path); ident=value['identity']; oid=ident['operation_id']; phase=value['phase']
            require(ident['target_key']==self.key and phase in ('started','closed') and path.name==self.prefix+oid+'-'+phase+'.json','record_identity')
            result.setdefault(oid,{})[phase]=value
        return result


class RecoverySession:
    def __init__(self,authority,*,audit,step=lambda name:None,inspection_observe=lambda *_:None,inspection_deadline=None):
        self.authority=authority; self.audit=audit; self.step=step; self.manifest=None; self.started=[]; self.closed=[]; self.refusal=None; self.refusal_target=None; self.owner=None
        self.inspection_observe=inspection_observe
        self.inspection_deadline=inspection_deadline

    def journal(self,owner,target,*,profile):
        return RecoveryJournal(owner,target,profile=profile,authority=self.authority,session=self)

    def authorize_copy(self,target):
        spec,command=self.authority.load(); f=spec['fixture']
        targets=History.command_targets(spec,command)
        if command['action']=='enroll_restore':
            receipt=read(Path(f['config']))['receipt']
            targets=[Path(receipt['source_path']),Path(receipt['backup_path'])/'business.sqlite3',Path(receipt['restored_path'])]
        target=canonical(target)
        if target not in targets and self.manifest is not None and command['action'] in ('backup','restore'):
            destination=Path(command['destination'])
            require(target==destination.parent/('.r2-stage-'+self.manifest['id'])/'business.sqlite3','scope_mismatch')
            target=destination/'business.sqlite3'
        require(target in targets,'scope_mismatch')
        # Restore verifies its immutable input before the new mutation intent
        # exists. Bind that pre-intent read to the independently pinned command.
        oid=self.manifest['id'] if self.manifest else (command['receipt']['operation_id'] if 'receipt' in command else spec['command_sha256'])
        authorize_inspection({'actor':f['actor'],'id':oid},targets,spec['observer_rules'],self.audit)

    def closed_record(self,*,cleanup_verified,audit):
        if self.manifest is None or not cleanup_verified: return None
        m=self.manifest
        spec,_=self.authority.load(); f=spec['fixture']
        if set(self.closed)!={x['key'] for x in m['members']}: return None
        owner=Ownership(Path(f['state']),Path(f['parent']))
        owner.verified_inspection=True; owner.inspection_observe=self.inspection_observe; owner.inspection_deadline=self.inspection_deadline
        targets=[Path(x['path']) for x in m['members']]
        with owner.acquire(targets,profile=f['profile']):
            h=History(owner,self.authority.root); _,terminal=h.joined(m,observed=False)
            authorize_inspection(m,targets,spec['observer_rules'],audit)
            inspected=inspect_set(owner,targets)
            states={x['key']:inspected[canonical(Path(x['path']))] for x in m['members']}
        require(not owner._held and not owner.unresolved,'owner_inspection_cleanup')
        return {'operation_id':m['id'],'startup_sha256':self.authority.pin,'pid':os.getpid(),
                'cleanup_verified':True,'outcome':terminal['decision'],'states':states}


def authorize_inspection(m,targets,rules,audit):
    gateway=PolicyAuthorizationGateway(_decode_rules(rules)); requests=[]
    for target in targets:
        request=ActionRequest(m['actor'],'memory.read',str(target),'reconcile',idempotency_key=m['id'])
        result=gateway.authorize(request)
        exact=any((r.actor_id,r.capability,r.target,r.operation,r.decision)==(m['actor'],'memory.read',str(target),'reconcile',GovernanceDecision.ALLOW) for r in gateway._rules)
        record=AuditRecord('authorization.memory',result.decision.value,result.reason_code,m['actor'],'memory.read',str(target),'reconcile','internal',m['id'])
        audit.write(record)
        require(strict_json(record.to_json().encode()) in audit.read_operation(m['id']),'audit_pre_effect_failed')
        requests.append(exact and result.allowed)
    require(all(requests),'governance.no_matching_rule')


def reconcile(authority,oid,*,audit,inspection_observe=lambda *_:None,inspection_deadline=None):
    spec,command=authority.load(); f=spec['fixture']; scope=spec['inspection']
    require(oid==scope['id'] and command['action']=='reconcile','scope_mismatch')
    cfg=read(Path(f['config']))
    require(all(cfg.get(k)==f[v] for k,v in (('actor','actor'),('profile','profile'),('destination','target'),('state_root','state'),('allowed_parent','parent'))),'scope_mismatch')
    targets=[Path(p) for p in scope['targets']]
    owner=Ownership(Path(f['state']),Path(f['parent']))
    owner.verified_inspection=True; owner.inspection_observe=inspection_observe; owner.inspection_deadline=inspection_deadline
    with owner.acquire(targets,profile=f['profile']):
        history=History(owner,authority.root); m=history.manifest(oid)
        history.authority(m)
        require(m['actor']==f['actor'] and f['target'] in scope['targets'] and sorted(scope['targets'])==sorted(x['path'] for x in m['members']),'scope_mismatch')
        try: authorize_inspection(m,targets,scope['rules'],audit)
        except ActionDeniedError: raise
        except OSError as exc: raise ActionDeniedError('audit_pre_effect_failed') from exc
        check_residue(owner,[owner.require(p) for p in targets])
        retained_sidecars={str(p):sidecars(p) for p in targets}
        if any(retained_sidecars.values()): return {'effect':'unknown','completion':'unresolved','reason':'sidecar_unresolved','sidecars':retained_sidecars}
        states={}
        try:
            states={str(p):value for p,value in inspect_set(owner,targets).items()}
        except (OSError,ValueError,sqlite3.Error,ActionDeniedError):
            return {'effect':'unknown','completion':'unresolved','reason':'inspection_readback'}
        # An independently retained before/expected state is needed to classify
        # an effect; mere marker/row presence is not a completion witness.
        def stable(state): return {k:v for k,v in state.items() if k not in ('physical','pending')} if state is not None else None
        try:
            prior_states=history.prior_states(m)
            previous={x['path']:stable(prior_states[x['key']]) for x in m['members']}
        except (OSError,ValueError,KeyError,TypeError,ActionDeniedError): previous=None
        committed=False
        effect_path=history.path(oid,'effect')
        if effect_path.is_file():
            evidence=read(effect_path)
            actual=states.get(m['primary'])
            committed=(evidence.get('id')==oid and evidence.get('manifest_sha256')==digest(encoded(m)) and actual is not None and stable(actual)==stable(evidence['state']))
        comparable={path:stable(state) for path,state in states.items()}
        if committed and m['operation'] in ('backup','restore'):
            try:
                current={x['key']:states[x['path']] for x in m['members']}
                committed=(previous is not None and all(comparable[p]==v for p,v in previous.items() if v is not None)
                           and all(read(history.pointer(x['key'],'tip'))['id']==oid for x in m['members'])
                           and read(history.path(oid,'publication'))==history.publication_facts(m,current))
            except (OSError,ValueError,KeyError,TypeError,ActionDeniedError): committed=False
        elif committed:
            # Do not attribute an effect to an old operation once its target
            # has moved to another operation or lost its predecessor context.
            committed=(previous is not None and all(read(history.pointer(x['key'],'tip'))['id']==oid for x in m['members']))
        effect='committed' if committed else 'unchanged' if previous is not None and comparable==previous else 'unknown'
        try:
            history.joined(m)
            for target in targets: history.chain(target)
            completed=True
        except (OSError,ValueError,KeyError,TypeError,ActionDeniedError): completed=False
        return {'effect':effect,'completion':'complete' if completed else 'unresolved','states':states}
