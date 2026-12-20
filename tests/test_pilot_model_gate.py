import concurrent.futures
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import threading
import time

import pytest

from project_maya.audit import AuditRecord
from project_maya.governance import PolicyAuthorizationGateway, PolicyRule
from project_maya.pilot_model_gate import (
    ANSWER, DurablePilotAudit, GateError, PilotModelGate, build_pilot_server,
)

BODY = json.dumps({"model": "maya-synthetic", "messages": [{"role": "user", "content": "SYNTHETIC_CONTENT_MARKER"}],
                   "stream": False, "max_tokens": 32, "options": {"num_ctx": 65536}}).encode()
RESPONSE = json.dumps({"model": "maya-synthetic", "choices": [{"finish_reason": "stop",
                     "message": {"role": "assistant", "content": ANSWER}}]}).encode()


@pytest.fixture
def receiver():
    receipts = []
    mode = {"kind": "normal", "gate": None}
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass
        def do_POST(self):
            receipts.append(self.rfile.read(int(self.headers["Content-Length"])))
            if mode["kind"] == "cancel":
                mode["gate"].cancel()
            if mode["kind"] == "slow":
                time.sleep(0.2)
            data = {"malformed": b"{", "oversized": b"x" * 65537}.get(mode["kind"], RESPONSE)
            try:
                self.send_response(302 if mode["kind"] == "redirect" else 200)
                self.send_header("Content-Length", str(len(data) + (3 if mode["kind"] == "truncated" else 0)))
                self.end_headers()
                self.wfile.write(data)
            except OSError:
                pass
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server.server_port, receipts, mode
    server.shutdown()
    server.server_close()


class Audit:
    def __init__(self, fail=None):
        self.records, self.fail = [], fail
    def write(self, record):
        if record.event_type == self.fail:
            raise OSError("synthetic audit fault")
        self.records.append(record)


def make(receiver, **kwargs):
    port, _, mode = receiver
    gate = PilotModelGate(PolicyAuthorizationGateway((PolicyRule("model.egress"),)),
                          kwargs.pop("audit", Audit()), kwargs.pop("review", lambda _: True),
                          upstream_port=port, **kwargs)
    mode["gate"] = gate
    return gate


def call(gate, body=BODY):
    gate.admit(gate.token)
    return gate.execute(body)


def test_positive_exact_bytes_and_outcome(receiver):
    gate = make(receiver)
    assert call(gate) == RESPONSE
    gate.deliver(lambda: None)
    assert receiver[1] == [BODY]
    native = dict(completed=True, failed=False, final_response=ANSWER)
    assert gate.classify(native)["answer"] == ANSWER
    assert gate.classify(dict(native, failed=True))["answer"] is None
    assert gate.classify(dict(native, interrupted=True))["answer"] is None
    assert all("SYNTHETIC_CONTENT_MARKER" not in r.to_json() and gate.token not in r.to_json()
               and ANSWER not in r.to_json() for r in gate.audit.records)


@pytest.mark.parametrize("raw", [b"{", BODY.replace(b'"stream": false', b'"stream": true'),
    BODY.replace(b'"maya-synthetic"', b'"other"'), BODY[:-1] + b',"model":"maya-synthetic"}',
    b"x" * 131073], ids=["json", "stream", "model", "duplicate", "size"])
def test_invalid_requests(receiver, raw):
    gate = make(receiver)
    with pytest.raises(GateError):
        call(gate, raw)
    assert not receiver[1]


@pytest.mark.parametrize("kind", ["policy", "operator", "expire", "cancel"])
def test_pre_dispatch_denials(receiver, kind):
    gate = make(receiver, approval_seconds=0.01,
                review=(lambda _: time.sleep(0.05)) if kind == "expire" else lambda _: kind != "operator")
    if kind == "policy":
        gate.gateway = PolicyAuthorizationGateway(())
    if kind == "cancel":
        gate.cancel()
    with pytest.raises(GateError):
        call(gate)
        gate.deliver(lambda: None)
    assert not receiver[1]


@pytest.mark.parametrize("event", ["model_request_validated", "policy_decision", "operator_decision",
                                   "dispatch_intent", "dispatch_outcome", "response_delivery"])
def test_audit_faults(receiver, event):
    gate = make(receiver, audit=Audit("pilot." + event))
    with pytest.raises(GateError):
        call(gate)
        gate.deliver(lambda: None)
    assert len(receiver[1]) == (1 if event in {"dispatch_outcome", "response_delivery"} else 0)
    assert gate.classify(dict(completed=True, failed=False, final_response=ANSWER))["answer"] is None


@pytest.mark.parametrize("kind", ["malformed", "oversized", "redirect", "truncated", "slow", "cancel"])
def test_post_dispatch_failure(receiver, kind):
    receiver[2]["kind"] = kind
    gate = make(receiver, upstream_seconds=0.05 if kind == "slow" else 1)
    with pytest.raises(GateError):
        call(gate)
    assert len(receiver[1]) == 1
    assert gate.classify(dict(completed=True, failed=False, final_response=ANSWER))["answer"] is None


def test_concurrent_duplicate_and_restart(receiver):
    gate = make(receiver)
    def attempt():
        try:
            return call(gate)
        except GateError as e:
            return e.status
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda _: attempt(), range(2)))
    assert sorted(isinstance(r, bytes) for r in results) == [False, True]
    assert len(receiver[1]) == 1
    old = gate.token
    gate.close()
    new = make(receiver)
    with pytest.raises(GateError) as e:
        new.admit(old)
    assert e.value.status == 401


