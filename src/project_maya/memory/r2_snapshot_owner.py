"""R2 snapshot-owner foundation; no native or provider transport entry point."""
from contextlib import contextmanager
from dataclasses import dataclass
import json
import msvcrt
import os
import re
import threading
import time
from uuid import uuid4

from ..audit import AuditRecord
from ..governance import ActionDeniedError, ActionRequest, PolicyAuthorizationGateway, require_authorized
from ..pilot_model_gate import strict_json
from .r2_business import R2BusinessMemory, MutationResult
from .r2_host import HostPolicyReview, _decode_rules, _rules
from .r2_store import R2Store, canonical, digest


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()


class Ownership:
    """Stable pre-open locks retained on an unresolved close."""

    def __init__(self, state_root, allowed_parent):
        self.root = canonical(state_root)
        self.parent = canonical(allowed_parent)
        self.directory = canonical(self.root / 'ownership')
        if not self.directory.is_dir() or not self.parent.is_dir():
            raise ValueError('ownership_not_provisioned')
        self.thread = threading.current_thread()
        self._held = {}
        self._stores = []
        self.unresolved = False

    def key(self, target):
        path = canonical(target)
        if not path.is_relative_to(self.parent) or path == self.parent or any(':' in p or p.rstrip(' .')!=p for p in path.parts[1:]):
            raise ActionDeniedError('scope_mismatch')
        return digest(os.path.normcase(str(path)).encode('utf-8'))

    def _require_thread(self):
        if self.thread is not threading.current_thread() or self.unresolved:
            raise ActionDeniedError('lease_required')

    def _lock(self, key):
        path = canonical(self.directory / (key + '.owner'))
        stream = path.open('a+b')
        try:
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as exc:
            stream.close()
            raise ActionDeniedError('collection_busy') from exc
        self._held[key] = stream

    @contextmanager
    def acquire(self, targets, *, profile):
        self._require_thread()
        if self._held:
            raise ActionDeniedError('collection_busy')
        keys = sorted({self.key(t) for t in targets} | {'profile-'+digest(profile.encode())})
        try:
            for key in keys:
                self._lock(key)
            yield self
        finally:
            try:
                for store in reversed(self._stores):
                    store.close()
            except Exception:
                self.unresolved = True
                raise
            self._stores.clear()
            for key in reversed(tuple(self._held)):
                stream = self._held[key]
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
                stream.close()
                del self._held[key]

    def require(self, target):
        self._require_thread()
        key = self.key(target)
        if key not in self._held:
            raise ActionDeniedError('lease_required')
        return key

    def open(self, target, *, initialize=False, read_only=False):
        self.require(target)
        store = R2Store.initialize(target, _ownership=self) if initialize else R2Store(target, read_only=read_only, _ownership=self)
        self._stores.append(store)
        return store

    def create_collection(self, target):
        self.require(target)
        target = canonical(target)
        if target.exists():
            raise ActionDeniedError('scope_mismatch')
        target.parent.mkdir(parents=False,exist_ok=True)
        return self.open(target,initialize=True)


@dataclass(frozen=True)
class OperationIdentity:
    profile: str
    target_key: str
    operation_id: str
    actor: str
    config_sha256: str


