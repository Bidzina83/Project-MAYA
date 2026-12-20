"""Bounded Beacon acceptance using the existing turn runner and loopback TLS."""
from contextlib import ExitStack, closing
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import io
import json
from pathlib import Path
import re
import shutil
import sqlite3
import ssl
import sys
import threading
from types import SimpleNamespace
from unittest.mock import patch

import check_r1_l2_restart as evidence
import r1_l2_entry as entry
from r1_l2_live_launcher import fixture_from, verify_campaign
import r1_l3_live_launcher as launcher


BASE = evidence.BASE
STEM = "r1-l2-live-candidate-2"
PACKAGE = BASE / (STEM + "-checks/extracted/Maya-R1-L2-Live-Candidate-2")
PYTHON = PACKAGE / "python/python.exe"
SNAPSHOT = BASE / (STEM + "-memory")
OUT = BASE / "r1-l3-launcher-checks"
SOURCE = "business:9305ba04593cb2886cacec2f60237fd23d4f90a27019cb1cc9accd2f65e439c2:0"
WIRE = "9cc04bf9afe6db999d186883795d37550157461a7407c5f12b1474de82c47448"
QUESTION = "What are Beacon delivery terms?"
ANSWER = "Delivery is within 7 calendar days of confirmation."
DUMMY = "maya-l3-offline-fixture-not-provider-key"
MATRIX = {
    "approve": ("completed", 1),
    "deny": ("operator_denied", 0),
    "expiry": ("approval_expired", 0),
    "post-connect-expiry": ("approval_expired", 0),
    "queued-y": ("operator_denied", 0),
    "prior-code": ("operator_denied", 0),
    "missing": ("memory_empty", 0),
    "forbidden": ("memory_denied", 0),
    "extra-acme": ("l3_context_mismatch", 0),
    "acme-citation": ("response_invalid", 1),
    "mixed-citation": ("response_invalid", 1),
    "misleading-wording": ("completed", 1),
}


class ConsoleFixture(io.StringIO):
    """Feed the actual code reader, not a replacement consent callback."""
    def __init__(self, case, previous_code):
        super().__init__()
        self.case, self.previous_code = case, previous_code
        self.code = None
        self.done = threading.Event()
        self.interactive = case.startswith("console-")

    def write(self, value):
        if self.interactive:
            sys.stdout.write(value)
            sys.stdout.flush()
        if match := re.match(r"Type ([0-9a-f]{8}) to approve", value):
            self.code = match[1]
        return super().write(value)

    def readline(self):
        if self.interactive:
            return sys.stdin.readline()
        if self.case == "expiry":
            self.done.wait(35)
            return ""
        return {"deny": "n", "queued-y": "y", "prior-code": self.previous_code}.get(self.case, self.code) + "\n"


class DummyStore:
    present = True

    def read(self, ref):
        assert ref == entry.trial.TRIAL_REF and self.present
        return DUMMY

    def delete(self, ref):
        assert ref == entry.trial.TRIAL_REF
        self.present = False

    def contains(self, ref):
        assert ref == entry.trial.TRIAL_REF
        return self.present


def snapshot_layouts(verified):
    artifact, prior = verified
    fixture = OUT / "snapshot-layouts"
    package = fixture / "metadata"
    package.mkdir(parents=True)
    hashes = entry.memory_hashes(SNAPSHOT)
    results = {}
    for label in ("siblings", "same", "snapshot-ancestor", "snapshot-descendant"):
        base = fixture / label
        state = (base / ("memory/state" if label == "snapshot-ancestor" else "state")).resolve()
        memory = {"siblings": base / "memory", "same": state,
                  "snapshot-ancestor": state.parent, "snapshot-descendant": state / "memory"}[label]
        state.mkdir(parents=True)
        shutil.copytree(SNAPSHOT, memory, dirs_exist_ok=True)
        campaign = entry.trial.TrialCampaign.initialize(state / "campaign.sqlite3")
        archive = (base / "unbuilt.zip").resolve()
        scope = {"case": "L3", "campaign": campaign.campaign_id, "state_root": str(state),
                 "archive": str(archive), "l1_state": str(evidence.SPENT[1]), "prior": prior,
                 "snapshot": {"path": str(memory.resolve()), "files": hashes}}
        manifest = {"live_enabled": False, "key_provisioning_enabled": False, "l3_live_capable": True,
                    "l3_authorization": scope}
        manifest_path = package / "manifest.json"
        manifest_path.write_bytes(entry.encoded(manifest))
        descriptor = base / "binding.json"
        evidence.write(descriptor, {"schema": "maya.r1.l3.package-binding.v1", "archive": str(archive),
            "archive_sha256": artifact["archive_sha256"], "manifest_sha256": entry.digest(manifest_path),
            "scope": scope})
        # No package is assembled. Stub only the package/debit readback, not the binding verifier.
        with patch.object(launcher, "verify_inputs", return_value=verified) as readback, io.StringIO() as stderr:
            with patch.object(sys, "stderr", stderr):
                status = launcher.main(["verify", "--binding", str(descriptor), "--binding-sha256",
                                        entry.digest(descriptor), "--campaign", str(state)], package=package)
            readback.assert_called_once()
            assert (status, stderr.getvalue()) == ((0, "") if label == "siblings"
                                                  else (2, "l2_refused:l2_snapshot_mismatch\n"))
        assert not archive.exists() and not (state / "l3-attempt.json").exists()
        assert not (state / "l3-approval.json").exists() and not evidence.ledger(campaign.path)
        results[label] = status == 0
    return results


