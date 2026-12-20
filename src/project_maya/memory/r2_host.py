"""Host-owned policy review and bounded memory command ownership.

The composition root, console and Python process are trusted, not isolation boundaries.
"""
from contextlib import closing
from dataclasses import dataclass
import hmac
import json
import os
import queue
import secrets
import threading
import time
from uuid import uuid4

from ..audit import AuditRecord
from ..governance import (ActionDeniedError, ActionRequest, GovernanceDecision,
                          PolicyAuthorizationGateway, PolicyRule, require_authorized)
from .r2_business import MutationResult, R2BusinessMemory, terms
from .r2_store import R2Store, canonical, digest
from ..pilot_model_gate import GateError
from ..pilot_business_memory import context_block
from ..pilot_model_gate import strict_json


def _json(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True)


def _rules(gateway):
    return [{**vars(rule), 'decision': rule.decision.value} for rule in gateway._rules]


class HostPolicyReview:
    """Construct only at the trusted host composition root, never from a request."""

    def __init__(self, config_path, pinned_sha256, *, console, output, cancelled):
        self.path = canonical(config_path)
        self.pin = pinned_sha256
        self.console, self.output, self.cancelled = console, output, cancelled
        self._used = False
        self._load()

    def _load(self):
        try:
            raw = canonical(self.path).read_bytes()
            config = strict_json(raw)
        except (OSError, ValueError, TypeError) as exc:
            raise ActionDeniedError('host_config_unavailable') from exc
        if len(raw) > 65536 or digest(raw) != self.pin:
            raise ActionDeniedError('host_config_pin')
        if type(config) is not dict or raw != _json(config).encode() or set(config) != {'version', 'actor', 'collection_id', 'destination', 'rules'} or type(config['version']) is not int or config['version'] != 1:
            raise ActionDeniedError('host_config_schema')
        if not isinstance(config['actor'], str) or not config['actor'] or not isinstance(config['rules'], list):
            raise ActionDeniedError('host_config_schema')
        if not all(type(config[k]) is str and config[k] for k in ('collection_id','destination')):
            raise ActionDeniedError('host_config_schema')
        _decode_rules(config['rules'])
        return config

    def _scope(self, service, collection_id):
        config = self._load()
        if (config['actor'] != service.actor or config['destination'] != str(canonical(service.store.path))
                or collection_id != service.store.collection_id() or config['collection_id'] != collection_id
                or service.store.authority() != 'unbound'):
            raise ActionDeniedError('host_scope')
        admin = PolicyAuthorizationGateway(_decode_rules(config['rules']))
        if not any((r.capability, r.target, r.operation, r.actor_id, r.decision) ==
                   ('memory.write', collection_id, 'bind_policy', service.actor, GovernanceDecision.ALLOW) for r in admin._rules):
            raise ActionDeniedError('host_exact_grant_required')
        require_authorized(admin, ActionRequest(service.actor, 'memory.write', collection_id, 'bind_policy'))
        rules = _rules(service.governed._gateway)
        allowed_ops = {'memory.read': {'search','recall'}, 'memory.ingest': {'import','refresh'},
                       'memory.write': {'remember','delete','remove','verify','backup','restore'}}
        for rule in rules:
            if (rule['actor_id'] != service.actor or rule['capability'] not in {'memory.read', 'memory.write', 'memory.ingest'}
                    or rule['operation'] not in allowed_ops[rule['capability']] or rule['target'] == '*' and rule['capability'] == 'memory.read'):
                raise ActionDeniedError('prospective_policy_scope')
        logical = service._verify_collection()
        data = digest(_json(logical).encode())
        return {'actor': service.actor, 'collection_id': collection_id, 'destination': config['destination'],
                'data_sha256': data, 'admin_sha256': self.pin, 'policy_version': service.policy_version,
                'binding': service._authority_binding(), 'rules': rules,
                'sources': [{'source_id':s['source_id'],'source_path':s['source_path'],'revision':s['revision']} for s in logical['sources']]}

    def _bind_owned(self, service, collection_id):
        if service.store._lease != (service, threading.current_thread(), 'bind'):
            raise ActionDeniedError('maintenance_owner_required')
        if not self._used:
            self._used = True
            scope = self._scope(service, collection_id)
            oid, nonce = uuid4().hex, secrets.token_hex(4)
            deadline = time.monotonic() + 30
            review = _json({'operation_id': oid, 'scope': scope, 'nonce': nonce, 'deadline': deadline})
            print(review, file=self.output, flush=True)
            print(f'Type {nonce} to approve or n to deny (30 seconds).', file=self.output, flush=True)
            answers = queue.Queue(maxsize=1)

            def read():
                try:
                    answers.put(self.console.readline().strip())
                except Exception:
                    answers.put('')

            threading.Thread(target=read, daemon=True).start()
            answer = ''
            while not self.cancelled.is_set() and time.monotonic() < deadline:
                try:
                    answer = answers.get(timeout=min(.05, max(0, deadline-time.monotonic())))
                    break
                except queue.Empty:
                    continue
            if not hmac.compare_digest(answer, nonce) or self.cancelled.is_set() or time.monotonic() >= deadline:
                raise ActionDeniedError('host_review_denied')
            if self._scope(service, collection_id) != scope:
                raise ActionDeniedError('host_review_changed')
            metadata = {'review_sha256': digest(review.encode()), 'binding_sha256': scope['binding'][6:]}
            def event(kind, outcome):
                record = AuditRecord('r2.memory.'+kind, outcome, 'r2.host_review', service.actor,
                                     'memory.write', collection_id, 'bind_policy', 'internal', oid, metadata)
                service.audit.write(record)
                return json.loads(record.to_json())
            intent = event('intent', 'prepared')
            service.store.begin_operation(oid)
            try:
                if self._scope(service, collection_id) != scope or self.cancelled.is_set() or time.monotonic() >= deadline:
                    raise ActionDeniedError('host_review_changed')
                decision = event('decision', 'allow')
                if self._scope(service, collection_id) != scope or self.cancelled.is_set() or time.monotonic() >= deadline:
                    raise ActionDeniedError('host_review_expired')
            except Exception:
                return MutationResult('unchanged', 0, oid, True)
            try:
                service.store.set_authority(scope['binding'])
            except Exception:
                return MutationResult('uncertain', 0, oid, True)
            try:
                if service.store.authority() != scope['binding']:
                    raise ValueError('binding_readback')
                terminal = event('terminal', 'committed')
                receipt = service.store.path.parent / ('bind-'+oid+'.json')
                with receipt.open('x', encoding='utf-8') as stream:
                    stream.write(_json({'operation_id': oid, **metadata, 'outcome': 'committed'}))
                    stream.flush()
                    os.fsync(stream.fileno())
                if json.loads(receipt.read_bytes()) != {'operation_id': oid, **metadata, 'outcome': 'committed'}:
                    raise ValueError('binding_receipt_readback')
                if service.audit.read_operation(oid) != [intent, decision, terminal]:
                    raise ValueError('binding_audit_readback')
                service.store.acknowledge(oid)
                return MutationResult('committed', 0, oid)
            except Exception:
                return MutationResult('committed', 0, oid, True)
        raise ActionDeniedError('host_review_consumed')


