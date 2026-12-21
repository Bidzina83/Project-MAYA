"""R2 snapshot-owner foundation; no native or provider transport entry point."""
from contextlib import contextmanager
from dataclasses import dataclass, replace
import json
import msvcrt
import os
import re
import threading
import time
from uuid import uuid4

from ..audit import AuditRecord
from ..governance import ActionDeniedError, ActionRequest, GovernanceDecision, PolicyAuthorizationGateway, PolicyRule, require_authorized
from ..pilot_model_gate import strict_json
from .r2_business import R2BusinessMemory, MutationResult
from .r2_host import HostPolicyReview, _decode_rules, _rules
from .r2_store import R2Store, canonical, digest


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode()


def ownership_key(parent,target):
    path=canonical(target)
    if path.is_relative_to(parent / '.r2-inspection'):
        raise ActionDeniedError('scope_mismatch')
    if not path.is_relative_to(parent) or path == parent or any(':' in p or p.rstrip(' .')!=p for p in path.parts[1:]):
        raise ActionDeniedError('scope_mismatch')
    return digest(os.path.normcase(str(path)).encode('utf-8'))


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
        self._targets = ()
        self._stores = []
        self._staging = {}
        self._inspection_permits = {}
        self.verified_inspection = False
        self.inspection_observe = lambda *_:None
        self.inspection_authorize = lambda *_:None
        self.inspection_deadline = None
        self.unresolved = False

    def key(self, target):
        return ownership_key(self.parent,target)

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
        targets=tuple(canonical(t) for t in targets)
        keys = sorted({self.key(t) for t in targets} | {'profile-'+digest(profile.encode())})
        try:
            for key in keys:
                self._lock(key)
            self._targets=targets
            yield self
        finally:
            try:
                if self.unresolved:
                    raise ActionDeniedError('cleanup_unresolved')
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
            self._targets=()

    def require(self, target):
        self._require_thread()
        target = canonical(target)
        key = self._inspection_permits.get(target)
        if key is None:
            key = self._staging.get(target)
        if key is None:
            key = self.key(target)
        if key not in self._held:
            raise ActionDeniedError('lease_required')
        return key

    @contextmanager
    def staging(self, stage, destination, operation_id):
        """Authorize only the private stage derived from the held publication target."""
        stage, destination = canonical(stage), canonical(destination)
        key = self.require(destination / 'business.sqlite3')
        if not re.fullmatch('[0-9a-f]{32}', operation_id) or stage != destination.parent / ('.r2-stage-'+operation_id):
            raise ActionDeniedError('lease_required')
        path = stage / 'business.sqlite3'
        if path in self._staging: raise ActionDeniedError('lease_required')
        self._staging[path] = key
        try:
            yield
        finally:
            del self._staging[path]

    @contextmanager
    def auxiliary(self, target, *, read_only=False):
        if read_only and self.verified_inspection:
            from .r2_inspection import baseline, copied_store
            self.inspection_authorize(target)
            targets=set(self._targets)|{canonical(target)}
            live={s.path for s in self._stores if s._connection is not None}
            states=baseline(self,sorted(targets-live,key=str))
            with copied_store(self,target,states=states,observe=self.inspection_observe) as store:
                yield store
            return
        with self.direct_auxiliary(target,read_only=read_only) as store:
            yield store

    @contextmanager
    def direct_auxiliary(self, target, *, read_only=False):
        self.require(target)
        store = self.open(target, read_only=read_only)
        try:
            yield store
        finally:
            try:
                store.close()
            except Exception:
                self.unresolved = True
                raise
            else:
                self._stores.remove(store)

    def open(self, target, *, initialize=False, read_only=False):
        self.require(target)
        if canonical(target) in self._inspection_permits and (initialize or not read_only):
            raise ActionDeniedError('lease_required')
        if self.verified_inspection and read_only and canonical(target) not in self._inspection_permits:
            raise ActionDeniedError('inspection_copy_required')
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
                 console, output, cancelled, audit, documents_root, approved_names, require_supervisor=True,
                 journal_factory=None):
        self.owner = Ownership(state_root,allowed_parent)
        self.profile,self.audit = profile,audit
        self.require_supervisor = require_supervisor
        self.journal_factory = journal_factory
        self.review = SnapshotPolicyReview(config_path,pin,console=console,output=output,cancelled=cancelled,
                                           profile=profile,state_root=self.owner.root,allowed_parent=self.owner.parent)
        config = self.review._load()
        self.path = canonical(config['destination'])
        self.owner.key(self.path)
        self.collection_id,self.actor = config['collection_id'],config['actor']
        self.documents_root,self.names = documents_root,tuple(approved_names)
        self._used = False

    def _journal(self, target):
        if self.journal_factory is not None:
            return self.journal_factory(self.owner, target, profile=self.profile)
        return AdmissionJournal(self.owner,target,profile=self.profile,require_supervisor=self.require_supervisor)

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
            journal = self._journal(self.path)
            journal.require_ready()
            for target in targets:
                self._journal(target).require_ready()
            self._require_config()
            store = self.owner.open(self.path)
            service = self._service(store,rules,version)
            service._snapshot_journal=journal
            service._snapshot_config_pin=self.review.pin
            service._snapshot_check=self._require_config
            service._snapshot_targets=tuple(self._journal(t) for t in targets)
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
        result=None
        try:
            with self.collection(policy_bytes,version,targets=(destination/'business.sqlite3',)) as (service,_):
                result=service.backup(destination,policy_metadata={'version':version})
        except Exception:
            if result is None or result.outcome not in ('committed','uncertain'): raise
            return replace(result,audit_unresolved=True)
        return result

    def restore(self, policy_bytes, version, backup, destination):
        backup,destination=canonical(backup),canonical(destination)
        result=None
        try:
            with self.collection(policy_bytes,version,targets=(backup/'business.sqlite3',destination/'business.sqlite3')) as (service,_):
                result=service.restore(backup,destination)
        except Exception:
            if result is None or result.outcome not in ('committed','uncertain'): raise
            return replace(result,audit_unresolved=True)
        return result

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
                    if self.journal_factory is not None:
                        print('Approval expired. No binding committed. Cleanup in progress.',file=self.review.output,flush=True)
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
                details=dict(metadata)
                if self.journal_factory is not None:
                    details.update(journal.commitment())
                record=AuditRecord('r2.memory.'+kind,outcome,'r2.host_review',self.actor,
                                   'memory.write',collection_id,'bind_policy','internal',oid,details)
                self.audit.write(record)
                return json.loads(record.to_json())
            try:
                intent = event('intent','prepared')
            except OSError as exc:
                if self.journal_factory is not None: raise ActionDeniedError('audit_pre_effect_failed') from exc
                raise
            if self.audit.read_operation(oid)!=[intent]:
                raise OSError('audit_pre_effect_failed')
            try:
                service.store.begin_operation(oid)
            except Exception as exc:
                if self.journal_factory is not None: raise ActionDeniedError('pending_failed') from exc
                raise
            decision = event('decision','allow')
            if self.audit.read_operation(oid)!=[intent,decision] or service.store.pending()!=[(oid,)]:
                return MutationResult('unchanged',0,oid,True)
            try:
                current()
                service.store.commit_binding(scope['binding'],oid)
            except ActionDeniedError:
                if self.journal_factory is not None: raise
                return MutationResult('unchanged',0,oid,True)
            except Exception:
                return MutationResult('uncertain',0,oid,True)
            try:
                if service.store.authority()!=scope['binding'] or service.store.pending()!=[(oid,)]:
                    raise ValueError('binding_readback')
                if self.journal_factory is not None:
                    journal.effect_readback(service.store,oid)
                terminal=event('terminal','committed')
                records=self.audit.read_operation(oid)
                if self.journal_factory is not None: records=[e for e in records if e['event_type'].startswith('r2.memory.')]
                if records!=[intent,decision,terminal]:
                    raise ValueError('binding_audit_readback')
                receipt=journal.root/(journal.prefix+oid+'-receipt')
                data=encoded({'operation':oid,**metadata,'outcome':'committed'})
                with receipt.open('xb',buffering=0) as stream:
                    if stream.write(data)!=len(data): raise OSError('receipt_short_write')
                    os.fsync(stream.fileno())
                if receipt.read_bytes()!=data: raise OSError('receipt_readback')
                service.store.acknowledge(oid)
                if self.journal_factory is not None:
                    journal.acknowledged(service.store,ident)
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