def test_real_endpoint_auth_and_replay(receiver):
    gate = make(receiver)
    server = build_pilot_server(gate)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        def request(token):
            connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=2)
            connection.request("POST", "/v1/chat/completions", BODY,
                               {"Authorization": "Bearer " + token, "Content-Type": "application/json"})
            response = connection.getresponse()
            response.read()
            connection.close()
            return response.status
        assert request("wrong") == 401
        assert request(gate.token) == 200
        assert request(gate.token) == 409
        assert len(receiver[1]) == 1
    finally:
        server.shutdown()
        server.server_close()


@pytest.mark.parametrize("failure", ["write", "flush", "fsync"])
def test_durable_writer_failure_poison(tmp_path, monkeypatch, failure):
    sink = DurablePilotAudit(tmp_path / "audit.jsonl")
    file = sink._file
    class Faulty:
        def write(self, data):
            return len(data) - 1 if failure == "write" else file.write(data)
        def flush(self):
            if failure == "flush":
                raise OSError
            file.flush()
        def fileno(self):
            return file.fileno()
    sink._file = Faulty()
    if failure == "fsync":
        monkeypatch.setattr(os, "fsync", lambda _: (_ for _ in ()).throw(OSError()))
    record = AuditRecord("test", "deny", "test", "actor", "cap", "target", "op", "synthetic")
    try:
        with pytest.raises(OSError):
            sink.write(record)
        assert sink.failed
        with pytest.raises(OSError):
            sink.write(record)
    finally:
        file.close()


def test_expiry_during_durable_intent_prevents_dispatch(receiver):
    now = [100.0]
    class SlowAudit(Audit):
        def write(self, record):
            super().write(record)
            if record.event_type == "pilot.dispatch_intent":
                now[0] += 31
    gate = make(receiver, audit=SlowAudit(), clock=lambda: now[0])
    with pytest.raises(GateError) as error:
        call(gate)
    assert error.value.code == "approval_expired"
    assert gate.dispatches == 0 and receiver[1] == []
    result = gate.finalize(dict(completed=False, failed=True))
    assert result["outcome"] == "approval_expired"
    assert [r.event_type for r in gate.audit.records][-2:] == ["pilot.dispatch_intent", "pilot.terminal_outcome"]
    assert gate.audit.records[-1].metadata["dispatches"] == "0"


def test_cancellation_between_execute_and_socket_write(receiver):
    gate = make(receiver)
    original = gate.execute
    def cancelled_after_validation(raw):
        body = original(raw)
        gate.cancel()
        return body
    gate.execute = cancelled_after_validation
    server = build_pilot_server(gate)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        client = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=2)
        client.request("POST", "/v1/chat/completions", BODY,
                       {"Authorization": "Bearer " + gate.token})
        response = client.getresponse()
        data = response.read()
        client.close()
        assert response.status == 409 and ANSWER.encode() not in data
        assert len(receiver[1]) == 1 and not gate.delivery_committed
        result = gate.finalize(dict(completed=False, failed=True))
        assert result["reason"] == "cancelled_after_dispatch"
    finally:
        server.shutdown()
        server.server_close()


def test_cancel_requested_during_delivery_audit(receiver):
    class CancelAudit(Audit):
        def write(self, record):
            if record.event_type == "pilot.response_delivery":
                gate.cancel()
            super().write(record)
    gate = make(receiver, audit=CancelAudit())
    call(gate)
    writes = []
    with pytest.raises(GateError):
        gate.deliver(lambda: writes.append("answer"))
    assert not writes and not gate.delivery_committed


def test_cancel_after_delivery_commit_does_not_claim_retraction(receiver):
    gate = make(receiver)
    call(gate)
    writes = []
    def write():
        assert gate.delivery_committed
        gate.cancel()
        writes.append("already_committed")
    gate.deliver(write)
    result = gate.finalize(dict(completed=True, failed=False, final_response=ANSWER))
    assert writes == ["already_committed"]
    assert result["delivery_committed"] and result["answer"] is None
    assert result["outcome"] == "uncertain"


@pytest.mark.parametrize("kind", ["policy", "operator", "invalid", "cancel"])
def test_terminal_audit_for_failed_turn_is_exactly_once(receiver, kind):
    gate = make(receiver, review=lambda _: kind != "operator")
    if kind == "policy":
        gate.gateway = PolicyAuthorizationGateway(())
    if kind == "cancel":
        gate.cancel()
    with pytest.raises(GateError):
        call(gate, b"{" if kind == "invalid" else BODY)
    first = gate.finalize(dict(completed=False, failed=True))
    assert gate.finalize({}) == first
    gate.close()
    records = [r for r in gate.audit.records if r.event_type == "pilot.terminal_outcome"]
    assert len(records) == 1
    assert records[0].decision == first["outcome"]
    assert "body_bytes" in records[0].metadata
    assert not gate.token


def test_terminal_failure_is_unresolved_not_success(receiver):
    gate = make(receiver, audit=Audit("pilot.terminal_outcome"))
    call(gate)
    gate.deliver(lambda: None)
    result = gate.finalize(dict(completed=True, failed=False, final_response=ANSWER))
    assert result["audit_unresolved"] and result["answer"] is None
    assert result["reason"] == "terminal_audit_failed"
    assert result["delivery_committed"]
    assert not any(r.event_type == "pilot.terminal_outcome" for r in gate.audit.records)


def test_completed_terminal_survives_cleanup(receiver):
    gate = make(receiver)
    call(gate)
    gate.deliver(lambda: None)
    first = gate.finalize(dict(completed=True, failed=False, final_response=ANSWER))
    gate.close()
    assert first["outcome"] == "completed"
    assert gate.finalize({}) == first
    assert len([r for r in gate.audit.records if r.event_type == "pilot.terminal_outcome"]) == 1