class AdmissionJournal:
    """Retain started/closed records independently of SQL pending deletion."""

    def __init__(self, ownership, target, *, profile, require_supervisor=True):
        self.owner = ownership
        self.target = canonical(target)
        self.profile = profile
        self.require_supervisor = require_supervisor
        self.key = ownership.require(target)
        self.root = ownership.directory
        self.prefix = self.key + '-operation-'

    def _records(self):
        self.owner.require(self.target)
        result = {}
        for path in self.root.glob(self.prefix+'*.json'):
            raw = canonical(path).read_bytes()
            value = strict_json(raw)
            if type(value) is not dict or raw != encoded(value) or set(value) != {'identity','phase','terminal_sha256'}:
                raise ActionDeniedError('operation_unresolved')
            ident = value['identity']
            if (type(ident) is not dict or set(ident) != {'profile','target_key','operation_id','actor','config_sha256'} or
                    any(type(v) is not str or not v for v in ident.values()) or
                    ident['target_key'] != self.key or ident['profile'] != self.profile or
                    value['phase'] not in ('started','closed') or
                    path.name != self.prefix+ident['operation_id']+'-'+value['phase']+'.json'):
                raise ActionDeniedError('operation_unresolved')
            result.setdefault(ident['operation_id'],{})[value['phase']] = value
        return result

    def require_ready(self):
        for oid, phases in self._records().items():
            if (set(phases) != {'started','closed'} or phases['started']['identity'] != phases['closed']['identity']
                    or phases['started']['terminal_sha256'] is not None or not isinstance(phases['closed']['terminal_sha256'],str)
                    or not re.fullmatch('[0-9a-f]{64}',phases['closed']['terminal_sha256'])):
                raise ActionDeniedError('operation_unresolved')
            # Final admission requires a separate supervisor observation.
            # An owner killed after writing closed but before verifying it
            # must not silently create authority on restart.
            receipt = self.root / (self.prefix+oid+'-observed')
            if self.require_supervisor and (not receipt.is_file() or receipt.read_bytes()!=digest(encoded(phases['closed'])).encode()):
                raise ActionDeniedError('operation_unresolved')

    def _write(self, ident, phase, terminal):
        self.owner.require(self.target)
        path = self.root / (self.prefix+ident.operation_id+'-'+phase+'.json')
        value = {'identity':vars(ident),'phase':phase,'terminal_sha256':terminal}
        raw = encoded(value)
        with path.open('xb', buffering=0) as stream:
            if stream.write(raw) != len(raw):
                raise OSError('journal_short_write')
            os.fsync(stream.fileno())
        if path.read_bytes() != raw:
            raise OSError('journal_readback_failed')

    def begin(self, actor, config_sha256, *, operation_id=None):
        self.require_ready()
        ident = OperationIdentity(self.profile,self.key,operation_id or uuid4().hex,actor,config_sha256)
        self._write(ident,'started',None)
        return ident

    def close(self, ident, *, audit, store, terminal):
        # The caller may not close an operation using a terminal digest alone.
        phases = self._records().get(ident.operation_id,{})
        if set(phases) != {'started'} or phases['started']['identity'] != vars(ident):
            raise ActionDeniedError('operation_unresolved')
        records = audit.read_operation(ident.operation_id)
        if (store.pending() or not records or records[-1] != terminal or
                sum(r['event_type']=='r2.memory.terminal' for r in records)!=1):
            raise ActionDeniedError('operation_unresolved')
        self._write(ident,'closed',digest(encoded(terminal)))

    def observe_closed(self, ident, *, audit_records, exit_verified, cleanup_verified):
        """Trusted supervisor-side reconciliation, under a newly acquired lock."""
        if exit_verified is not True or cleanup_verified is not True:
            raise ActionDeniedError('operation_unresolved')
        phases = self._records().get(ident.operation_id,{})
        if set(phases)!={'started','closed'} or any(p['identity']!=vars(ident) for p in phases.values()):
            raise ActionDeniedError('operation_unresolved')
        terminals = [r for r in audit_records if r.get('idempotency_key')==ident.operation_id and r.get('event_type')=='r2.memory.terminal']
        if len(terminals)!=1 or digest(encoded(terminals[0]))!=phases['closed']['terminal_sha256']:
            raise ActionDeniedError('operation_unresolved')
        path = self.root/(self.prefix+ident.operation_id+'-observed')
        raw = digest(encoded(phases['closed'])).encode()
        with path.open('xb',buffering=0) as stream:
            if stream.write(raw)!=len(raw): raise OSError('observation_short_write')
            os.fsync(stream.fileno())
        if path.read_bytes()!=raw: raise OSError('observation_readback_failed')


