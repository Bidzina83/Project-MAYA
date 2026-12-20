"""Experimental synthetic-only model gate. Not wired into installed product APIs."""
from dataclasses import dataclass
import hashlib
import hmac
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import queue
import secrets
import threading
import time
from uuid import uuid4

from .audit import AuditRecord
from .governance import ActionRequest

ANSWER = "Payment within 30 days."
MODEL = "maya-synthetic"


class GateError(Exception):
    def __init__(self, status, code):
        self.status, self.code = status, code


def strict_json(raw):
    def pairs(items):
        out = {}
        for key, value in items:
            if key in out:
                raise ValueError("duplicate key")
            out[key] = value
        return out
    def constant(value):
        raise ValueError("nonfinite number")
    value = json.loads(raw.decode("utf-8"), object_pairs_hook=pairs, parse_constant=constant)
    def depth(item, level=0):
        if level > 16:
            raise ValueError("nesting")
        if isinstance(item, dict):
            for v in item.values():
                depth(v, level + 1)
        elif isinstance(item, list):
            for v in item:
                depth(v, level + 1)
    depth(value)
    return value


class DurablePilotAudit:
    """Single serialized writer; an uncertain write poisons this experiment."""
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self._file = path.open("xb", buffering=0)
        self._lock = threading.Lock()
        self.failed = False

    def write(self, record):
        raw = (record.to_json() + "\n").encode("utf-8")
        with self._lock:
            if self.failed:
                raise OSError("audit_poisoned")
            try:
                if len(raw) > 8192 or self._file.write(raw) != len(raw):
                    raise OSError("audit_short_write")
                self._file.flush()
                os.fsync(self._file.fileno())
            except Exception:
                self.failed = True
                raise

    def close(self):
        self._file.close()

    def read_operation(self, operation_id):
        with self._lock:
            if self.failed:
                raise OSError('audit_poisoned')
            with open(self._file.name, 'rb') as stream:
                records = [json.loads(line) for line in stream]
            return [r for r in records if r.get('idempotency_key') == operation_id]


@dataclass(frozen=True)
class ReviewRequest:
    actor: str
    session: str
    turn: str
    destination: str
    model: str
    body: bytes
    sha256: str


