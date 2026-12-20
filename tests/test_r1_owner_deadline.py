import io
import json
import os
from pathlib import Path
import sqlite3
import ssl
import subprocess
import threading
import time
from contextlib import closing, nullcontext

import pytest

from project_maya.pilot_model_gate import GateError
from project_maya.r1_offline_tls import DeadlineConnection, _DeadlineRawReader, _DeadlineSocketView
from test_r1_offline import call, tokenizer, bound
from test_r1_offline_tls import tls_bound, certs
from scripts.r1_deadline_load import bounded_load


def evidence(name, value):
    root = os.environ.get("MAYA_R1_OWNER_EVIDENCE")
    if root:
        with (Path(root) / (name + ".json")).open("x", encoding="utf-8") as stream:
            json.dump(value, stream, indent=2)


def track_connections(gate):
    opened = []
    original = gate.open_upstream_connection
    def open_connection(**kwargs):
        connection = original(**kwargs)
        opened.append(connection)
        return connection
    gate.open_upstream_connection = open_connection
    return opened


@pytest.mark.parametrize("loaded,number", [(False, 0), (False, 1), (False, 2),
                                         (True, 0), (True, 1), (True, 2)])
def test_original_slow_headers_fixed_observations(tls_bound, loaded, number, tmp_path):
    gate, raw, receipts, reviews, mode, _ = tls_bound
    mode["kind"] = "headers"
    gate.upstream_seconds = .15
    opened = track_connections(gate)
    root = Path(__file__).resolve().parents[1]
    package = root / (".codex-build/r1-installed-tls-20261211-verification2/"
                      "Extraction 1 # portable/Maya-R1-Offline-TLS-2")
    original = gate._dispatch
    durations = []
    def dispatch(body):
        start = time.monotonic()
        try:
            return original(body)
        finally:
            durations.append(time.monotonic() - start)
    gate._dispatch = dispatch
    error = None
    with bounded_load(package, tmp_path) if loaded else nullcontext():
        try: call(gate, raw)
        except GateError as caught: error = caught
        result = gate.finalize({})
        value = {"loaded": loaded, "observation": number, "budget_seconds": .15,
            "dispatch_seconds": durations, "acceptance_seconds_strict": 1,
            "reason": error.code if error else "unexpected_success", "result": result,
            "diagnostic": gate.transport_diagnostic, "receiver_count": len(receipts),
            "body_sha256": gate.body_hash, "headers_finished": mode.get("headers_finished", False),
            "terminal_count": sum(r.event_type == "pilot.terminal_outcome" for r in gate.audit.records)}
        evidence(f"headers-{int(loaded)}-{number}", value)
        assert error is not None and error.code == "upstream_uncertain"
        assert len(durations) == 1 and durations[0] < 1
        assert len(receipts) == gate.dispatches == 1 and receipts[0][0] == reviews[0].body
        assert not mode.get("headers_finished", False)
        assert result["dispatches"] == 1 and not result["delivery_committed"] and result["answer"] is None
        assert value["terminal_count"] == 1 and not result["audit_unresolved"]
        assert gate.transport_diagnostic["phase"] == "response_headers"
        assert not gate.transport_diagnostic["cleanup_failed"] and gate._credential is None
        assert all(c.owned_socket.fileno() == -1 for c in opened)
        assert all(reader.closed and reader.raw.closed for c in opened for reader in c.readers)
        with closing(sqlite3.connect(gate.campaign.path)) as db:
            assert db.execute("SELECT COUNT(*) FROM reservations").fetchone()[0] == 1


@pytest.mark.parametrize("kind", ["header_line", "unterminated", "interim", "silent"])
def test_each_header_path_uses_same_deadline(tls_bound, kind):
    gate, raw, receipts, _, mode, _ = tls_bound
    mode["kind"] = kind
    gate.upstream_seconds = .15
    opened = track_connections(gate)
    with pytest.raises(GateError) as error: call(gate, raw)
    assert error.value.code == "upstream_uncertain"
    assert gate.transport_diagnostic["elapsed_ms"] < 1000
    assert gate.transport_diagnostic["phase"] == "response_headers"
    assert len(receipts) == 1 and not gate.delivery_committed
    assert all(c.owned_socket.fileno() == -1 for c in opened)


@pytest.mark.parametrize("kind", ["valid", "http11", "http11_close", "chunked", "eof"])
def test_native_framing_and_response_file_lifetime(tls_bound, kind):
    gate, raw, receipts, reviews, mode, _ = tls_bound
    mode["kind"] = kind
    opened = track_connections(gate)
    response = call(gate, raw)
    assert response and len(receipts) == 1 and receipts[0][0] == reviews[0].body
    gate.deliver(lambda: None)
    result = gate.finalize({"completed": True, "failed": False, "final_response": gate.answer_text})
    assert result["reason"] == "completed" and result["delivery_committed"]
    assert not gate.transport_diagnostic["cleanup_failed"]
    assert all(c.owned_socket.fileno() == -1 and not hasattr(c, "watchdog") for c in opened)
    assert all(reader.closed and reader.raw.closed for c in opened for reader in c.readers)


