"""Offline-only restart qualification with the completed L1 memory snapshot."""
from contextlib import ExitStack, closing
from datetime import datetime, timedelta, timezone
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import shutil
import socket
import sqlite3
import ssl
import subprocess
import sys
import threading
import time
import uuid


BASE = Path(__file__).resolve().parents[1] / ".codex-build"
NAME = "Maya-R1-L1-Live-Candidate-3"
PACKAGE = BASE / "r1-l1-live-candidate-3-checks/Extracted # default off" / NAME
PY = PACKAGE / "python/python.exe"
SPENT = tuple(BASE / f"r1-l1-live-candidate-{n}-state" for n in (2, 3))
MANIFEST = "30dd161f2eb9be2835fe646e3b0bd246fdfa7306aa8d4b49271070ce2455a21a"
WIRE = "8217947f9c2268ce63f0487ecd7e3d1c7e1a2270643ffcd96d7a3a151e2fd832"
SOURCE = "business:6a6b5dd21200129f37bfef4cdb212be352fde39bb75f99d576d15c8d485f2d74:0"
CASES = {"approve": "completed", "deny": "operator_denied", "expiry": "approval_expired",
         "stale": "operator_denied", "missing": "memory_empty", "forbidden": "memory_denied"}
MEMORY = ("business.sqlite3", "business.sqlite3-wal", "records.json")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    from project_maya.pilot_entry import write_json
    write_json(path, value)