def provision_collection(config_path, pin, *, state_root, allowed_parent, audit, require_supervisor=True, journal_factory=None):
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
        journal=(journal_factory(owner,target,profile=config['profile']) if journal_factory else AdmissionJournal(owner,target,profile=config['profile'],require_supervisor=require_supervisor))
        if journal_factory is not None: journal.require_ready()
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
        details={'receipt_sha256':digest(data)}
        if journal_factory is not None:
            details.update(journal.commitment())
        terminal=AuditRecord('r2.memory.terminal','committed','r2.committed',config['actor'],'memory.write',str(target),'initialize','internal',ident.operation_id,details)
        audit.write(terminal)
        if journal_factory is not None:
            journal.acknowledged(store,ident,initialization=True)
        journal.close(ident,audit=audit,store=store,terminal=json.loads(terminal.to_json()))
        return receipt


def enroll_collection(config_path, pin, receipt_bytes, *, state_root, allowed_parent, audit_records, require_supervisor=True, journal_factory=None):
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
        journal=(journal_factory(owner,target,profile=config['profile']) if journal_factory else AdmissionJournal(owner,target,profile=config['profile'],require_supervisor=require_supervisor))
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
        with owner.auxiliary(target,read_only=True) as store:
            if (store.collection_id()!=receipt['collection_id'] or store.authority()!='unbound' or store.pending()
                    or digest(encoded(store.logical()))!=receipt['logical_sha256']):
                raise ActionDeniedError('enrollment_refused')
            from ..governance import PolicyRule
            grant=PolicyRule('memory.write',store.collection_id(),'bind_policy',config['actor'])
            enrolled=encoded({'version':1,'actor':config['actor'],'collection_id':store.collection_id(),
                               'destination':str(target),'rules':_rules(PolicyAuthorizationGateway((grant,))),
                               'profile':config['profile'],'state_root':str(owner.root),'allowed_parent':str(owner.parent)})
        return enrolled,digest(enrolled)