def run_case(case, package, fixture, tls, certs, verified, wire, records, code):
    root = OUT / case
    root.mkdir()
    memory = OUT / (case + "-memory")
    shutil.copytree(SNAPSHOT, memory)
    if case == "missing":
        with closing(sqlite3.connect(memory / "business.sqlite3")) as db, db:
            for table in ("memory_records", "memory_records_fts"):
                assert db.execute(f"DELETE FROM {table} WHERE record_id=?", (SOURCE,)).rowcount == 1
    if case == "extra-acme":
        with closing(sqlite3.connect(memory / "business.sqlite3")) as db, db:
            # Exercise a search hit for Acme without replacing its stored document.
            assert db.execute("UPDATE memory_records_fts SET content=content || ' R1_BEACON' WHERE record_id=?",
                              (entry.SOURCE,)).rowcount == 1
    db_path = memory / "business.sqlite3"
    before = evidence.business(db_path)
    assert entry.SOURCE in {r[0] for r in before["memory_records"]}
    campaign = entry.trial.TrialCampaign.initialize(root / "campaign.sqlite3")
    artifact, prior = verified
    bound = entry.binding(root, campaign.campaign_id, artifact,
                          {"path": str(memory), "files": entry.memory_hashes(memory)}, prior,
                          case="L3", wire=WIRE)
    receipts = []
    console = ConsoleFixture(case, code)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.load_verify_locations(cafile=str(certs / "ca.pem"))
    connected = []

    class ExpiringConnection(entry.trial._ProviderConnection):
        def connect(self):
            super().connect()
            self.remaining()
            connected.append(True)

    class Receiver(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            pass

        def do_POST(self):
            self.connection.settimeout(2)
            size = int(self.headers["Content-Length"])
            raw = self.rfile.read(size) if size == len(wire) else b""
            valid = (raw == wire and self.path == "/v1/chat/completions"
                     and self.headers.get("Authorization") == "Bearer " + DUMMY)
            receipts.append({"valid": valid, "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)})
            citations = {"acme-citation": [entry.SOURCE], "mixed-citation": [SOURCE, entry.SOURCE]}
            text = "Acme delivers within 7 calendar days of confirmation." if case == "misleading-wording" else ANSWER
            answer = json.dumps({"answer": text, "source_ids": citations.get(case, [SOURCE]),
                                 "abstained": False})
            body = json.dumps({"model": entry.PROVIDER_MODEL, "id": "chatcmpl-l3-offline",
                "usage": {"prompt_tokens": 326, "completion_tokens": 80, "total_tokens": 406},
                "choices": [{"finish_reason": "stop", "message": {"role": "assistant",
                                                                  "content": answer}}]}).encode()
            self.send_response(200 if valid else 400)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    class ContextProbe(launcher.BeaconGate):
        def bind_memory(self, store, manifest, gateway, **kwargs):
            if case == "extra-acme":
                from project_maya.governance import PolicyAuthorizationGateway, PolicyRule
                gateway = PolicyAuthorizationGateway((
                    PolicyRule("memory.read", "business_document", "search", "synthetic-operator"),
                    PolicyRule("memory.read", SOURCE, "recall", "synthetic-operator"),
                    PolicyRule("memory.read", entry.SOURCE, "recall", "synthetic-operator")))
            super().bind_memory(store, manifest, gateway, **kwargs)

    def authority():
        assert not (root / "l3-approval.json").exists()
        return b"l3-offline-fixture-only"

    with ExitStack() as stack:
        receiver = entry.serve(stack, tls.secure_server(ThreadingHTTPServer(("127.0.0.1", 0), Receiver), certs))
        if case == "post-connect-expiry":
            clock = entry.ApprovalWindow.clock

            def expiry_clock(window):
                now = clock(window)
                return window.deadline if connected else now

            stack.enter_context(patch.object(entry.ApprovalWindow, "clock", expiry_clock))

        def connection(deadline):
            connection_type = ExpiringConnection if case == "post-connect-expiry" else entry.trial._ProviderConnection
            return connection_type(context, 30, deadline=deadline,
                resolve=lambda _: "127.0.0.1", port=receiver.server_port)
        def verify(path, pin, state, *, package, allow_consumed, live_capable):
            assert path == BASE / (STEM + "/binding.json") and pin == entry.digest(path)
            assert state == root and not live_capable
            verify_campaign(state, campaign.campaign_id, allow_consumed=allow_consumed, case="L3")
            return bound

        rehearsal = SimpleNamespace(verify=verify, authority=authority, connection=connection,
            secret=DummyStore(), review_options={"review_stream": console, "output": console,
                                                  "allow_recall": case != "forbidden"})
        flags = ["--binding", str(BASE / (STEM + "/binding.json")), "--binding-sha256",
                 entry.digest(BASE / (STEM + "/binding.json")), "--campaign", str(root)]
        invoke = lambda action: launcher.main([action, *flags], package=package, rehearsal=rehearsal,
                                               gate=ContextProbe if case == "extra-acme" else None)
        if console.interactive:
            assert sys.stdin.isatty() and sys.stdout.isatty()
            print("OFFLINE L3. " + ("Queue y and Enter NOW." if case == "console-queued" else
                                   "Enter the displayed approval code after reviewing Beacon."), flush=True)
            if case == "console-queued":
                entry.time.sleep(20)
        try:
            status = invoke("run")
        finally:
            console.done.set()
    reason, attempts = {"console-fresh": ("completed", 1), "console-queued": ("operator_denied", 0),
                        **MATRIX}[case]
    expired_after_commit = case == "post-connect-expiry"
    dispatches = 1 if expired_after_commit else attempts
    report = evidence.read(root / "run/report.json")
    assert status == (0 if not expired_after_commit and reason in
                      {"completed", "approval_expired", "operator_denied"} else 2)
    result = report["result"]
    assert result["reason"] == reason and not result["audit_unresolved"], result
    assert report["http_attempts"] == len(receipts) == attempts and result["dispatches"] == dispatches
    assert all(r == {"valid": True, "sha256": WIRE, "bytes": len(wire)} for r in receipts)
    audit = evidence.events(root / "run/audit.jsonl")
    terminal, = [e["metadata"] for e in audit if e["event_type"] == "pilot.terminal_outcome"]
    assert terminal["terminal_reason"] == reason and terminal["http_attempts"] == str(attempts)
    assert evidence.ledger(root / "campaign.sqlite3") == ([(terminal["turn"], WIRE)] if dispatches else [])
    if expired_after_commit:
        decision, = [e for e in audit if e["event_type"] == "pilot.operator_decision"]
        assert connected == [True] and decision["decision"] == "allow"
        assert result["outcome"] == "uncertain" and terminal["dispatches"] == "1"
        assert not report["provider_response_observed"]
    assert report["child_exit"] == 0 and report["child_stop"] == "natural" and report["listeners_closed"]
    for port in (*report["ports"], receiver.server_port):
        evidence.assert_closed(port)
    if case in {"missing", "forbidden", "extra-acme"}:
        assert not console.getvalue()
    else:
        preview, _, _ = console.getvalue().rsplit("\n", 2)
        shown = json.loads(preview)
        assert shown["destination"] == entry.trial.PROPOSED_ENDPOINT and shown["sha256"] == WIRE
        assert entry.encoded(shown["payload"]) == wire
    if case == "prior-code":
        assert console.code != code
    if case in {"approve", "console-fresh"}:
        assert json.loads(result["answer"]) == {"answer": ANSWER, "source_ids": [SOURCE], "abstained": False}
        assert [s["id"] for s in result["sources"]] == [SOURCE] and result["delivery_committed"]
        assert result["sources"][0]["source_hash"] == records[SOURCE]["source_hash"]
    elif case == "misleading-wording":
        answer = json.loads(result["answer"])
        assert answer["source_ids"] == [SOURCE] and "Acme" in answer["answer"]
    else:
        assert result["answer"] is None and result["sources"] == [] and not result["delivery_committed"]
    assert evidence.business(db_path) == before and entry.memory_hashes(memory) == bound["snapshot"]["files"]
    claim_path, ledger_path = root / "l3-attempt.json", root / "campaign.sqlite3"
    preserved = entry.digest(claim_path), entry.digest(ledger_path)
    assert invoke("run") == 2
    assert invoke("cleanup") == invoke("cleanup") == 0 and not rehearsal.secret.present
    assert preserved == (entry.digest(claim_path), entry.digest(ledger_path))
    assert not (root / "l3-approval.json").exists() and not list(root.rglob("*.secret"))
    summary = {"reason": reason, "attempts": attempts, "dispatches": dispatches,
               "receipts": receipts, "turn": terminal["turn"]}
    evidence.write(root / "checks.json", summary)
    print(case, "PASS", flush=True)
    return summary, console.code


def main():
    global OUT
    mode = sys.argv[1] if len(sys.argv) > 1 else "matrix"
    assert mode in {"matrix", "correction", "console-fresh", "console-queued"}
    if mode != "matrix":
        OUT = OUT.with_name(OUT.name + "-" + mode)
    assert __debug__ and Path(sys.executable).resolve() == PYTHON
    evidence.install_guard(PACKAGE / "checks/accept_maya_r1_offline.py", python=PYTHON)
    descriptor_path = BASE / (STEM + "/binding.json")
    assert entry.digest(descriptor_path) == "92cdbf9928d060206ffbe7c1f56a55c2188a48087931844fa116d41183d724ef"
    descriptor = evidence.read(descriptor_path)
    artifact, l1 = entry.verified_inputs(PACKAGE, Path(descriptor["archive"]), descriptor["archive_sha256"],
                                    descriptor["manifest_sha256"], evidence.SPENT[1])
    verified = artifact, launcher.verify_l2_debit(BASE / (STEM + "-state"), l1)
    assert entry.memory_hashes(SNAPSHOT) == descriptor["scope"]["snapshot"]["files"]
    saved = BASE / "r1-trial-offline-20261212-verification1/evidence/beacon/wire.json"
    wire = entry.encoded(evidence.read(saved))
    assert len(wire) == 1488 and hashlib.sha256(wire).hexdigest() == WIRE
    records = evidence.read(SNAPSHOT / "records.json")
    assert records[SOURCE]["source_path"] == "beacon.txt" and records[entry.SOURCE]["source_path"] == "acme.txt"
    assert b"acme" not in wire.lower() and all(k.encode() not in wire for k in records if k != SOURCE)
    roots = (*evidence.SPENT, BASE / (STEM + "-state"), SNAPSHOT, PACKAGE)
    archives = [Path(descriptor["archive"]), *(BASE / f"r1-l1-live-candidate-{n}/Maya-R1-L1-Live-Candidate-{n}.zip"
                                              for n in (2, 3))]
    def inventory():
        return ({p: evidence.inventory(p) for p in roots}, {p: evidence.sha(p) for p in archives})
    before = inventory()
    fixture = fixture_from(PACKAGE)
    spec = importlib.util.spec_from_file_location("l3_tls", PACKAGE / "checks/r1_tls_fixture.py")
    tls = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tls)
    OUT.mkdir()
    results, approved_code, layouts = {}, None, {}
    try:
        if mode in {"matrix", "correction"}:
            layouts = snapshot_layouts(verified)
        certs = tls.certificates(OUT / "tls", dns_name=entry.trial.HOST)
        cases = MATRIX if mode == "matrix" else (
            ("approve", "deny", "expiry", "post-connect-expiry") if mode == "correction" else (mode,))
        for case in cases:
            results[case], code = run_case(case, PACKAGE, fixture, tls, certs, verified, wire, records, approved_code)
            if case == "approve":
                approved_code = code
    finally:
        unchanged = inventory() == before
        evidence.write(OUT / "preservation.json", {"spent_campaigns_and_artifacts_unchanged": unchanged})
        assert unchanged
    evidence.write(OUT / "verification.json", {"cases": results, "snapshot_layouts_accepted": layouts,
        "wire_sha256": WIRE, "source": SOURCE,
        "provider_calls": 0, "activation_written": False, "keys_created": 0})


if __name__ == "__main__":
    main()