class SnapshotPolicyReview(HostPolicyReview):
    def __init__(self, config_path, pin, *, profile, state_root, allowed_parent, **kwargs):
        self.profile=profile
        self.state_root=state_root
        self.allowed_parent=allowed_parent
        super().__init__(config_path,pin,**kwargs)

    def _load(self):
        try:
            raw=canonical(self.path).read_bytes()
            if len(raw)>65536: raise ValueError('size')
            config=strict_json(raw)
            if type(config) is not dict or encoded(config)!=raw:
                raise ValueError('canonical')
            if set(config)!={'version','actor','collection_id','destination','rules','profile','state_root','allowed_parent'}:
                raise ValueError('fields')
            if type(config['version']) is not int or config['version']!=1 or not all(type(config[k]) is str and config[k] for k in ('actor','collection_id','destination','profile','state_root','allowed_parent')):
                raise ValueError('schema')
            _decode_rules(config['rules'])
        except (OSError,ValueError,TypeError) as exc:
            raise ActionDeniedError('config_invalid') from exc
        if digest(raw)!=self.pin: raise ActionDeniedError('config_pin')
        if (config['profile']!=self.profile or config['state_root']!=str(self.state_root)
                or config['allowed_parent']!=str(self.allowed_parent)):
            raise ActionDeniedError('profile_mismatch')
        return config