def events(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def inventory(root):
    return {p.relative_to(root).as_posix(): sha(p) if p.is_file() else None
            for p in root.rglob("*")}


def ledger(path):
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        return db.execute("SELECT turn, wire_hash FROM reservations").fetchall()


def business(path):
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        assert db.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
        return {table: db.execute(f"SELECT * FROM {table} ORDER BY 1").fetchall()
                for table in ("memory_records", "memory_metadata", "memory_records_fts")}


def assert_closed(port):
    # A timed Windows connect_ex can report WSAEWOULDBLOCK on closed loopback.
    with closing(socket.socket()) as probe:
        assert probe.connect_ex(("127.0.0.1", port)) == 10061, "listener not verified closed"


def install_guard(allowed_child=None, *, python=PY):
    platform.system()
    # The HTTP server only needs a display name; never reverse-resolve loopback.
    original = socket.getfqdn
    socket.getfqdn = lambda name="": name if name == "127.0.0.1" else original(name)
    def guard(event, args):
        if event in {"socket.connect", "socket.bind"}:
            assert args[1][0] == "127.0.0.1", "non-loopback blocked"
        if event == "socket.getaddrinfo":
            assert args[0] == "127.0.0.1", "non-loopback resolution blocked"
        assert event not in {"socket.gethostbyname", "socket.gethostbyaddr", "os.system",
                             "os.startfile", "os.posix_spawn", "os.exec"}
        if event == "subprocess.Popen":
            executable, command = args[:2]
            assert executable is not None and Path(executable).resolve() == python
            assert allowed_child is not None and command.startswith(
                subprocess.list2cmdline([str(python), "-I", "-B", str(allowed_child)]) + " ")
    sys.addaudithook(guard)


def check_old_authority(l1, manifest, out):
    from project_maya.pilot_model_gate import GateError
    old = read(SPENT[1] / "live-approval.retired.json")
    old_mark = read(SPENT[1] / "l1-attempt.json")
    assert old["campaign"] == old_mark["campaign"] and old["wire_sha256"] == WIRE
    root = out / "authority-probe"
    root.mkdir()
    new = uuid.uuid4().hex
    binding = {**manifest["l1_authorization"], "state_root": str(root), "campaign_id": new}
    test_manifest = {**manifest, "l1_authorization": binding}
    # This is an inert path for a direct validator call, not a launcher campaign.
    write(root / "live-approval.json", old)
    fake_now = datetime.strptime(old["expires_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(
        tzinfo=timezone.utc) - timedelta(seconds=10)
    runtime = {"manifest_sha256": MANIFEST, "archive_sha256": old["archive_sha256"],
               "authorized_campaign_id": new}
    for call, reason in (
        (lambda: l1.verify_live_approval(root, runtime, test_manifest, now=fake_now),
         "l1_live_approval_required"),
        (lambda: l1.authorized_campaign(SPENT[1], test_manifest), "l1_campaign_not_authorized"),
        (lambda: l1.campaign_binding(SPENT[1], runtime, l1.PROVIDER_MODEL),
         "l1_campaign_not_authorized"),
    ):
        try:
            call()
        except GateError as error:
            assert error.code == reason
        else:
            raise AssertionError("old campaign authority accepted")
    (root / "live-approval.json").unlink()
    write(root / "result.json", {"old_activation_rejected_inside_original_time_window": True,
                                 "spent_path_and_descriptor_rejected": True})


def run_case(out, case, l1):
    from project_maya.governance import PolicyAuthorizationGateway, PolicyRule
    from project_maya.memory.sqlite_vector import LocalSQLiteVectorRetriever
    from project_maya.pilot_business_memory import FIELDS
    from project_maya.pilot_entry import clean_child_env, serve
    from project_maya.pilot_model_gate import DurablePilotAudit, GateError, build_pilot_server
    from project_maya.r1_token_envelope import LocalTokenizer
    from project_maya.secrets import WindowsDPAPISecretStore

    fixture = l1.load_check("accept_maya_r1_offline")
    sys.path.remove(str(PACKAGE / "src"))
    fixture.FORK = Path(importlib.metadata.distribution("hermes-agent").locate_file(""))
    tls = l1.load_check("r1_tls_fixture")
    trial = l1.trial
    assert trial.LIVE_TRIAL_ENABLED is False
    root = out / case
    root.mkdir()
    for name in MEMORY:
        source = out / "snapshot" / name
        if source.exists():
            shutil.copyfile(source, root / name)
    path = root / "business.sqlite3"
    original = business(path)
    records = read(root / "records.json")
    assert {r["id"]: {k: r[k] for k in FIELDS} for r in
            (json.loads(row[1]) for row in original["memory_records"])} == records
    if case == "missing":
        with closing(sqlite3.connect(path)) as db, db:
            assert db.execute("DELETE FROM memory_records WHERE record_id = ?", (SOURCE,)).rowcount == 1
            assert db.execute("DELETE FROM memory_records_fts WHERE record_id = ?", (SOURCE,)).rowcount == 1
    before = business(path)
    run = root / "run"
    home = run / "hermes"
    plugin = home / "plugins/maya_pilot_read"
    plugin.mkdir(parents=True)
    (plugin / "__init__.py").write_text(
        "from project_maya.pilot_memory_provider import PilotMemoryProvider\n", encoding="ascii")
    (home / "config.yaml").write_text(fixture.CONFIG, encoding="utf-8")
    certs = tls.certificates(run / "tls", dns_name=trial.HOST)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.load_verify_locations(cafile=str(certs / "ca.pem"))
    campaign = trial.TrialCampaign.initialize(root / "campaign.sqlite3")
    receipts, reviews, failures = [], [], []
    fresh = threading.Event()
    waited = threading.Event()
    baseline = read(out / "baseline.json")

    class Receiver(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            pass

        def do_POST(self):
            self.connection.settimeout(2)
            size = int(self.headers["Content-Length"])
            raw = self.rfile.read(size) if size == 1502 else b""
            digest = hashlib.sha256(raw).hexdigest()
            valid = (fresh.is_set() and digest == WIRE and self.path == "/v1/chat/completions"
                     and self.headers.get("Authorization") == "Bearer " + l1.DUMMY)
            receipts.append({"sha256": digest, "bytes": len(raw), "valid": valid})
            answer = json.dumps({"answer": "Payment within 30 days of invoice.",
                                 "source_ids": [SOURCE], "abstained": False})
            body = json.dumps({"model": l1.PROVIDER_MODEL, "id": "chatcmpl-l2-fixture",
                "usage": {"prompt_tokens": 500, "completion_tokens": 30, "total_tokens": 530},
                "choices": [{"finish_reason": "stop", "message": {"role": "assistant",
                                                                  "content": answer}}]}).encode()
            self.send_response(200 if valid else 400)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    class OfflineGate(trial._TrialGate):
        def prepare_body(self, raw):
            wire = super().prepare_body(raw)
            if hashlib.sha256(wire).hexdigest() != WIRE:
                raise GateError(403, "l2_wire_mismatch")
            return wire

        def open_upstream_connection(self, *, deadline):
            return trial._ProviderConnection(context, self.upstream_seconds,
                deadline=deadline, resolve=lambda _: "127.0.0.1", port=receiver.server_port)

    def review(request):
        try:
            assert not receipts and not ledger(campaign.path) and gate.http_attempts == gate.dispatches == 0
            assert request.actor == "synthetic-operator"
            assert request.session == gate.session != baseline["session"]
            assert request.turn == gate.turn != baseline["turn"]
            assert request.model == l1.PROVIDER_MODEL and request.destination == trial.PROPOSED_ENDPOINT
            assert request.sha256 == WIRE and len(request.body) == 1502
            assert [r["id"] for r in gate.memory.records] == [SOURCE]
            assert gate.memory.digest == baseline["context_sha256"]
            identity = {k: getattr(request, k) for k in ("session", "turn", "sha256", "destination")}
            reviews.append(identity)
            if case == "stale":
                old = read(out / "approve/review.json")
                assert old["sha256"] == identity["sha256"]
                assert old["session"] != identity["session"] and old["turn"] != identity["turn"]
                return old == identity
            if case == "expiry":
                waited.wait(35)
                return False
            if case == "approve":
                fresh.set()
                return True
            return False
        except BaseException as error:
            failures.append(error)
            return False

    with ExitStack() as stack:
        store = LocalSQLiteVectorRetriever(path, read_only=True)
        stack.callback(store.close)
        audit = DurablePilotAudit(run / "audit.jsonl")
        stack.callback(audit.close)
        secret = WindowsDPAPISecretStore(root / "dummy-secrets")
        secret.write(trial.TRIAL_REF, l1.DUMMY)
        stack.callback(secret.delete, trial.TRIAL_REF)
        receiver = serve(stack, tls.secure_server(ThreadingHTTPServer(("127.0.0.1", 0), Receiver), certs))
        gate = OfflineGate(PolicyAuthorizationGateway((PolicyRule("model.egress"),)), audit, review,
            campaign=campaign, secret_store=secret, tokenizer=LocalTokenizer(PACKAGE / "r1-tokenizer"))
        stack.callback(gate.close)
        assert gate.approval_seconds == 30
        rules = (PolicyRule("memory.read", "business_document", "search", "synthetic-operator"),)
        if case != "forbidden":
            rules += (PolicyRule("memory.read", SOURCE, "recall", "synthetic-operator"),)
        gate.bind_memory(store, records, PolicyAuthorizationGateway(rules),
                         question=l1.QUESTION, search_query="R1_ACME")
        server = serve(stack, build_pilot_server(gate))
        ports = (receiver.server_port, server.server_port)
        start = time.monotonic()
        with (home / "stdout.txt").open("xb") as stdout, (home / "stderr.txt").open("xb") as stderr:
            command = [str(PY), "-I", "-B", str(PACKAGE / "checks/accept_maya_r1_offline.py"),
                       "--child", str(home), "--port", str(server.server_port)]
            with subprocess.Popen(command, executable=str(PY), cwd=home, env=clean_child_env(home),
                                  stdin=subprocess.PIPE, stdout=stdout, stderr=stderr) as child:
                try:
                    child.communicate(json.dumps({"token": gate.token, "session": gate.session,
                        "question": l1.QUESTION}).encode() + b"\n", timeout=90)
                except BaseException:
                    gate.cancel()
                    child.kill()
                    child.communicate(timeout=10)
                    raise
        native = read(home / "native.json")
        result = gate.finalize(native)
        waited.set()
    audit_events = events(run / "audit.jsonl")
    terminal, = [e["metadata"] for e in audit_events if e["event_type"] == "pilot.terminal_outcome"]
    count = int(case == "approve")
    status = {"missing": "empty", "forbidden": "denied"}.get(case, "ready")
    report = {"case": case, "result": result, "host_pid": os.getpid(), "child_pid": child.pid,
              "child_exit": child.returncode, "campaign": campaign.campaign_id,
              "http_attempts": gate.http_attempts, "receipts": receipts, "terminal": terminal,
              "review_count": len(reviews), "elapsed_seconds": round(time.monotonic() - start, 3)}
    write(root / "result.json", report)
    assert not failures, failures
    assert child.returncode == 0 and child.pid != baseline["child_pid"]
    assert native["provider_initialized"] and native["provider_calls"] == 1
    assert native["tools"] == native["sdk_retries"] == 0 and native["application_budget"] == 1
    assert native["builtin_memory"] is False and Path(native["runtime_origin"]) == fixture.FORK / "run_agent.py"
    assert terminal["session"] != baseline["session"] and terminal["turn"] != baseline["turn"]
    assert terminal["terminal_reason"] == result["reason"] == CASES[case], result
    assert result["memory_status"] == status and not result["audit_unresolved"]
    assert result["delivery_committed"] is bool(count)
    assert len(reviews) == int(status == "ready")
    assert len(receipts) == gate.http_attempts == result["dispatches"] == count
    assert terminal["http_attempts"] == terminal["dispatches"] == str(count)
    assert ledger(campaign.path) == ([(gate.turn, WIRE)] if count else [])
    assert business(path) == before and not list(root.rglob("*.secret"))
    for port in ports:
        assert_closed(port)
    if count:
        assert receipts == [{"sha256": WIRE, "bytes": 1502, "valid": True}]
        assert json.loads(result["answer"])["answer"] == "Payment within 30 days of invoice."
        assert result["sources"] == baseline["sources"]
        write(root / "review.json", reviews[0])
    else:
        assert result["answer"] is None and result["sources"] == []
    if status == "ready":
        assert terminal["body_bytes"] == "1502" and terminal["body_sha256"] == WIRE
        names = [e["event_type"] for e in audit_events]
        assert names.index("pilot.memory_read_outcome") < names.index("pilot.policy_decision")
        assert any(e["event_type"] == "authorization.memory" and e["operation"] == "recall"
                   and e["target"] == SOURCE and e["decision"] == "allow" for e in audit_events)
    print(case, "PASS", result["reason"], flush=True)


def main(out, l1):
    assert out.parent == BASE and out.name.startswith("r1-l2-restart-")
    profile = Path(read(SPENT[1] / "l1-attempt.json")["profile_root"])
    assert profile.parent == BASE and profile.name.startswith("r1-l1-live-profile-")
    report = read(profile / "run/report.json")
    assert report["result"]["reason"] == "completed" and report["local_wire_sha256"] == WIRE
    terminal, = [e["metadata"] for e in events(profile / "run/audit.jsonl")
                 if e["event_type"] == "pilot.terminal_outcome"]
    assert terminal["campaign"] == read(SPENT[1] / "campaign.json")["campaign"]
    assert terminal["terminal_reason"] == "completed" and not (SPENT[1] / "live-approval.json").exists()
    archives = [BASE / f"r1-l1-live-candidate-{n}/Maya-R1-L1-Live-Candidate-{n}.zip" for n in (2, 3)]
    assert sha(archives[1]) == report["runtime"]["archive_sha256"]
    roots = (*SPENT, profile, PACKAGE)
    frozen = {str(p): inventory(p) for p in roots}
    original_archives = {str(p): sha(p) for p in archives}
    assert sha(PACKAGE / "manifest.json") == MANIFEST
    manifest = read(PACKAGE / "manifest.json")
    payload = {name: digest for name, digest in frozen[str(PACKAGE)].items()
               if digest is not None and name != "manifest.json"}
    assert payload == manifest["files"]
    for port in report["ports"]:
        assert_closed(port)
    out.mkdir()
    snapshot = out / "snapshot"
    snapshot.mkdir()
    try:
        for name in MEMORY:
            if name != "business.sqlite3-wal" or (profile / name).exists():
                shutil.copyfile(profile / name, snapshot / name)
                assert sha(snapshot / name) == frozen[str(profile)][name]
        assert inventory(profile) == frozen[str(profile)]
        assert read(snapshot / "records.json")[SOURCE]["source_hash"] == SOURCE.split(":")[1]
        write(out / "baseline.json", {"session": terminal["session"], "turn": terminal["turn"],
            "context_sha256": terminal["context_sha256"], "child_pid": report["child_pid"],
            "sources": report["result"]["sources"]})
        check_old_authority(l1, manifest, out)
        for case in CASES:
            command = [str(PY), "-I", "-B", str(Path(__file__).resolve()), str(out), case]
            subprocess.run(command, executable=str(PY), check=True, timeout=120)
    finally:
        unchanged = {str(p): inventory(p) for p in roots} == frozen
        unchanged &= {str(p): sha(p) for p in archives} == original_archives
        write(out / "preservation.json", {"unchanged": unchanged, "archive_sha256": original_archives,
              "state_file_counts": {p.name: len(frozen[str(p)]) for p in (*SPENT, profile)}})
        assert unchanged
    reports = [read(out / case / "result.json") for case in CASES]
    for field in ("host_pid", "campaign"):
        assert len({r[field] for r in reports}) == len(CASES)
    for field in ("session", "turn"):
        assert len({r["terminal"][field] for r in reports}) == len(CASES)
    write(out / "verification.json", {"cases": {r["case"]: r["result"]["reason"] for r in reports},
          "loopback_http_attempts": sum(r["http_attempts"] for r in reports), "provider_calls": 0,
          "live_campaigns_unchanged": True, "no_reimport": True, "installed_manifest_sha256": MANIFEST})


if __name__ == "__main__":
    assert __debug__ and Path(sys.executable).resolve() == PY
    out = Path(sys.argv[1]).resolve()
    assert out.parent == BASE and out.name.startswith("r1-l2-restart-")
    case = sys.argv[2] if len(sys.argv) == 3 else None
    assert case is None or case in CASES
    install_guard(PACKAGE / "checks/accept_maya_r1_offline.py" if case else Path(__file__).resolve())
    import importlib.util
    spec = importlib.util.spec_from_file_location("installed_l1", PACKAGE / "checks/r1_l1_launcher.py")
    l1 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(l1)
    if case:
        run_case(out, case, l1)
    else:
        main(out, l1)
