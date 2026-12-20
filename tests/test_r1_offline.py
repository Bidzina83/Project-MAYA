import concurrent.futures
from contextlib import closing
import hashlib
import json
import sqlite3
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from project_maya.governance import PolicyAuthorizationGateway, PolicyRule
from project_maya.memory.sqlite_vector import LocalSQLiteVectorRetriever
from project_maya.pilot_business_memory import QUESTION, context_block, read_policy, seed_fixture
from project_maya.pilot_model_gate import GateError
from project_maya.r1_offline import (
    Campaign, DUMMY_KEY, LOGICAL_MODEL, MANIFEST, PROVIDER_MODEL, R1OfflineGate, SECRET_REF, SYSTEM_PATH,
)
from project_maya.r1_token_envelope import LocalTokenizer
from project_maya.secrets import InMemoryEnterpriseSecretBackend, WindowsDPAPISecretStore
from test_pilot_model_gate import Audit


@pytest.fixture(scope="session")
def tokenizer():
    from pathlib import Path
    return LocalTokenizer(Path(__file__).resolve().parents[1] / ".codex-build/r1-tokenizer-0.12.0-verified")


@pytest.fixture
def bound(tmp_path, tokenizer):
    receipts, mode, reviews = [], {"kind": "normal"}, []
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass
        def do_POST(self):
            self.connection.settimeout(2)
            raw = self.rfile.read(int(self.headers["Content-Length"]))
            receipts.append((raw, self.headers.get("Authorization")))
            content = {"answer": "Payment is due within thirty days.",
                       "source_ids": [gate.memory.records[0]["id"]], "abstained": False}
            data = {"id": "offline-response", "object": "chat.completion", "created": 0,
                    "model": PROVIDER_MODEL, "usage": {"prompt_tokens": 100,
                    "completion_tokens": 50, "total_tokens": 150},
                    "choices": [{"index": 0, "finish_reason": "stop", "message": {
                        "role": "assistant", "content": json.dumps(content)}}]}
            kind = mode["kind"]
            if kind == "citation":
                content["source_ids"] = ["unknown"]
                data["choices"][0]["message"]["content"] = json.dumps(content)
            if kind == "length":
                data["choices"][0]["finish_reason"] = "length"
            if kind == "tool":
                data["choices"][0]["message"]["tool_calls"] = [{"id": "unexpected"}]
            if kind == "model":
                data["model"] = "wrong"
            if kind == "usage":
                data["usage"]["completion_tokens"] = True
            if kind == "cancel":
                gate.cancel()
            if kind == "disconnect":
                self.close_connection = True
                return
            if kind == "slow":
                time.sleep(0.15)
            body = {"malformed": b"{", "oversize": b"x" * 65537}.get(kind, json.dumps(data).encode())
            try:
                self.send_response(int(kind) if kind.isdecimal() else 200)
                self.send_header("Content-Length", str(len(body) + (3 if kind == "truncated" else 0)))
                self.end_headers()
                self.wfile.write(body)
            except OSError:
                pass
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": .01})
    thread.start()
    audit = Audit()
    path = tmp_path / "business.sqlite3"
    records = seed_fixture(path, tmp_path / "documents", audit)
    store = LocalSQLiteVectorRetriever(path, read_only=True)
    secret = InMemoryEnterpriseSecretBackend()
    secret.write(SECRET_REF, DUMMY_KEY)
    campaign = Campaign.initialize(tmp_path / "campaign.sqlite3")
    def review(r):
        reviews.append(r)
        return mode["kind"] != "deny"
    gate = R1OfflineGate(PolicyAuthorizationGateway((PolicyRule("model.egress"),)),
        audit, review, upstream_port=server.server_port, campaign=campaign, secret_store=secret, tokenizer=tokenizer)
    gate.bind_memory(store, records, read_policy(records))
    gate.memory.prefetch({"query": QUESTION, "session": gate.session})
    raw = json.dumps({"model": LOGICAL_MODEL, "max_tokens": 1024, "stream": False,
        "options": {"num_ctx": 65536}, "messages": [{"role": "system", "content": "C:\\Users\\PRIVATE_HOST_CANARY"}, {"role": "user", "content":
            QUESTION + "\n\n" + context_block(gate.memory.context)}]}).encode()
    yield gate, raw, receipts, reviews, mode
    gate.close()
    store.close()
    server.shutdown()
    server.server_close()
    thread.join(2)
    assert not thread.is_alive()


def call(gate, raw):
    gate.admit(gate.token)
    return gate.execute(raw)