class SnapshotHost:
    """One command, one owner; startup pin is independent of request bytes."""

    def __init__(self, config_path, pin, *, state_root, allowed_parent, profile,
                 console, output, cancelled, audit, documents_root, approved_names, require_supervisor=True):
        self.owner = Ownership(state_root,allowed_parent)
        self.profile,self.audit = profile,audit
        self.require_supervisor = require_supervisor
        self.review = SnapshotPolicyReview(config_path,pin,console=console,output=output,cancelled=cancelled,
                                           profile=profile,state_root=self.owner.root,allowed_parent=self.owner.parent)
        config = self.review._load()
        self.path = canonical(config['destination'])
        self.owner.key(self.path)
        self.collection_id,self.actor = config['collection_id'],config['actor']
        self.documents_root,self.names = documents_root,tuple(approved_names)
        self._used = False

    def _require_config(self):
        config=self.review._load()
        if config['actor']!=self.actor or config['collection_id']!=self.collection_id or config['destination']!=str(self.path):
            raise ActionDeniedError('scope_changed')
        return config

    def _service(self, store, rules, version):
        if store.collection_id()!=self.collection_id:
            raise ActionDeniedError('scope_mismatch')
        return R2BusinessMemory(store,PolicyAuthorizationGateway(rules),self.actor,self.audit,
                                documents_root=self.documents_root,approved_names=self.names,policy_version=version)

    @contextmanager
    def collection(self, policy_bytes, version, *, mode='normal', targets=()):
        if self._used:
            raise ActionDeniedError('command_replay')
        self._used = True
        if type(policy_bytes) is not bytes or len(policy_bytes)>65536 or type(version) is not str or not version:
            raise ActionDeniedError('policy_invalid')
        raw = strict_json(policy_bytes)
        if encoded(raw)!=policy_bytes:
            raise ActionDeniedError('policy_invalid')
        rules = _decode_rules(raw)
        with self.owner.acquire((self.path,*targets),profile=self.profile):
            journal = AdmissionJournal(self.owner,self.path,profile=self.profile,require_supervisor=self.require_supervisor)
            journal.require_ready()
            for target in targets:
                AdmissionJournal(self.owner,target,profile=self.profile).require_ready()
            self._require_config()
            store = self.owner.open(self.path)
            service = self._service(store,rules,version)
            service._snapshot_journal=journal
            service._snapshot_config_pin=self.review.pin
            service._snapshot_check=self._require_config
            service._snapshot_targets=tuple(AdmissionJournal(self.owner,t,profile=self.profile) for t in targets)
            with service.own(_mode=mode):
                if mode=='normal' and not service._authorized_collection():
                    raise ActionDeniedError('collection_not_ready')
                yield service,journal

    def mutate(self, policy_bytes, version, name, *, operation='import', expected_revision=None):
        with self.collection(policy_bytes,version) as (service,_):
            return service.mutate(name,operation=operation,expected_revision=expected_revision)

    def verify_collection(self, policy_bytes, version):
        with self.collection(policy_bytes,version) as (service,_):
            return service.verify_collection()

    def backup(self, policy_bytes, version, destination):
        destination=canonical(destination)
        with self.collection(policy_bytes,version,targets=(destination/'business.sqlite3',)) as (service,_):
            return service.backup(destination,policy_metadata={'version':version})

    def restore(self, policy_bytes, version, backup, destination):
        backup,destination=canonical(backup),canonical(destination)
        with self.collection(policy_bytes,version,targets=(backup/'business.sqlite3',destination/'business.sqlite3')) as (service,_):
            return service.restore(backup,destination)

    def retrieve(self, policy_bytes, version, question, *, session, turn, expires):
        with self.collection(policy_bytes,version) as (service,_):
            return FrozenContext.retrieve(service,question,session=session,turn=turn,expires=expires)


    def bind(self, collection_id, version, policy_bytes):
        if collection_id!=self.collection_id:
            raise ActionDeniedError('scope_mismatch')
        with self.collection(policy_bytes,version,mode='bind') as (service,journal):
            # Reuse the existing host review's exact policy/admin checks. The
            # new effect path uses a separately durable admission record.
            scope = self.review._scope(service,collection_id)
            import secrets
            nonce = secrets.token_hex(4)
            expires = time.monotonic()+30
            review = encoded({'scope':scope,'nonce':nonce,'deadline':expires})
            print(review.decode(),file=self.review.output,flush=True)
            print(f'Type {nonce} to approve or n to deny (30 seconds).',file=self.review.output,flush=True)
            answer = self._console_answer(expires)
            def current():
                if self.review.cancelled.is_set():
                    raise ActionDeniedError('cancelled')
                if time.monotonic()>=expires:
                    raise ActionDeniedError('approval_expired')
                if self.review._scope(service,collection_id)!=scope:
                    raise ActionDeniedError('scope_changed')
            current()
            if answer!=nonce:
                raise ActionDeniedError('operator_denied')
            ident = journal.begin(self.actor,self.review.pin)
            oid = ident.operation_id
            metadata = {'review_sha256':digest(review),'binding_sha256':scope['binding'][6:]}
            def event(kind,outcome):
                record=AuditRecord('r2.memory.'+kind,outcome,'r2.host_review',self.actor,
                                   'memory.write',collection_id,'bind_policy','internal',oid,metadata)
                self.audit.write(record)
                return json.loads(record.to_json())
            intent = event('intent','prepared')
            if self.audit.read_operation(oid)!=[intent]:
                raise OSError('audit_pre_effect_failed')
            service.store.begin_operation(oid)
            decision = event('decision','allow')
            if self.audit.read_operation(oid)!=[intent,decision] or service.store.pending()!=[(oid,)]:
                return MutationResult('unchanged',0,oid,True)
            try:
                current()
                service.store.commit_binding(scope['binding'],oid)
            except ActionDeniedError:
                return MutationResult('unchanged',0,oid,True)
            except Exception:
                return MutationResult('uncertain',0,oid,True)
            try:
                if service.store.authority()!=scope['binding'] or service.store.pending()!=[(oid,)]:
                    raise ValueError('binding_readback')
                terminal=event('terminal','committed')
                if self.audit.read_operation(oid)!=[intent,decision,terminal]:
                    raise ValueError('binding_audit_readback')
                receipt=journal.root/(journal.prefix+oid+'-receipt')
                data=encoded({'operation':oid,**metadata,'outcome':'committed'})
                with receipt.open('xb',buffering=0) as stream:
                    if stream.write(data)!=len(data): raise OSError('receipt_short_write')
                    os.fsync(stream.fileno())
                if receipt.read_bytes()!=data: raise OSError('receipt_readback')
                service.store.acknowledge(oid)
                journal.close(ident,audit=self.audit,store=service.store,terminal=terminal)
                return MutationResult('committed',0,oid)
            except Exception:
                return MutationResult('committed',0,oid,True)

    def _console_answer(self, expires):
        # No blocked readline worker survives a review. The profile uses a
        # real Windows console, not redirected request-controlled input.
        if not self.review.console.isatty():
            raise ActionDeniedError('console_required')
        chars = []
        while time.monotonic()<expires and not self.review.cancelled.is_set():
            if not msvcrt.kbhit():
                time.sleep(.02)
                continue
            char = msvcrt.getwch()
            if char in ('\r','\n'):
                return ''.join(chars).strip()
            if char=='\x03':
                self.review.cancelled.set()
                break
            if char=='\b':
                if chars: chars.pop()
            elif len(chars)<64 and char.isascii() and char.isprintable():
                chars.append(char)
            else:
                raise ActionDeniedError('operator_denied')
        return ''