def _decode_rules(rules):
    fields = {'capability','target','operation','actor_id','decision','reason_code'}
    if type(rules) is not list or len(rules) > 2048 or any(type(r) is not dict or set(r) != fields or
            any(type(v) is not str or not v for v in r.values()) or r['decision'] not in ('allow','deny') for r in rules):
        raise ActionDeniedError('policy_schema')
    return tuple(PolicyRule(**{**r, 'decision': GovernanceDecision(r['decision'])}) for r in rules)


class HostCoordinator:
    """Trusted startup configuration is fixed before any bind command arrives."""

    def __init__(self, config_path, pinned_sha256, *, console, output, cancelled, audit, documents_root, approved_names):
        self._review = HostPolicyReview(config_path, pinned_sha256, console=console, output=output, cancelled=cancelled)
        config = self._review._load()
        self._path = canonical(config['destination'])
        self._actor, self._id = config['actor'], config['collection_id']
        self._audit, self._docs, self._names = audit, documents_root, tuple(approved_names)
        self._started = False

    def bind(self, collection_id, policy_version, policy_bytes):
        if self._started or collection_id != self._id or type(policy_version) is not str or not policy_version:
            raise ActionDeniedError('host_scope')
        if type(policy_bytes) is not bytes or len(policy_bytes) > 65536:
            raise ActionDeniedError('policy_schema')
        rules = strict_json(policy_bytes)
        if _json(rules).encode() != policy_bytes:
            raise ActionDeniedError('policy_schema')
        gateway = PolicyAuthorizationGateway(_decode_rules(rules))
        self._started = True
        result = queue.Queue(maxsize=1)

        def work():
            try:
                with closing(R2Store(self._path)) as store:
                    service = R2BusinessMemory(store, gateway, self._actor, self._audit, documents_root=self._docs,
                                               approved_names=self._names, policy_version=policy_version)
                    with service.own(_mode='bind', _close_store=True):
                        value = self._review._bind_owned(service, collection_id)
                result.put((value,None))
            except Exception as exc:
                result.put((None,exc))

        self._worker = threading.Thread(target=work, daemon=True)
        self._worker.start()
        self._worker.join(35)
        if self._worker.is_alive():
            self._review.cancelled.set()
            raise ValueError('maintenance_cleanup_unresolved')
        value, error = result.get_nowait()
        if error is not None:
            raise error
        return value