class PilotModelGate:
    model_name = MODEL
    destination = "synthetic:local-fixture"
    policy_target = "model:maya-synthetic"
    answer_text = ANSWER

    def __init__(self, gateway, audit, review, *, upstream_port, actor="synthetic-operator",
                 approval_seconds=30, upstream_seconds=5, clock=time.monotonic):
        if type(upstream_port) is not int or not 0 < upstream_port < 65536:
            raise ValueError("invalid fixed receiver")
        self.gateway, self.audit, self.review = gateway, audit, review
        self.upstream_port = upstream_port
        self.actor, self.session, self.turn = actor, uuid4().hex, uuid4().hex
        self.token = secrets.token_hex(32)
        self.approval_seconds, self.upstream_seconds = approval_seconds, upstream_seconds
        self.lock = threading.RLock()
        self.cancel_requested = threading.Event()
        self.clock = clock
        self.used = False
        self.cancelled = False
        self.state = "created"
        self.dispatches = 0
        self.body_hash = None
        self.body_bytes = 0
        self.response_hash = None
        self.request = None
        self.admitted_at = None
        self.reason = "created"
        self.audit_failed = False
        self.delivery_committed = False
        self.final_result = None

    def authenticate(self, token):
        return bool(self.token) and hmac.compare_digest(token, self.token)

    def cancel(self):
        self.cancel_requested.set()
        with self.lock:
            if self.final_result is not None:
                return
            self.cancelled = True
            self.state = "uncertain" if self.dispatches else "cancelled"
            self.reason = "cancelled_after_dispatch" if self.dispatches else "cancelled"

    def close(self):
        with self.lock:
            if self.final_result is None:
                self.cancel()
                self.finalize({})
            self.token = ""

    def audit_identity(self):
        return {"actor": self.actor, "session": self.session, "turn": self.turn,
                "target": self.policy_target, "destination": self.destination, "model": self.model_name}

    def event(self, kind, outcome, **extra):
        identity = self.audit_identity()
        try:
            self.audit.write(AuditRecord(
            event_type="pilot." + kind, decision=outcome, reason_code="pilot." + outcome,
            actor_id=identity["actor"], capability="model.egress", target=identity["target"],
            operation="dispatch", data_classification="internal-synthetic",
            idempotency_key=identity["turn"],
            metadata={"turn": identity["turn"], "session": identity["session"],
                      "destination": identity["destination"], "model": identity["model"],
                      "body_sha256": self.body_hash or "", "body_bytes": str(self.body_bytes),
                      "response_sha256": self.response_hash or "", "dispatches": str(self.dispatches),
                      "delivery_committed": str(self.delivery_committed).lower(), **extra}))
        except Exception:
            self.audit_failed = True
            raise

    def admit(self, token):
        with self.lock:
            if not self.authenticate(token):
                raise GateError(401, "unauthenticated")
            if self.used or self.cancel_requested.is_set():
                raise GateError(409, "turn_unavailable")
            self.used = True
            self.admitted_at = time.monotonic()
            self.state = "received"

    def _validate(self, raw):
        if not 1 <= len(raw) <= 131072:
            raise GateError(413, "request_size")
        try:
            body = strict_json(raw)
            if (not isinstance(body, dict) or set(body) != {"messages", "model", "max_tokens", "stream", "options"}
                    or body["model"] != MODEL or body["stream"] is not False
                    or type(body["max_tokens"]) is not int or body["max_tokens"] != 32
                    or body["options"] != {"num_ctx": 65536}
                    or not isinstance(body["messages"], list) or not 1 <= len(body["messages"]) <= 8):
                raise ValueError("profile")
            for message in body["messages"]:
                if (not isinstance(message, dict) or set(message) != {"role", "content"}
                        or message["role"] not in {"system", "user", "assistant"}
                        or not isinstance(message["content"], str)):
                    raise ValueError("message")
        except (ValueError, TypeError, RecursionError):
            raise GateError(400, "request_rejected") from None

    def prepare_body(self, raw):
        """Validate before review; synthetic profile forwards original bytes."""
        self._validate(raw)
        return bytes(raw)

    def reserve_dispatch(self):
        """Stage-specific durable reservation before commitment, if required."""

    def check_commitment(self, raw):
        """Stage-specific post-reservation authority check, if required."""

    def open_upstream_connection(self):
        return http.client.HTTPConnection("127.0.0.1", self.upstream_port, timeout=self.upstream_seconds)

    def upstream_headers(self):
        return {"Content-Type": "application/json"}

    def http_error(self, status):
        return "upstream_failed"

    def validate_response(self, raw):
        parsed = strict_json(raw)
        choices = parsed.get("choices")
        if (parsed.get("model") != MODEL or not isinstance(choices, list) or len(choices) != 1
                or choices[0].get("finish_reason") != "stop"
                or choices[0].get("message") != {"role": "assistant", "content": ANSWER}):
            raise GateError(502, "response_invalid")

    def execute(self, raw):
        """Only call following admit(). Review and forward immutable wire bytes."""
        try:
            with self.lock:
                if not self.used or self.state != "received" or self.cancelled:
                    raise GateError(409, "turn_unavailable")
                self.state = "validated_pending"
            raw = self.prepare_body(raw)
            deadline = self.clock() + self.approval_seconds
            self.body_hash = hashlib.sha256(raw).hexdigest()
            self.body_bytes = len(raw)
            self.check_prerequisites(raw)
            self.request = ActionRequest(self.actor, "model.egress", self.policy_target,
                "dispatch", "internal-synthetic", self.turn,
                {"body_sha256": self.body_hash, "body_bytes": str(len(raw)),
                 "session": self.session, "turn": self.turn, "model": self.model_name,
                 "destination": self.destination})
            self.event("model_request_validated", "validated")
            allowed = self.gateway.authorize(self.request).allowed
            self.event("policy_decision", "allow" if allowed else "deny")
            if not allowed:
                raise GateError(403, "policy_denied")
            self.state = "awaiting_operator"
            choice = queue.Queue(maxsize=1)
            request = ReviewRequest(self.actor, self.session, self.turn,
                self.destination, self.model_name, bytes(raw), self.body_hash)
            def ask():
                try:
                    choice.put(self.review(request) is True)
                except Exception:
                    choice.put(False)
            threading.Thread(target=ask, daemon=True).start()
            while True:
                with self.lock:
                    if self.cancel_requested.is_set():
                        raise GateError(409, "cancelled")
                left = deadline - self.clock()
                if left <= 0:
                    raise GateError(403, "approval_expired")
                try:
                    approved = choice.get(timeout=min(left, 0.05))
                    break
                except queue.Empty:
                    continue
            self.event("operator_decision", "allow" if approved else "deny")
            with self.lock:
                if self.cancel_requested.is_set():
                    raise GateError(409, "cancelled")
                if self.clock() >= deadline:
                    raise GateError(403, "approval_expired")
                if not approved:
                    raise GateError(403, "operator_denied")
                if not self.gateway.authorize(self.request).allowed:
                    raise GateError(403, "policy_denied")
                self.check_prerequisites(raw)
                self.event("dispatch_intent", "prepared")
                self.check_prerequisites(raw)
                self.reserve_dispatch()
                self.check_commitment(raw)
                # Audit persistence can block. Authority must still be live
                # at commitment, not merely when the audit write began.
                if self.cancel_requested.is_set():
                    raise GateError(409, "cancelled")
                if self.clock() >= deadline:
                    raise GateError(403, "approval_expired")
                self.dispatches = 1
                self.state = "dispatch_committed"
            response = self._dispatch(raw)
            self.response_hash = hashlib.sha256(response).hexdigest()
            with self.lock:
                if self.cancel_requested.is_set():
                    raise GateError(409, "cancelled_after_dispatch")
                self.event("dispatch_outcome", "response_validated")
                self.state = "response_validated"
                self.reason = "response_validated"
            return response
        except GateError as error:
            with self.lock:
                if self.state != "cancelled":
                    self.state = "uncertain" if self.dispatches else error.code
                self.reason = error.code
            raise
        except Exception:
            with self.lock:
                self.state = "uncertain" if self.dispatches else "failed_pre_dispatch"
                self.reason = "audit_or_gate_failed"
            raise GateError(503, "audit_or_gate_failed") from None

    def check_prerequisites(self, raw):
        """Stage-specific host prerequisites; Stage 2 has no memory dependency."""

    def prepare_delivery(self, response):
        return response

    def check_delivery(self):
        """Optional profile-specific proof immediately before delivery."""

    def deliver(self, write_response):
        """Commit delivery under the same lock as cancellation, then write once.

        Cancellation before commitment prevents bytes. Cancellation after this
        boundary cannot retract an already committed socket write.
        """
        with self.lock:
            if self.cancel_requested.is_set() or self.state != "response_validated":
                raise GateError(409, "cancelled_after_dispatch")
            try:
                self.event("response_delivery", "prepared")
                self.check_delivery()
                if self.cancel_requested.is_set():
                    raise GateError(409, "cancelled_after_dispatch")
                self.delivery_committed = True
                write_response()
            except GateError as error:
                self.state, self.reason = "uncertain", error.code
                raise
            except Exception:
                self.state = "uncertain"
                self.reason = "audit_or_gate_failed" if self.audit_failed else "delivery_failed"
                raise GateError(503, self.reason) from None

    def _dispatch(self, raw):
        deadline = time.monotonic() + self.upstream_seconds
        connection = self.open_upstream_connection()
        try:
            connection.connect()
            transport = connection.sock
            connection.request("POST", "/v1/chat/completions", body=raw,
                               headers=self.upstream_headers())
            transport.settimeout(max(0.001, deadline - time.monotonic()))
            response = connection.getresponse()
            if response.status != 200:
                raise GateError(502, self.http_error(response.status))
            body = bytearray()
            while True:
                if response.length == 0:
                    break
                left = deadline - time.monotonic()
                if left <= 0:
                    raise TimeoutError
                transport.settimeout(left)
                chunk = response.read1(min(8192, 65537 - len(body)))
                if not chunk:
                    break
                body.extend(chunk)
                if len(body) > 65536:
                    raise GateError(502, "response_size")
            if response.length not in (None, 0):
                raise GateError(502, "response_incomplete")
            self.validate_response(bytes(body))
            return bytes(body)
        except GateError:
            raise
        except (TimeoutError, OSError):
            raise GateError(504, "upstream_uncertain") from None
        except Exception:
            raise GateError(502, "response_invalid") from None
        finally:
            connection.close()

    def classify(self, native):
        with self.lock:
            success = (self.state == "response_validated" and not self.cancel_requested.is_set()
                       and not self.audit_failed and self.delivery_committed
                       and self.dispatches == 1 and self.response_hash
                       and native.get("completed") is True and native.get("failed") is False
                       and not native.get("interrupted") and not native.get("partial")
                       and self.answer_text is not None
                       and native.get("final_response") == self.answer_text)
            state, reason = self.state, self.reason
            if not success and state == "response_validated":
                state, reason = "uncertain", "native_or_delivery_unconfirmed"
            return {"outcome": "completed" if success else state,
                    "reason": "completed" if success else reason,
                    "answer": self.answer_text if success else None, "dispatches": self.dispatches,
                    "delivery_committed": self.delivery_committed,
                    "audit_unresolved": self.audit_failed}

    def finalize(self, native):
        """One durable terminal outcome when the sink is healthy; never fake it."""
        with self.lock:
            if self.final_result is not None:
                return dict(self.final_result)
            result = self.classify(native)
            if not self.audit_failed:
                try:
                    self.event("terminal_outcome", result["outcome"],
                               terminal_reason=result["reason"],
                               native_completed=str(native.get("completed") is True).lower(),
                               native_failed=str(native.get("failed") is True).lower())
                except Exception:
                    self.state = "uncertain" if self.dispatches else "failed_pre_dispatch"
                    self.reason = "terminal_audit_failed"
                    result = self.classify(native)
            self.final_result = dict(result)
            self.token = ""
            return dict(result)