def provision_collection(config_path, pin, *, state_root, allowed_parent, audit, require_supervisor=True):
    """Initialize only a separately authorized target; no bind grant issued."""
    raw=canonical(config_path).read_bytes()
    config=strict_json(raw)
    if (digest(raw)!=pin or encoded(config)!=raw or type(config) is not dict or
            set(config)!={'profile','actor','destination','operation','rules','state_root','allowed_parent'} or config['operation']!='initialize'):
        raise ActionDeniedError('config_invalid')
    owner=Ownership(state_root,allowed_parent)
    if config['state_root']!=str(owner.root) or config['allowed_parent']!=str(owner.parent):
        raise ActionDeniedError('profile_mismatch')
    target=canonical(config['destination'])
    gateway=PolicyAuthorizationGateway(_decode_rules(config['rules']))
    require_authorized(gateway,ActionRequest(config['actor'],'memory.write',str(target),'initialize'))
    with owner.acquire((target,),profile=config['profile']):
        journal=AdmissionJournal(owner,target,profile=config['profile'],require_supervisor=require_supervisor)
        ident=journal.begin(config['actor'],pin)
        record=AuditRecord('r2.memory.intent','prepared','r2.prepared',config['actor'],'memory.write',str(target),'initialize','internal',ident.operation_id)
        audit.write(record)
        if audit.read_operation(ident.operation_id)!=[json.loads(record.to_json())]:
            raise OSError('audit_pre_effect_failed')
        store=owner.create_collection(target)
        if store.authority()!='unbound' or store.pending(): raise ValueError('provisioning_readback')
        receipt={'operation_id':ident.operation_id,'collection_id':store.collection_id(),'destination':str(target),
                 'config_sha256':pin,'logical_sha256':digest(encoded(store.logical())),'outcome':'unbound'}
        data=encoded(receipt)
        receipt_path=journal.root/(journal.prefix+ident.operation_id+'-provisioning')
        with receipt_path.open('xb',buffering=0) as stream:
            if stream.write(data)!=len(data): raise OSError('receipt_short_write')
            os.fsync(stream.fileno())
        if receipt_path.read_bytes()!=data: raise OSError('receipt_readback')
        terminal=AuditRecord('r2.memory.terminal','committed','r2.committed',config['actor'],'memory.write',str(target),'initialize','internal',ident.operation_id,{'receipt_sha256':digest(data)})
        audit.write(terminal)
        journal.close(ident,audit=audit,store=store,terminal=json.loads(terminal.to_json()))
        return receipt