@dataclass(frozen=True)
class _Command:
    route: str
    value: str
    deadline: float


class MemoryOwner:
    """One outstanding immutable command; the owner alone opens and uses SQLite."""

    def __init__(self, *, path, gateway, actor, audit, documents_root, approved_names,
                 policy_version, session, turn, question, token, deadline, cancelled):
        terms(question)
        self._args = (path, gateway, actor, audit, documents_root, tuple(approved_names), policy_version)
        self._session, self._turn, self._question, self._token = session, turn, question, token
        self._deadline, self._cancelled = deadline, cancelled
        self._stop, self._ready = threading.Event(), threading.Event()
        self._slot = threading.Lock()
        self._commands = queue.Queue(maxsize=1)
        self._healthy = False
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        if not self._ready.wait(2) or not self._healthy:
            self.close()
            raise ValueError('owner_start_failed')

    def _current(self, deadline):
        return not (self._stop.is_set() or self._cancelled.is_set()) and time.monotonic() < deadline

    def _run(self):
        path, gateway, actor, audit, root, names, version = self._args
        try:
            with closing(R2Store(path)) as store:
                service = R2BusinessMemory(store, gateway, actor, audit, documents_root=root,
                                           approved_names=names, policy_version=version)
                with service.own(_close_store=True):
                    store.check_governed(service.governed, 'owner_start')
                    self._healthy = True
                    self._ready.set()
                    proof = None
                    proof_id = uuid4().hex
                    while self._current(self._deadline):
                        try:
                            cmd, reply = self._commands.get(timeout=.05)
                        except queue.Empty:
                            continue
                        try:
                            if not self._current(cmd.deadline):
                                continue
                            if cmd.route == 'prefetch':
                                if proof is None:
                                    proof = service.retrieve(cmd.value, session=self._session, turn=self._turn)
                                elif proof['status'] == 'ready':
                                    service.verify_proof(proof, session=self._session, turn=self._turn)
                                result = {'status': proof['status']}
                                if proof['status'] == 'ready':
                                    result.update(context=proof['context'], proof_id=proof_id,
                                                  sources=[{k:r[k] for k in ('id','source_path','source_hash','extractor_version')} for r in proof['records']])
                            elif cmd.route == 'verify_proof':
                                if proof is None or cmd.value != proof_id:
                                    raise ValueError('unknown_proof')
                                service.verify_proof(proof, session=self._session, turn=self._turn)
                                result = {'status': 'ready'}
                            else:
                                result = {'status': 'ready'}
                            if self._current(cmd.deadline):
                                reply.put(_json(result))
                        except Exception:
                            if self._current(cmd.deadline):
                                reply.put('{"status":"failed"}')
                        finally:
                            self._slot.release()
        except Exception:
            self._healthy = False
        finally:
            self._healthy = False
            self._ready.set()

    def dispatch(self, route, value, *, token, session, turn):
        deadline = min(self._deadline, time.monotonic()+2)
        if (not self._healthy or not self._current(deadline) or type(token) is not str
                or not hmac.compare_digest(token, self._token) or (session, turn) != (self._session, self._turn)
                or type(value) is not str or len(value) > 512 or type(route) is not str or route not in {'prefetch', 'verify_proof', 'status'}
                or route == 'prefetch' and value != self._question or route == 'status' and value != ''):
            raise ActionDeniedError('owner_command_denied')
        if not self._slot.acquire(blocking=False):
            raise ActionDeniedError('owner_busy')
        reply = queue.Queue(maxsize=1)
        self._commands.put_nowait((_Command(route, value, deadline), reply))
        while self._current(deadline):
            try:
                result = reply.get(timeout=min(.05, max(0, deadline-time.monotonic())))
                if self._current(deadline):
                    return json.loads(result)
            except queue.Empty:
                continue
        self._stop.set()
        self._cancelled.set()
        raise ActionDeniedError('owner_command_timeout')

    def close(self):
        self._stop.set()
        self._thread.join(timeout=2)
        return not self._thread.is_alive()