def test_wire_mapping_approval_variable_response_and_terminal(bound):
    gate, raw, receipts, reviews, _ = bound
    response = call(gate, raw)
    gate.deliver(lambda: None)
    result = gate.finalize(dict(completed=True, failed=False, final_response=gate.answer_text))
    wire = receipts[0][0]
    assert wire == reviews[0].body and wire != raw
    assert reviews[0].sha256 == hashlib.sha256(wire).hexdigest() == gate.body_hash
    assert gate.native_hash == hashlib.sha256(raw).hexdigest()
    body = json.loads(wire)
    expected_messages = [{"role": "system", "content": SYSTEM_PATH.read_text()}, json.loads(raw)["messages"][1]]
    assert body == {"messages": expected_messages, "model": PROVIDER_MODEL,
        "max_completion_tokens": 1024, "stream": False, "store": False,
        "reasoning_effort": "none", "service_tier": "default"}
    assert receipts[0][1] == "Bearer " + DUMMY_KEY
    assert result["outcome"] == "completed" and result["sources"]
    assert json.loads(response)["choices"][0]["message"]["content"] == result["answer"]
    terminal = [r for r in gate.audit.records if r.event_type == "pilot.terminal_outcome"]
    assert len(terminal) == 1 and terminal[0].metadata["native_body_sha256"] == gate.native_hash
    assert terminal[0].metadata["destination"] == gate.destination
    assert all(DUMMY_KEY not in r.to_json() for r in gate.audit.records)


@pytest.mark.parametrize("kind,reason", [
    ("deny", "operator_denied"), ("key", "offline_secret_unavailable"),
    ("real_key", "offline_secret_unavailable"), ("budget", "campaign_exhausted"),
    ("expire", "approval_expired"), ("cancel", "cancelled"),
    ("source", "memory_changed"), ("policy", "policy_denied"),
    ("audit", "audit_or_gate_failed"), ("memory", "memory_pending"),
])
def test_pre_send_controls(bound, kind, reason):
    gate, raw, receipts, _, mode = bound
    if kind == "deny":
        mode["kind"] = "deny"
    if kind == "key":
        gate.secret_store.delete(SECRET_REF)
    if kind == "real_key":
        gate.secret_store.write(SECRET_REF, "not-our-dummy")
    if kind == "budget":
        for i in range(12):
            gate.campaign.reserve(str(i), "a" * 64)
    if kind == "expire":
        gate.approval_seconds = 0.01
        gate.review = lambda _: time.sleep(.05)
    if kind == "cancel":
        gate.review = lambda _: (gate.cancel(), True)[1]
    if kind == "source":
        gate.memory.manifest = {}
    if kind == "policy":
        gate.gateway = PolicyAuthorizationGateway(())
    if kind == "audit":
        gate.audit.fail = "pilot.dispatch_intent"
    if kind == "memory":
        gate.memory.status = "pending"
    with pytest.raises(GateError) as error:
        call(gate, raw)
    assert error.value.code == reason and not receipts and gate.dispatches == 0
    assert gate.finalize({})["answer"] is None


@pytest.mark.parametrize("kind", ["401", "403", "429", "500", "302", "malformed", "oversize",
    "truncated", "disconnect", "slow", "model", "tool", "length", "citation", "usage", "cancel"])
def test_post_send_faults_never_retry(bound, kind):
    gate, raw, receipts, _, mode = bound
    mode["kind"] = kind
    if kind == "slow":
        gate.upstream_seconds = .03
    with pytest.raises(GateError):
        call(gate, raw)
    result = gate.finalize({})
    assert len(receipts) == gate.dispatches == 1 and result["answer"] is None
    assert result["outcome"] == "uncertain"


@pytest.mark.parametrize("event", ["dispatch_outcome", "response_delivery", "terminal_outcome"])
def test_post_effect_audit_failures(bound, event):
    gate, raw, receipts, _, _ = bound
    gate.audit.fail = "pilot." + event
    try:
        call(gate, raw)
        gate.deliver(lambda: None)
    except GateError:
        pass
    result = gate.finalize(dict(completed=True, failed=False, final_response=gate.answer_text))
    assert result["audit_unresolved"] and result["dispatches"] == len(receipts) == 1
    assert result["delivery_committed"] is (event == "terminal_outcome")
    assert result["answer"] is None


@pytest.mark.parametrize("mutation", ["field", "model", "cap", "stream", "duplicate", "size"])
def test_native_allowlist(bound, mutation):
    gate, raw, receipts, _, _ = bound
    b = json.loads(raw)
    if mutation == "field": b["extra"] = "undeclared"
    if mutation == "model": b["model"] = PROVIDER_MODEL
    if mutation == "cap": b["max_tokens"] = True
    if mutation == "stream": b["stream"] = True
    raw = json.dumps(b).encode()
    if mutation == "duplicate": raw = raw[:-1] + b',"model":"other"}'
    if mutation == "size": raw = b"x" * 16385
    with pytest.raises(GateError): call(gate, raw)
    assert not receipts


def test_wrong_token_replay_and_changed_wire(bound):
    gate, raw, receipts, _, _ = bound
    with pytest.raises(GateError): gate.admit("wrong")
    gate.admit(gate.token)
    with pytest.raises(GateError): gate.admit(gate.token)
    gate.prepare_body(raw)
    with pytest.raises(GateError): gate.check_prerequisites(gate.prepared_wire + b" ")
    assert not receipts


