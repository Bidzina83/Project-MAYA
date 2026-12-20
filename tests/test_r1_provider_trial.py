from contextlib import ExitStack, closing
from datetime import datetime, timedelta, timezone
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import socket
import sqlite3
import ssl
import subprocess
import threading
import time

import pytest

from project_maya.pilot_business_memory import read_policy
from project_maya.pilot_model_gate import GateError
from project_maya.r1_offline import Campaign, PROVIDER_MODEL, encoded
from project_maya.secrets import InMemoryEnterpriseSecretBackend, WindowsDPAPISecretStore
from project_maya import r1_provider_trial as trial
from scripts.r1_tls_fixture import certificates, secure_server
from scripts import r1_l1_launcher as l1
from test_r1_offline import bound, call, tokenizer

DUMMY = "synthetic-trial-value-never-a-key"


@pytest.fixture(scope="module")
def certs(tmp_path_factory):
    return certificates(tmp_path_factory.mktemp("trial-tls") / "certs", dns_name=trial.HOST)


@pytest.fixture
def configured(bound, tmp_path, certs, monkeypatch):
    original, raw, _, reviews, mode = bound
    request_hash = hashlib.sha256(json.loads(raw)["messages"][1]["content"].encode()).hexdigest()
    monkeypatch.setattr(trial, "_FIXTURE_HASHES", frozenset({request_hash}))
    secret = InMemoryEnterpriseSecretBackend()
    secret.write(trial.TRIAL_REF, DUMMY)
    campaign = trial.TrialCampaign.initialize(tmp_path / "trial.sqlite3")
    gate = trial._TrialGate(original.gateway, original.audit, original.review,
        campaign=campaign, secret_store=secret, tokenizer=original.tokenizer)
    gate.bind_memory(original.memory.store, original.memory.manifest, read_policy(original.memory.manifest))
    gate.memory.prefetch({"query": gate.memory.question, "session": gate.session})
    receipts, connections, lookups = [], [], []

    class Receiver(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            receipts.append((body, self.headers["Authorization"], self.headers["Host"], self.path))
            text = json.dumps({"answer": "Within 30 days.", "abstained": False,
                "source_ids": [gate.memory.records[0]["id"]]})
            payload = {"id": "chatcmpl-fixture", "model": PROVIDER_MODEL,
                "usage": {"prompt_tokens": 400, "completion_tokens": 20, "total_tokens": 420},
                "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": text}}]}
            kind = mode["kind"]
            if kind == "escaped_answer":
                answer = json.loads(text)
                answer["answer"] = DUMMY
                payload["choices"][0]["message"]["content"] = json.dumps(answer).replace(
                    DUMMY, r"\u0073" + DUMMY[1:])
            if kind == "escaped_metadata":
                payload["id"] = "chatcmpl-" + DUMMY
            response = encoded(payload)
            if kind == "escaped_metadata":
                response = response.replace(DUMMY.encode(), rb"\u0073" + DUMMY[1:].encode())
            if kind.startswith("escaped_"):
                assert DUMMY.encode() not in response
            if kind == "slow":
                time.sleep(.35)
            if kind == "malformed":
                response = b"{"
            try:
                self.send_response(int(kind) if kind.isdecimal() else 200)
                self.send_header("Location", "https://example.invalid/never-follow")
                self.send_header("x-request-id", "req_fixture")
                self.send_header("Content-Length", str(len(response)))
                self.end_headers()
                self.wfile.write(response)
            except OSError:
                pass

    with ExitStack() as stack:
        servers = {}
        for kind in ("valid", "wrong_name"):
            server = secure_server(ThreadingHTTPServer(("127.0.0.1", 0), Receiver), certs, kind)
            stack.callback(server.server_close)
            thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": .01})
            thread.start()
            stack.callback(thread.join, 2)
            stack.callback(server.shutdown)
            servers[kind] = server

        def connection(*, deadline):
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            if mode["kind"] != "untrusted":
                context.load_verify_locations(cafile=str(certs / "ca.pem"))
            def resolve(end):
                lookups.append(end)
                return "127.0.0.1"
            server = servers["wrong_name" if mode["kind"] == "wrong_name" else "valid"]
            conn = trial._ProviderConnection(context, gate.upstream_seconds,
                deadline=deadline, resolve=resolve, port=server.server_port)
            connections.append(conn)
            return conn
        gate.open_upstream_connection = connection
        stack.callback(gate.close)
        yield gate, raw, receipts, reviews, mode, connections, lookups
        assert all(c.owned_socket is None or c.owned_socket.fileno() == -1 for c in connections)
        assert all(r.closed and r.raw.closed for c in connections for r in c.readers)


def test_closed_public_entry_points_without_provisioning_or_resolution(configured, tmp_path):
    gate, *_ = configured
    with pytest.raises(GateError, match="provider_trial_not_selected"):
        trial.open_trial_gate(campaign=gate.campaign, secret_root=tmp_path)
    with pytest.raises(GateError, match="provider_trial_disabled"):
        trial.open_trial_gate(campaign=gate.campaign, secret_root=tmp_path, selected=True)
    with pytest.raises(GateError, match="provider_trial_disabled"):
        trial.provision_trial_key(tmp_path)
    with pytest.raises(GateError, match="provider_trial_disabled"):
        trial._TrialGate.open_upstream_connection(gate, deadline=time.monotonic()+1)
    assert not list(tmp_path.rglob("*.secret"))