class HostMemoryRead:
    """Adapter for the existing authenticated native loopback prefetch handler."""

    def __init__(self, gate, owner, question):
        self.gate, self.owner, self.question = gate, owner, question
        self.status, self.context, self.digest = 'pending', '', ''
        self.records, self.proof_id = [], None
        self.calls = 0
        self._auth = threading.local()

    def authenticate(self, token):
        if not self.gate.authenticate(token) or self.gate.used or self.gate.cancel_requested.is_set():
            raise GateError(403, 'memory_turn_unavailable')
        self._auth.token = token

    def prefetch(self, request):
        token = getattr(self._auth, 'token', '')
        self._auth.token = ''
        if self.gate.used or request != {'query': self.question, 'session': self.gate.session}:
            raise GateError(403, 'memory_binding_denied')
        self.calls += 1
        result = self.owner.dispatch('prefetch', self.question, token=token,
                                     session=self.gate.session, turn=self.gate.turn)
        self.status = result['status']
        if self.status != 'ready':
            raise GateError(403, 'memory_'+self.status)
        self.context, self.proof_id = result['context'], result['proof_id']
        self.digest = digest(self.context.encode())
        self.records = result['sources']
        return {'context': self.context}

    def publish_prefetch(self, result, write):
        # Match the gate's existing delivery commitment: cancellation before
        # commitment denies; cancellation after commitment cannot recall bytes.
        with self.gate.lock:
            if self.gate.used or self.gate.cancel_requested.is_set() or not self.owner._current(self.owner._deadline):
                raise GateError(403, 'memory_turn_unavailable')
            write(result)

    def verify_records(self):
        try:
            current = self.status == 'ready' and self.owner.dispatch('verify_proof', self.proof_id, token=self.gate.token,
                session=self.gate.session, turn=self.gate.turn) == {'status': 'ready'}
        except ActionDeniedError:
            current = False
        if not current:
            raise GateError(403, 'memory_changed')

    def require(self, raw):
        self.verify_records()
        body = strict_json(raw)
        users = [m['content'] for m in body['messages'] if m['role'] == 'user']
        if users != [self.question+'\n\n'+context_block(self.context)]:
            raise GateError(403, 'memory_context_mismatch')
