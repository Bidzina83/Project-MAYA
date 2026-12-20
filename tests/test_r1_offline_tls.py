from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import socket
import ssl
import threading
import time

import pytest

from project_maya.pilot_business_memory import read_policy
from project_maya.pilot_model_gate import GateError
from project_maya.r1_offline import PROVIDER_MODEL
from project_maya.r1_offline_tls import DeadlineConnection, OfflineTLSGate
from scripts.r1_tls_fixture import certificates, secure_server, stalled_peer
from test_r1_offline import bound, call, tokenizer


@pytest.fixture(scope="module")
def certs(tmp_path_factory):
    return certificates(tmp_path_factory.mktemp("tls") / "certs")


@pytest.fixture
def tls_bound(bound, certs):
    original, raw, _, reviews, _ = bound
    receipts, mode = [], {"kind": "valid"}
    class Receiver(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            kind = mode["kind"]
            if kind == "write_stall":
                time.sleep(.5)
                return
            receipts.append((self.rfile.read(int(self.headers["Content-Length"])), self.headers))
            data = {"model": PROVIDER_MODEL, "usage": {"prompt_tokens": 100,
                    "completion_tokens": 20, "total_tokens": 120}, "choices": [{
                    "finish_reason": "stop", "message": {"role": "assistant", "content": json.dumps({
                    "answer": "Payment within 30 days.", "source_ids": [gate.memory.records[0]["id"]],
                    "abstained": False})}}]}
            body = b"{" if kind == "malformed" else json.dumps(data).encode()
            try:
                if kind == "disconnect":
                    self.close_connection = True
                    return
                if kind in {"headers", "header_line", "unterminated", "interim", "silent"}:
                    if kind == "silent":
                        time.sleep(.4)
                        return
                    if kind == "interim":
                        for _ in range(6):
                            self.wfile.write(b"HTTP/1.1 100 Continue\r\n\r\n")
                            self.wfile.flush(); time.sleep(.04)
                        return
                    wire = b"HTTP/1.1 200 OK\r\nContent-Length: 100\r\n\r\n"
                    if kind in {"header_line", "unterminated"}:
                        self.wfile.write(b"HTTP/1.1 200 OK\r\n"); self.wfile.flush()
                        wire = b"Content-Length: 100\r\n\r\n" if kind == "header_line" else b"X-Test: " + b"x" * 80
                    for byte in wire:
                        self.wfile.write(bytes([byte])); self.wfile.flush(); time.sleep(.025)
                    mode["headers_finished"] = True
                    return
                if kind in {"http11_close", "http11", "chunked"}:
                    self.protocol_version = "HTTP/1.1"
                self.send_response(int(kind) if kind.isdecimal() else 200)
                self.send_header("Location", "https://example.invalid/do-not-follow")
                if kind == "chunked":
                    self.send_header("Transfer-Encoding", "chunked")
                elif kind != "eof":
                    self.send_header("Content-Length", str(len(body) + (4 if kind == "truncated" else 0)))
                if kind == "http11_close": self.send_header("Connection", "close")
                self.end_headers()
                if kind == "chunked":
                    self.wfile.write(f"{len(body):x}\r\n".encode() + body + b"\r\n0\r\n\r\n")
                elif kind == "body":
                    for byte in body:
                        self.wfile.write(bytes([byte])); self.wfile.flush(); time.sleep(.025)
                else:
                    self.wfile.write(body)
            except OSError:
                pass
    @contextmanager
    def receiver(kind="valid"):
        server = secure_server(ThreadingHTTPServer(("127.0.0.1", 0), Receiver), certs, kind)
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": .01})
        thread.start()
        try:
            yield server.server_port
        finally:
            server.shutdown(); server.server_close(); thread.join(2)
            assert not thread.is_alive()
    with receiver() as port:
        gate = OfflineTLSGate(original.gateway, original.audit, original.review,
            upstream_port=port, ca_file=certs / "ca.pem", campaign=original.campaign,
            secret_store=original.secret_store, tokenizer=original.tokenizer, upstream_seconds=2)
        gate.bind_memory(original.memory.store, original.memory.manifest, read_policy(original.memory.manifest))
        gate.memory.prefetch({"query": gate.memory.question, "session": gate.session})
        yield gate, raw, receipts, reviews, mode, receiver
        gate.close()


def test_tls_approval_bytes_dummy_key_and_terminal(tls_bound, monkeypatch):
    gate, raw, receipts, reviews, _, _ = tls_bound
    for name in ("HTTPS_PROXY", "HTTP_PROXY", "ALL_PROXY", "https_proxy", "http_proxy"):
        monkeypatch.setenv(name, "http://127.0.0.1:1")
    response = call(gate, raw)
    assert len(receipts) == 1 and receipts[0][0] == reviews[0].body
    assert reviews[0].destination.startswith("offline:https://127.0.0.1:")
    gate.deliver(lambda: None)
    result = gate.finalize({"completed": True, "failed": False, "final_response": gate.answer_text})
    assert result["reason"] == "completed" and result["dispatches"] == 1
    assert gate._credential is None and response
    assert len([e for e in gate.audit.records if e.event_type == "pilot.terminal_outcome"]) == 1


@pytest.mark.parametrize("kind,reason", [("301", "provider_http_failed"), ("302", "provider_http_failed"),
    ("307", "provider_http_failed"), ("308", "provider_http_failed"),
    ("401", "provider_auth_denied"), ("429", "provider_rate_limited"),
    ("500", "provider_http_failed"), ("malformed", "response_invalid"),
    ("truncated", "response_incomplete"), ("disconnect", "upstream_uncertain"),
    ("headers", "upstream_uncertain"), ("body", "upstream_uncertain")])
def test_tls_faults_single_attempt_and_absolute_deadline(tls_bound, kind, reason):
    gate, raw, receipts, _, mode, _ = tls_bound
    mode["kind"] = kind
    gate.upstream_seconds = .15 if kind in {"headers", "body"} else 2
    dispatch = gate._dispatch
    elapsed = []
    def timed_dispatch(body):
        begin = time.monotonic()
        try:
            return dispatch(body)
        finally:
            elapsed.append(time.monotonic() - begin)
    gate._dispatch = timed_dispatch
    with pytest.raises(GateError) as error:
        call(gate, raw)
    assert error.value.code == reason
    assert len(elapsed) == 1
    assert elapsed[0] < (1 if kind in {"headers", "body"} else 3)
    assert len(receipts) == 1 and gate.dispatches == 1 and not gate.delivery_committed
    result = gate.finalize({})
    assert result["dispatches"] == 1 and result["answer"] is None
    assert gate._credential is None


@pytest.mark.parametrize("kind", ["wrong_name", "expired"])
def test_tls_certificate_refusal_no_http_receipt(tls_bound, certs, kind):
    original, raw, receipts, _, _, receiver = tls_bound
    with receiver(kind) as port:
        gate = OfflineTLSGate(original.gateway, original.audit, original.review,
            upstream_port=port, ca_file=certs / "ca.pem", campaign=original.campaign,
            secret_store=original.secret_store, tokenizer=original.tokenizer)
        gate.bind_memory(original.memory.store, original.memory.manifest, read_policy(original.memory.manifest))
        gate.memory.prefetch({"query": gate.memory.question, "session": gate.session})
        with pytest.raises(GateError) as error: call(gate, raw)
        assert error.value.code == "tls_verification_failed" and receipts == []
        assert gate.dispatches == 1 and gate._credential is None
        gate.close()


def test_untrusted_ca_refused(tls_bound, tmp_path):
    original, raw, receipts, _, _, _ = tls_bound
    other = certificates(tmp_path / "other-ca")
    gate = OfflineTLSGate(original.gateway, original.audit, original.review,
        upstream_port=original.upstream_port, ca_file=other / "ca.pem", campaign=original.campaign,
        secret_store=original.secret_store, tokenizer=original.tokenizer)
    gate.bind_memory(original.memory.store, original.memory.manifest, read_policy(original.memory.manifest))
    gate.memory.prefetch({"query": gate.memory.question, "session": gate.session})
    with pytest.raises(GateError) as error: call(gate, raw)
    assert error.value.code == "tls_verification_failed" and not receipts
    gate.close()


def test_post_commit_context_change_cannot_disable_certificate_checks(tls_bound, certs):
    original, raw, receipts, _, _, receiver = tls_bound
    with receiver("wrong_name") as port:
        gate = OfflineTLSGate(original.gateway, original.audit, original.review,
            upstream_port=port, ca_file=certs / "ca.pem", campaign=original.campaign,
            secret_store=original.secret_store, tokenizer=original.tokenizer)
        gate.bind_memory(original.memory.store, original.memory.manifest, read_policy(original.memory.manifest))
        gate.memory.prefetch({"query": gate.memory.question, "session": gate.session})
        dispatch = gate._dispatch
        def drift_after_commit(body):
            gate.tls_binding.context.check_hostname = False
            gate.tls_binding.context.verify_mode = ssl.CERT_NONE
            return dispatch(body)
        gate._dispatch = drift_after_commit
        with pytest.raises(GateError) as error: call(gate, raw)
        assert error.value.code == "tls_verification_failed" and not receipts
        gate.finalize({})
        terminal = next(e for e in gate.audit.records if e.event_type == "pilot.terminal_outcome")
        assert terminal.metadata["tls_ca_sha256"] == gate._trusted_ca_sha256
        gate.close()


def test_handshake_deadline_and_owner_cleanup(certs):
    context = ssl.create_default_context(cafile=str(certs / "ca.pem"))
    with stalled_peer() as port:
        connection = DeadlineConnection(port, context, .15)
        begin = time.monotonic()
        try:
            with pytest.raises((OSError, TimeoutError)): connection.connect()
        finally:
            assert not connection.finish()
        assert time.monotonic() - begin < 1
        assert connection.owned_socket.fileno() == -1 and not hasattr(connection, "watchdog")


def test_write_deadline_stops_blocked_socket(tls_bound):
    gate, _, _, _, mode, _ = tls_bound
    mode["kind"] = "write_stall"
    connection = DeadlineConnection(gate.upstream_port, gate.tls_binding.context, .15)
    begin = time.monotonic()
    try:
        connection.connect()
        connection.sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 4096)
        with pytest.raises((OSError, TimeoutError)):
            connection.request("POST", "/v1/chat/completions", body=b"x" * 8_000_000)
    finally:
        assert not connection.finish()
    assert time.monotonic() - begin < 1 and connection.owned_socket.fileno() == -1


@pytest.mark.parametrize("mutation", ["ca", "hostname_check", "verification"])
def test_tls_trust_change_during_review_denies(tls_bound, mutation, tmp_path):
    gate, raw, receipts, _, _, _ = tls_bound
    from dataclasses import replace
    copy = tmp_path / "ca.pem"
    copy.write_bytes(gate.tls_binding.ca_path.read_bytes())
    gate.tls_binding = replace(gate.tls_binding, ca_path=copy)
    def review(request):
        if mutation == "ca": copy.write_bytes(b"changed")
        elif mutation == "hostname_check": gate.tls_binding.context.check_hostname = False
        else:
            gate.tls_binding.context.check_hostname = False
            gate.tls_binding.context.verify_mode = ssl.CERT_NONE
        return True
    gate.review = review
    with pytest.raises(GateError) as error: call(gate, raw)
    assert error.value.code == "tls_binding_changed" and not receipts and gate.dispatches == 0