@pytest.mark.parametrize("change", ["expired", "withdrawn", "stop", "stop_during_recheck"])
def test_l1_checks_again_after_tls_before_http(configured, tmp_path, change, monkeypatch):
    gate, raw, receipts, _, _, connections, _ = configured
    runtime = {"manifest_sha256": "a" * 64, "archive_sha256": "b" * 64}
    campaign = gate.campaign.campaign_id
    manifest = {"live_enabled": False, "key_provisioning_enabled": False, "l1_authorization": {
        "scope": "l1-live-candidate", "state_root": str(tmp_path), "campaign_id": campaign,
        "model": l1.PROVIDER_MODEL, "endpoint": trial.PROPOSED_ENDPOINT, "body_sha256": l1.WIRE_SHA}}
    now = datetime(2026, 12, 12, tzinfo=timezone.utc)
    expires = now + timedelta(seconds=20)
    record = tmp_path / "live-approval.json"
    record.write_bytes(encoded({**l1.binding(runtime, l1.PROVIDER_MODEL, campaign),
        "schema": "maya.r1.l1.operator-approval.v1", "decision": "approve-one-live-L1",
        "archive_sha256": runtime["archive_sha256"], "state_root": str(tmp_path),
        "max_attempts": 1, "reserve_microusd": 20000,
        "expires_utc": expires.strftime("%Y-%m-%dT%H:%M:%SZ")}))
    connected = False
    def approval():
        l1.verify_live_approval(tmp_path, runtime, manifest, now=now)
        if connected and change == "stop_during_recheck":
            gate.cancel_requested.set()
    approval()
    gate.check_before_http_send = lambda: l1.check_l1_http_send(approval, gate.cancel_requested)
    connect = trial._ProviderConnection.connect
    def connect_then_change(connection):
        nonlocal now, connected
        connect(connection)
        connected = True
        if change == "expired":
            now = expires
        elif change == "withdrawn":
            record.unlink()
        elif change == "stop":
            gate.cancel_requested.set()
    monkeypatch.setattr(trial._ProviderConnection, "connect", connect_then_change)
    reason = "l1_live_approval_required" if change in {"expired", "withdrawn"} else "cancelled_after_dispatch"
    with pytest.raises(GateError, match=reason):
        call(gate, raw)
    outcome = gate.finalize({})
    assert connected and len(connections) == 1 and connections[0].owned_socket.fileno() == -1
    assert gate.http_attempts == len(receipts) == 0 and gate._credential is None
    assert outcome["dispatches"] == 1 and not outcome["delivery_committed"]
    with closing(sqlite3.connect(gate.campaign.path)) as db:
        assert db.execute("SELECT count(*) FROM reservations").fetchone() == (1,)
    terminal, = [e for e in gate.audit.records if e.event_type == "pilot.terminal_outcome"]
    assert terminal.metadata["http_attempts"] == "0"


def test_frozen_synthetic_manifest_matches_all_accepted_fixtures():
    evidence = Path(__file__).resolve().parents[1] / ".codex-build/r1-installed-tls-20261212-verification3/evidence"
    digests = {hashlib.sha256(json.loads((evidence / n / "wire.json").read_bytes())
        ["messages"][1]["content"].encode()).hexdigest() for n in
        ("payment", "payment_restart", "beacon", "abstain", "injection", "paraphrase")}
    assert trial._FIXTURE_HASHES == digests


def test_fixed_tls_host_exact_wire_and_terminal(configured, monkeypatch):
    gate, raw, receipts, reviews, _, _, lookups = configured
    monkeypatch.setenv("HTTPS_PROXY", "http://127.0.0.1:1")
    call(gate, raw)
    gate.deliver(lambda: None)
    result = gate.finalize({"completed": True, "failed": False, "final_response": gate.answer_text})
    assert result["delivery_committed"] and result["reason"] == "completed"
    assert receipts == [(reviews[0].body, "Bearer " + DUMMY, trial.HOST, "/v1/chat/completions")]
    assert len(lookups) == gate.http_attempts == 1 and gate._credential is None
    assert reviews[0].destination == trial.PROPOSED_ENDPOINT
    assert b"PRIVATE_HOST_CANARY" not in reviews[0].body and DUMMY.encode() not in reviews[0].body
    terminal, = [e for e in gate.audit.records if e.event_type == "pilot.terminal_outcome"]
    assert terminal.metadata["provider_request_id"] == "req_fixture"
    assert terminal.metadata["provider_response_id"] == "chatcmpl-fixture"
    assert terminal.metadata["total_tokens"] == "420"
    assert all(DUMMY not in e.to_json() for e in gate.audit.records)