def enroll_restored_collection(config_path, pin, receipt_bytes, *, state_root, allowed_parent, audit_path, owner_observation_path, journal_factory=None):
    """Independent enrollment of a healthy, already published restore only."""
    try:
        raw=canonical(config_path).read_bytes()
        cfg=strict_json(raw)
        if digest(raw)!=pin or encoded(cfg)!=raw or set(cfg)!={'operation','actor','profile','state_root','allowed_parent','receipt','audit_sha256','owner_observation_sha256','rules'} or cfg['operation']!='enroll_restore':
            raise ValueError('config')
        receipt=cfg['receipt']; expected=encoded(receipt)
        fields={'schema','operation_id','actor','source_profile','source_path','source_id','config_sha256','policy_sha256','backup_path','backup_manifest_sha256','backup_database_sha256','backup_logical_sha256','restored_path','restored_id','restored_database_sha256','restored_logical_sha256','store_schema','authority','pending','outcome'}
        if type(receipt) is not dict or set(receipt)!=fields or any(type(receipt[k]) is not str or not re.fullmatch('[0-9a-f]{64}',receipt[k]) for k in fields if k.endswith('_sha256')):
            raise ValueError('receipt_schema')
        if receipt_bytes!=expected or receipt['schema']!='maya.r2.restore.receipt.v1' or receipt['outcome']!='committed' or receipt['authority']!='unbound' or receipt['pending']!=[] or receipt['store_schema']!=3 or receipt['actor']!=cfg['actor'] or receipt['source_profile']!=cfg['profile']:
            raise ValueError('receipt')
        # This is evidence from the trusted parent which owned the actual child
        # handle, not an exit/cleanup claim made by the publishing child.
        observed_raw=canonical(owner_observation_path).read_bytes()
        observed=strict_json(observed_raw)
        if (digest(observed_raw)!=cfg['owner_observation_sha256'] or encoded(observed)!=observed_raw or
                set(observed)!={'operation_id','receipt_sha256','audit_sha256','source_path','backup_path','restored_path','profile','pid','exit','forced','handle_closed','capture_closed','cleanup_verified','exit_observed','closed_at','audit_unresolved'} or
                observed['operation_id']!=receipt['operation_id'] or observed['receipt_sha256']!=digest(expected) or observed['audit_sha256']!=cfg['audit_sha256'] or
                any(observed[k]!=receipt[k] for k in ('source_path','backup_path','restored_path')) or observed['profile']!=cfg['profile'] or
                type(observed['pid']) is not int or observed['pid']<=0 or observed['exit']!=0 or observed['forced'] is not False or
                observed['handle_closed'] is not True or observed['capture_closed'] is not True or observed['cleanup_verified'] is not True or observed['audit_unresolved'] is not False or
                not 0<observed['exit_observed']<=observed['closed_at']):
            raise ValueError('owner_observation')
        source=canonical(receipt['source_path']); backup=canonical(receipt['backup_path']); target=canonical(receipt['restored_path'])
        owner=Ownership(state_root,allowed_parent)
        if cfg['state_root']!=str(owner.root) or cfg['allowed_parent']!=str(owner.parent) or target.name!='business.sqlite3' or len({source,backup/'business.sqlite3',target})!=3:
            raise ValueError('scope')
        oid=receipt['operation_id']
        if not re.fullmatch('[0-9a-f]{32}',oid) or not re.fullmatch('[0-9a-f]{32}',receipt['restored_id']) or receipt['restored_id']==receipt['source_id']:
            raise ValueError('identity')
        exact=('memory.write',str(target),'enroll_restore',cfg['actor'],GovernanceDecision.ALLOW)
        rules=_decode_rules(cfg['rules'])
        if len(rules)!=1 or (rules[0].capability,rules[0].target,rules[0].operation,rules[0].actor_id,rules[0].decision)!=exact:
            raise ValueError('grant')
        require_authorized(PolicyAuthorizationGateway(rules),ActionRequest(cfg['actor'],'memory.write',str(target),'enroll_restore'))
        audit_raw=canonical(audit_path).read_bytes()
        if digest(audit_raw)!=cfg['audit_sha256']: raise ValueError('audit_pin')
        events=[strict_json(line) for line in audit_raw.splitlines()]
        events=[e for e in events if e.get('idempotency_key')==oid and
                (journal_factory is None or e['event_type'].startswith('r2.memory.'))]
        if len(events)!=2 or [e['event_type'] for e in events]!=['r2.memory.intent','r2.memory.terminal'] or [e['decision'] for e in events]!=['prepared','committed'] or any(e['actor_id']!=cfg['actor'] or e['operation']!='restore' or e['target']!='collection' for e in events) or events[-1]['metadata'].get('receipt_sha256')!=digest(expected):
            raise ValueError('audit')
        terminal_hash=digest(encoded(events[-1]))
        with owner.acquire((source,backup/'business.sqlite3',target),profile=cfg['profile']):
            for path in (source,backup/'business.sqlite3',target):
                journal=(journal_factory(owner,path,profile=cfg['profile']) if journal_factory else AdmissionJournal(owner,path,profile=cfg['profile'],require_supervisor=False))
                journal.require_ready()
                phases=journal._records().get(oid,{})
                identity={'profile':cfg['profile'],'target_key':journal.key,'operation_id':oid,'actor':cfg['actor'],'config_sha256':receipt['config_sha256']}
                if set(phases)!={'started','closed'} or any(p['identity']!=identity for p in phases.values()) or phases['closed']['terminal_sha256']!=terminal_hash:
                    raise ValueError('journal')
            journal=(journal_factory(owner,source,profile=cfg['profile']) if journal_factory else AdmissionJournal(owner,source,profile=cfg['profile'],require_supervisor=False))
            retained=canonical(journal.root/(journal.prefix+oid+'-restore-receipt'))
            if retained.read_bytes()!=expected: raise ValueError('receipt_readback')
            if {p.name for p in backup.iterdir()}!={'manifest.json','business.sqlite3'} or digest((backup/'manifest.json').read_bytes())!=receipt['backup_manifest_sha256'] or digest((backup/'business.sqlite3').read_bytes())!=receipt['backup_database_sha256'] or digest(target.read_bytes())!=receipt['restored_database_sha256']:
                raise ValueError('physical_readback')
            with owner.auxiliary(target,read_only=True) as store:
                if store.collection_id()!=receipt['restored_id'] or store.authority()!='unbound' or store.pending() or store.integrity_check()!='ok' or digest(json.dumps(store.logical(),sort_keys=True).encode())!=receipt['restored_logical_sha256'] or receipt['restored_logical_sha256']!=receipt['backup_logical_sha256']:
                    raise ValueError('logical_readback')
            grant=PolicyRule('memory.write',receipt['restored_id'],'bind_policy',cfg['actor'])
            enrolled=encoded({'version':1,'actor':cfg['actor'],'collection_id':receipt['restored_id'],'destination':str(target),'rules':_rules(PolicyAuthorizationGateway((grant,))),'profile':cfg['profile'],'state_root':str(owner.root),'allowed_parent':str(owner.parent)})
            return enrolled,digest(enrolled)
    except (OSError,ValueError,KeyError,TypeError) as exc:
        raise ActionDeniedError('enrollment_refused') from exc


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