@pytest.mark.parametrize("attribute", ["actor", "session", "turn", "token", "destination", "model_name", "upstream_port", "projection_version"])
def test_scope_change_during_review_blocks_send(bound, attribute):
    gate, raw, receipts, _, _ = bound
    def review(_):
        setattr(gate, attribute, 1 if attribute == "upstream_port" else "changed")
        return True
    gate.review = review
    with pytest.raises(GateError) as error: call(gate, raw)
    assert error.value.code == "scope_changed" and not receipts


def test_campaign_restart_replay_and_concurrent_connections(tmp_path):
    path = tmp_path / "ledger.sqlite3"
    c = Campaign.initialize(path)
    def reserve(i):
        try:
            Campaign(path, c.campaign_id).reserve(str(i), "a" * 64)
            return True
        except GateError:
            return False
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        assert sum(pool.map(reserve, range(20))) == 12
    with pytest.raises(GateError): Campaign(path, c.campaign_id).reserve("new", "b" * 64)
    with pytest.raises(FileExistsError): Campaign.initialize(path)
    assert MANIFEST["live_enabled"] is MANIFEST["token_budget_qualified"] is False
    other = Campaign.initialize(tmp_path / "other.sqlite3")
    other.reserve("same", "a" * 64)
    with pytest.raises(GateError) as error: other.reserve("same", "a" * 64)
    assert error.value.code == "reservation_replay"


def reserve_in_process(path, campaign_id, turn):
    try:
        Campaign(path, campaign_id).reserve(turn, "a" * 64)
        return True
    except GateError:
        return False


def test_campaign_independent_processes_share_limit(tmp_path):
    path = tmp_path / "ledger.sqlite3"
    campaign = Campaign.initialize(path)
    with concurrent.futures.ProcessPoolExecutor(max_workers=3) as pool:
        futures = [pool.submit(reserve_in_process, path, campaign.campaign_id, str(i)) for i in range(16)]
        assert sum(f.result(timeout=20) for f in futures) == 12
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("SELECT COUNT(*) FROM reservations").fetchone()[0] == 12


@pytest.mark.parametrize("kind", ["missing", "corrupt", "manifest", "identity"])
def test_bad_campaign_fails_closed(tmp_path, kind):
    path = tmp_path / "ledger.sqlite3"
    c = Campaign.initialize(path)
    if kind == "missing": path.unlink()
    if kind == "corrupt": path.write_bytes(b"bad")
    if kind == "manifest":
        with closing(sqlite3.connect(path)) as db:
            with db:
                db.execute("UPDATE campaign SET manifest=?", (b"changed",))
    if kind == "identity": c = Campaign(path, "wrong")
    with pytest.raises(GateError): c.reserve("turn", "a" * 64)
    if kind == "missing": assert not path.exists()


def test_actual_windows_dpapi_dummy_roundtrip(tmp_path):
    store = WindowsDPAPISecretStore(tmp_path / "secrets")
    store.write(SECRET_REF, DUMMY_KEY)
    assert store.read(SECRET_REF) == DUMMY_KEY
    assert all(DUMMY_KEY.encode() not in p.read_bytes() for p in tmp_path.rglob("*.secret"))
    store.delete(SECRET_REF)
    assert not store.contains(SECRET_REF)
    with pytest.raises(Exception): store.read(SECRET_REF)


@pytest.mark.parametrize("after_commit", [False, True])
def test_ledger_commit_failure_never_sends(bound, monkeypatch, after_commit):
    gate, raw, receipts, _, _ = bound
    real_connect = sqlite3.connect
    class Connection:
        def __init__(self, *args, **kwargs): self.inner = real_connect(*args, **kwargs)
        def execute(self, *args): return self.inner.execute(*args)
        def commit(self):
            if after_commit: self.inner.commit()
            raise sqlite3.OperationalError("offline commit failure")
        def close(self): self.inner.close()
    monkeypatch.setattr("project_maya.r1_offline.sqlite3.connect", Connection)
    with pytest.raises(GateError) as error: call(gate, raw)
    assert error.value.code == "campaign_unavailable" and not receipts
    with closing(real_connect(gate.campaign.path)) as db:
        assert db.execute("SELECT COUNT(*) FROM reservations").fetchone()[0] == int(after_commit)


def test_r1_report_failure_retains_variable_committed_result(bound, tmp_path, monkeypatch, capsys):
    from project_maya.pilot_entry import publish_report
    gate, raw, _, _, _ = bound
    call(gate, raw)
    gate.deliver(lambda: None)
    result = gate.finalize(dict(completed=True, failed=False, final_response=gate.answer_text))
    report = {"result": result, "report_path": str(tmp_path / "missing" / "report.json"),
        "child_exit": 0, "child_stop": "natural", "receipts_joined": True,
        "receipts": [{}], "listeners_closed": True, "ports": []}
    assert publish_report(report) is False
    visible = json.loads(capsys.readouterr().out)
    assert visible["dispatches"] == 1 and visible["delivery_committed"] is True