@pytest.mark.parametrize("kind,reason,count", [
    ("deny", "operator_denied", 0), ("expiry", "approval_expired", 0),
    ("key", "trial_secret_unavailable", 0), ("scope", "scope_changed", 0),
    ("fixture", "trial_fixture_not_admitted", 0), ("audit", "audit_or_gate_failed", 0),
    ("301", "provider_http_failed", 1), ("429", "provider_rate_limited", 1),
    ("malformed", "response_invalid", 1), ("slow", "upstream_uncertain", 1),
    ("wrong_name", "tls_verification_failed", 0), ("untrusted", "tls_verification_failed", 0),
])
def test_fail_closed_or_one_attempt(configured, monkeypatch, kind, reason, count):
    gate, raw, receipts, _, mode, connections, lookups = configured
    mode["kind"] = kind
    if kind == "expiry":
        gate.approval_seconds = .01
        gate.review = lambda _: (time.sleep(.04), True)[1]
    if kind == "key":
        gate.secret_store.delete(trial.TRIAL_REF)
    if kind == "scope":
        gate.destination += "/changed"
    if kind == "fixture":
        monkeypatch.setattr(trial, "_FIXTURE_HASHES", frozenset())
    if kind == "audit":
        write = gate.audit.write
        def fail(record):
            if record.event_type == "pilot.dispatch_intent":
                raise OSError("synthetic fault")
            write(record)
        gate.audit.write = fail
    if kind == "slow":
        gate.upstream_seconds = .18
        gate._bound_scope = gate._scope()
    with pytest.raises(GateError, match=reason):
        call(gate, raw)
    assert len(receipts) == gate.http_attempts == count and gate._credential is None
    assert len(connections) == len(lookups) == int(bool(count) or kind in {"wrong_name", "untrusted"})
    assert not gate.finalize({})["delivery_committed"]


def test_terminal_failure_keeps_committed_facts(configured):
    gate, raw, *_ = configured
    call(gate, raw)
    gate.deliver(lambda: None)
    write = gate.audit.write
    def fail(record):
        if record.event_type == "pilot.terminal_outcome":
            raise OSError("synthetic fault")
        write(record)
    gate.audit.write = fail
    state = gate.finalize({"completed": True, "failed": False, "final_response": gate.answer_text})
    assert state["audit_unresolved"] and state["delivery_committed"] and state["dispatches"] == 1
    assert state["answer"] is None


@pytest.mark.parametrize("location", ["escaped_answer", "escaped_metadata"])
def test_escaped_reflected_credential_never_reaches_delivery_or_audit(configured, location):
    gate, raw, receipts, _, mode, *_ = configured
    mode["kind"] = location
    with pytest.raises(GateError, match="response_invalid"):
        call(gate, raw)
    result = gate.finalize({})
    assert len(receipts) == result["dispatches"] == 1
    assert gate.answer_text is None and gate.provider_response_id == ""
    assert result["answer"] is None and not result["delivery_committed"]
    assert gate._credential is None
    terminal, = [e for e in gate.audit.records if e.event_type == "pilot.terminal_outcome"]
    assert terminal.metadata["terminal_reason"] == "response_invalid"
    assert all(DUMMY not in e.to_json() for e in gate.audit.records)


def test_campaign_reopen_and_type_separation(tmp_path):
    campaign = trial.TrialCampaign.initialize(tmp_path / "trial.sqlite3")
    for i in range(12):
        campaign.reserve(str(i), "a" * 64)
    with pytest.raises(GateError, match="campaign_exhausted"):
        trial.TrialCampaign(campaign.path, campaign.campaign_id).reserve("13", "a" * 64)
    with pytest.raises(GateError, match="campaign_binding"):
        Campaign(campaign.path, campaign.campaign_id).reserve("13", "a" * 64)
    with closing(sqlite3.connect(campaign.path)) as db:
        assert db.execute("SELECT COUNT(*) FROM reservations").fetchone()[0] == 12


@pytest.mark.parametrize("worker,expected", [
    ("import time; time.sleep(20)", TimeoutError),
    ("raise SystemExit(1)", OSError),
    ("print('127.0.0.1')", OSError),
])
def test_owned_resolver_is_bounded_without_dns(monkeypatch, worker, expected):
    processes = []
    original = subprocess.Popen
    def capture(*args, **kwargs):
        child = original(*args, **kwargs)
        processes.append(child)
        return child
    monkeypatch.setattr(trial.subprocess, "Popen", capture)
    begin = time.monotonic()
    with pytest.raises(expected):
        trial._resolve_public(begin + .5, worker=worker)
    assert time.monotonic() - begin < 2
    assert len(processes) == 1 and processes[0].poll() is not None


def test_masked_dummy_dpapi_lifecycle(tmp_path, monkeypatch):
    store = WindowsDPAPISecretStore(tmp_path)
    monkeypatch.setattr(trial.getpass, "getpass", lambda _: DUMMY)
    trial._provision(store)
    assert store.read(trial.TRIAL_REF) == DUMMY
    assert all(DUMMY.encode() not in p.read_bytes() for p in tmp_path.rglob("*.secret"))
    with pytest.raises(GateError, match="trial_key_exists"):
        trial._provision(store)
    trial._provision(store, revoke=True)
    assert not store.contains(trial.TRIAL_REF)