def build_pilot_server(gate):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *unused):
            pass

        def do_POST(self):
            admitted, sending_success = False, False
            try:
                if self.path == "/v1/maya-memory/prefetch" and hasattr(gate, "memory"):
                    gate.memory.authenticate(self.headers.get("Authorization", "").removeprefix("Bearer "))
                    if (self.headers.get("Transfer-Encoding") or self.headers.get("Content-Encoding")
                            or len(self.headers.get_all("Content-Length", [])) != 1):
                        raise GateError(400, "encoding_rejected")
                    size = int(self.headers["Content-Length"])
                    if not 1 <= size <= 8192:
                        raise GateError(413, "request_size")
                    self.connection.settimeout(2)
                    request = strict_json(self.rfile.read(size))
                    result = gate.memory.prefetch(request)
                    publish = getattr(gate.memory, 'publish_prefetch', None)
                    if publish is None:
                        self.reply(200, json.dumps(result).encode())
                    else:
                        publish(result, lambda value: self.reply(200, json.dumps(value).encode()))
                    self.close_connection = True
                    return
                if self.path != "/v1/chat/completions":
                    raise GateError(400, "route_rejected")
                gate.admit(self.headers.get("Authorization", "").removeprefix("Bearer "))
                admitted = True
                if (self.headers.get("Transfer-Encoding") or self.headers.get("Content-Encoding")
                        or len(self.headers.get_all("Content-Length", [])) != 1):
                    raise GateError(400, "encoding_rejected")
                try:
                    size = int(self.headers["Content-Length"])
                except ValueError:
                    raise GateError(400, "length_rejected") from None
                if not 1 <= size <= 131072:
                    raise GateError(413, "request_size")
                deadline, raw = time.monotonic() + 10, bytearray()
                while len(raw) < size:
                    left = deadline - time.monotonic()
                    if left <= 0:
                        raise GateError(400, "body_timeout")
                    self.connection.settimeout(left)
                    chunk = self.rfile.read1(size - len(raw))
                    if not chunk:
                        raise GateError(400, "body_incomplete")
                    raw.extend(chunk)
                body = gate.prepare_delivery(gate.execute(bytes(raw)))
                sending_success = True
                gate.deliver(lambda: self.reply(200, body))
                self.close_connection = True
                return
            except GateError as error:
                if sending_success and gate.delivery_committed:
                    self.close_connection = True
                    return
                status = error.status
                body = json.dumps({"error": {"message": error.code,
                    "type": "maya_pilot_error", "code": error.code}}).encode()
            except Exception:
                status, body = 400, b'{"error":{"message":"request_failed","type":"maya_pilot_error","code":"request_failed"}}'
            try:
                self.reply(status, body)
            except OSError:
                if admitted:
                    gate.cancel()
            self.close_connection = True

        def reply(self, status, body):
            self.connection.settimeout(5)
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            self.wfile.flush()
    return ThreadingHTTPServer(("127.0.0.1", 0), Handler)