@pytest.mark.parametrize("kind,reason", [("valid", "transport_cleanup_failed"),
                                       ("headers", "upstream_uncertain")])
def test_cleanup_failure_preserves_primary_and_committed_facts(tls_bound, kind, reason):
    gate, raw, receipts, _, mode, _ = tls_bound
    mode["kind"] = kind
    if kind == "headers": gate.upstream_seconds = .15
    original = gate.open_upstream_connection
    def open_connection(**kwargs):
        c = original(**kwargs)
        finish = c.finish
        def faulty_finish():
            assert not finish()
            return [OSError(5, "PRIVATE_CLEANUP_TEXT")]
        c.finish = faulty_finish
        return c
    gate.open_upstream_connection = open_connection
    with pytest.raises(GateError) as error: call(gate, raw)
    assert error.value.code == reason
    result = gate.finalize({})
    assert result["reason"] == reason and result["dispatches"] == 1
    assert len(receipts) == 1 and result["answer"] is None and not result["delivery_committed"]
    assert gate.transport_diagnostic["cleanup_failed"] and gate.transport_diagnostic["cleanup_errno"] == 5
    terminal = next(r for r in gate.audit.records if r.event_type == "pilot.terminal_outcome")
    assert "PRIVATE_CLEANUP_TEXT" not in terminal.to_json()
    assert json.loads(terminal.metadata["tls_diagnostic"])["cleanup_failed"]


@pytest.mark.parametrize("point", ["pilot.dispatch_intent", "pilot.dispatch_outcome", "pilot.terminal_outcome"])
def test_tls_audit_faults_keep_effect_truth(tls_bound, point):
    gate, raw, receipts, _, _, _ = tls_bound
    write = gate.audit.write
    def fault(record):
        if record.event_type == point: raise OSError("PRIVATE_AUDIT_TEXT")
        write(record)
    gate.audit.write = fault
    if point == "pilot.terminal_outcome":
        call(gate, raw)
        gate.deliver(lambda: None)
    else:
        with pytest.raises(GateError): call(gate, raw)
    result = gate.finalize({"completed": True, "failed": False, "final_response": gate.answer_text})
    expected = 0 if point == "pilot.dispatch_intent" else 1
    assert result["dispatches"] == len(receipts) == expected
    assert result["audit_unresolved"] and result["answer"] is None
    assert not any(r.event_type == "pilot.terminal_outcome" for r in gate.audit.records)


def test_no_guard_bypass_or_cross_thread_io():
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    c = DeadlineConnection(1, context, 1)
    errors = []
    def other():
        try: c.connect()
        except Exception as error: errors.append(error)
    t = threading.Thread(target=other); t.start(); t.join(1)
    assert len(errors) == 1 and isinstance(errors[0], RuntimeError) and c.owned_socket is None
    with pytest.raises(ValueError): _DeadlineSocketView(c, None).makefile("r")
    with pytest.raises(ValueError): c.response_class(object())
    assert not c.finish()


def test_raw_reader_rechecks_deadline_after_return():
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    c = DeadlineConnection(1, context, 1)
    class Sock:
        def settimeout(self, value): assert value > 0
    class Late(io.BytesIO):
        def readinto(self, buffer):
            result = super().readinto(buffer)
            c.deadline = time.monotonic() - 1
            return result
    reader = _DeadlineRawReader(c, Sock(), Late(b"late"))
    with pytest.raises(TimeoutError): reader.readinto(bytearray(8))
    reader.close()
    assert reader.closed and reader.raw.closed


def test_dispatch_deadline_includes_context_creation(tls_bound):
    gate, raw, receipts, _, _, _ = tls_bound
    original = gate.open_upstream_connection
    def open_connection(**kwargs):
        assert kwargs["deadline"] <= time.monotonic() + gate.upstream_seconds
        kwargs["deadline"] = time.monotonic() - 1
        return original(**kwargs)
    gate.open_upstream_connection = open_connection
    with pytest.raises(GateError) as error: call(gate, raw)
    assert error.value.code == "upstream_uncertain" and not receipts
    assert gate.dispatches == 1 and not gate.delivery_committed and gate._credential is None


def test_each_partial_native_send_gets_only_remaining_budget():
    c = DeadlineConnection(1, ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT), 2)
    class Sock:
        def __init__(self): self.timeouts, self.sent, self.closed = [], bytearray(), False
        def settimeout(self, value): self.timeouts.append(value)
        def send(self, value):
            self.sent.extend(value[:1])
            c.deadline -= .1
            return 1
        def close(self): self.closed = True
        def fileno(self): return -1 if self.closed else 1
    c.sock = c.owned_socket = sock = Sock()
    c.send(b"abcd")
    assert sock.sent == b"abcd" and len(sock.timeouts) == 4
    assert all(a > b for a, b in zip(sock.timeouts, sock.timeouts[1:]))
    assert not c.finish() and sock.closed