def enroll_collection(config_path, pin, receipt_bytes, *, state_root, allowed_parent, audit_records, require_supervisor=True):
    """Independent trusted fixture enrollment; never called by a bind request."""
    raw=canonical(config_path).read_bytes()
    config=strict_json(raw)
    if digest(raw)!=pin or encoded(config)!=raw or config.get('operation')!='initialize':
        raise ActionDeniedError('enrollment_refused')
    owner=Ownership(state_root,allowed_parent)
    target=canonical(config['destination'])
    if config['state_root']!=str(owner.root) or config['allowed_parent']!=str(owner.parent):
        raise ActionDeniedError('enrollment_refused')
    receipt=strict_json(receipt_bytes)
    if (type(receipt) is not dict or encoded(receipt)!=receipt_bytes or
            set(receipt)!={'operation_id','collection_id','destination','config_sha256','logical_sha256','outcome'} or
            receipt['destination']!=str(target) or receipt['config_sha256']!=pin or receipt['outcome']!='unbound'):
        raise ActionDeniedError('enrollment_refused')
    with owner.acquire((target,),profile=config['profile']):
        journal=AdmissionJournal(owner,target,profile=config['profile'],require_supervisor=require_supervisor)
        journal.require_ready()
        oid=receipt['operation_id']
        if type(oid) is not str or not re.fullmatch('[0-9a-f]{32}',oid): raise ActionDeniedError('enrollment_refused')
        stored=journal.root/(journal.prefix+oid+'-provisioning')
        if not stored.is_file() or stored.read_bytes()!=receipt_bytes:
            raise ActionDeniedError('enrollment_refused')
        terminals=[r for r in audit_records if r.get('idempotency_key')==oid and r.get('event_type')=='r2.memory.terminal']
        if (len(terminals)!=1 or terminals[0].get('metadata',{}).get('receipt_sha256')!=digest(receipt_bytes)
                or terminals[0].get('operation')!='initialize' or terminals[0].get('actor_id')!=config['actor']):
            raise ActionDeniedError('enrollment_refused')
        store=owner.open(target,read_only=True)
        if (store.collection_id()!=receipt['collection_id'] or store.authority()!='unbound' or store.pending()
                or digest(encoded(store.logical()))!=receipt['logical_sha256']):
            raise ActionDeniedError('enrollment_refused')
        from ..governance import PolicyRule
        grant=PolicyRule('memory.write',store.collection_id(),'bind_policy',config['actor'])
        enrolled=encoded({'version':1,'actor':config['actor'],'collection_id':store.collection_id(),
                          'destination':str(target),'rules':_rules(PolicyAuthorizationGateway((grant,))),
                          'profile':config['profile'],'state_root':str(owner.root),'allowed_parent':str(owner.parent)})
        return enrolled,digest(enrolled)


class EffectCommitment:
    """Owner-local effect commitment with independently signalled cancellation."""
    def __init__(self, deadline):
        self.deadline=deadline
        self.cancelled=threading.Event()
        self._lock=threading.Lock()
        self.committed=set()

    def cancel(self):
        with self._lock:
            self.cancelled.set()

    def commit(self, effect):
        if effect not in ('binding','mutation','send','delivery','publication'):
            raise ValueError('unknown_effect')
        with self._lock:
            if self.cancelled.is_set(): raise ActionDeniedError('cancelled')
            if time.monotonic()>=self.deadline: raise ActionDeniedError('approval_expired')
            if effect in self.committed: raise ActionDeniedError('effect_replay')
            self.committed.add(effect)


@dataclass(frozen=True)
class FrozenContext:
    proof_bytes: bytes
    context: str
    identity: tuple
    expires: float

    @classmethod
    def retrieve(cls, service, question, *, session, turn, expires):
        if time.monotonic()>=expires: raise ActionDeniedError('snapshot_expired')
        check=getattr(service,'_snapshot_check',None)
        if check: check()
        deadline = min(expires,time.monotonic()+2)
        proof = service.retrieve(question,session=session,turn=turn)
        if time.monotonic()>=deadline:
            raise ActionDeniedError('proof_timeout')
        if proof['status']!='ready':
            raise ActionDeniedError('memory_'+proof['status'])
        context = proof['context']
        if re.search(r'</?\s*memory-context\s*>',context,re.IGNORECASE) or '[system note: the following is recalled memory context' in context.lower():
            raise ActionDeniedError('context_invalid')
        return cls(encoded(proof),context,(service.actor,session,turn,question,service.store.collection_id(),
                   str(service.store.path),service._authority_binding(),getattr(service,'_snapshot_config_pin',None)),expires)

    def verify(self, service, question, *, session, turn):
        if time.monotonic()>=self.expires:
            raise ActionDeniedError('snapshot_expired')
        identity = (service.actor,session,turn,question,service.store.collection_id(),str(service.store.path),service._authority_binding(),getattr(service,'_snapshot_config_pin',None))
        if identity!=self.identity:
            raise ActionDeniedError('proof_mismatch')
        current = self.retrieve(service,question,session=session,turn=turn,expires=self.expires)
        if current!=self:
            raise ActionDeniedError('proof_mismatch')
