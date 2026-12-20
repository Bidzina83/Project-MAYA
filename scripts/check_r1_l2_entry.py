"""Bounded offline checks for the L2 source entry against installed Candidate 3."""
from contextlib import ExitStack, closing, redirect_stdout
from datetime import datetime, timedelta, timezone
import hashlib
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import importlib.util
import importlib.metadata
import io
import json
import re
from pathlib import Path
import shutil
import sqlite3
import ssl
import subprocess
import sys
import threading
import time
from unittest.mock import patch

import check_r1_l2_restart as previous
import r1_l2_entry as l2


CASES = ("approve", "deny", "expiry", "stale", "missing", "forbidden",
         "cancel", "withdraw", "report_failure", "native_readback_failure", "memory_readback_failure")
PACKAGE = previous.PACKAGE
OUT = previous.BASE / "r1-l2-entry-20261214-binding-readback"
ARCHIVE = previous.BASE / "r1-l1-live-candidate-3" / (previous.NAME + ".zip")
ARCHIVE_SHA = "de8625fa7963b59520346ba6b7edbf15e8349f23537d6c4774e6ba1bd273d2a5"
WIRE = l2.WIRE
APPROVALS = {}
DUMMY = "maya-l2-test-only-not-provider-key"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def refuse(call, reason):
    try:
        call()
    except l2.GateError as error:
        assert error.code == reason, error.code
    else:
        raise AssertionError(f"expected refusal: {reason}")


def frozen():
    profile = Path(previous.read(previous.SPENT[1] / "l1-attempt.json")["profile_root"])
    archives = [previous.BASE / f"r1-l1-live-candidate-{n}/Maya-R1-L1-Live-Candidate-{n}.zip"
                for n in (2, 3)]
    return {**{str(p): previous.inventory(p) for p in (*previous.SPENT, profile, PACKAGE)},
            **{str(p): previous.sha(p) for p in archives}}


def finalize_snapshot(memory, *, missing):
    path = memory / "business.sqlite3"
    before = previous.business(path)
    with closing(sqlite3.connect(path)) as db:
        if missing:
            with db:
                assert db.execute("DELETE FROM memory_records WHERE record_id=?", (l2.SOURCE,)).rowcount == 1
                assert db.execute("DELETE FROM memory_records_fts WHERE record_id=?", (l2.SOURCE,)).rowcount == 1
        if db.execute("PRAGMA journal_mode").fetchone() == ("wal",):
            assert db.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone() == (0, 0, 0)
        assert db.execute("PRAGMA journal_mode=DELETE").fetchone() == ("delete",)
    expected = dict(before)
    if missing:
        for table in ("memory_records", "memory_records_fts"):
            expected[table] = [row for row in before[table] if row[0] != l2.SOURCE]
    assert previous.business(path) == expected
    return l2.memory_hashes(memory), expected


def setup(case, verified):
    root = OUT / case
    root.mkdir()
    memory = OUT / (case + "-memory")
    memory.mkdir()
    snapshot = previous.BASE / "r1-l2-restart-20261214-verified/snapshot"
    for name in l2.MEMORY:
        if (snapshot / name).exists():
            shutil.copyfile(snapshot / name, memory / name)
    files, before = finalize_snapshot(memory, missing=case == "missing")
    campaign = l2.trial.TrialCampaign.initialize(root / "campaign.sqlite3")
    artifact, prior = verified
    bound = l2.binding(root, campaign.campaign_id, artifact,
        {"path": str(memory), "files": files}, prior)
    expires = (datetime.now(timezone.utc) + timedelta(minutes=10)).strftime("%Y-%m-%dT%H:%M:%SZ")
    previous.write(root / "l2-approval.json", {**bound, "decision": "approve-one-L2", "expires_utc": expires})
    return root, memory, campaign, bound, before


def case_run(case, fixture, tls, certs, verified):
    root, memory, campaign, bound, before = setup(case, verified)
    receipts, errors = [], []
    waited = threading.Event()
    prompt = io.StringIO()
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.load_verify_locations(cafile=str(certs / "ca.pem"))

    class Secret:
        def read(self, ref):
            assert ref == l2.trial.TRIAL_REF
            return DUMMY

    class Receiver(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            pass

        def do_POST(self):
            self.connection.settimeout(2)
            size = int(self.headers["Content-Length"])
            raw = self.rfile.read(size) if size == 1502 else b""
            digest = hashlib.sha256(raw).hexdigest()
            valid = (digest == WIRE and self.path == "/v1/chat/completions"
                     and self.headers.get("Authorization") == "Bearer " + DUMMY)
            receipts.append({"sha256": digest, "bytes": len(raw), "valid": valid})
            answer = json.dumps({"answer": "Payment within 30 days of invoice.",
                                 "source_ids": [l2.SOURCE], "abstained": False})
            body = json.dumps({"model": l2.PROVIDER_MODEL, "id": "chatcmpl-l2-test",
                "usage": {"prompt_tokens": 326, "completion_tokens": 80, "total_tokens": 406},
                "choices": [{"finish_reason": "stop", "message": {"role": "assistant",
                                                                  "content": answer}}]}).encode()
            self.send_response(200 if valid else 400)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    def decide(scope):
        try:
            assert not previous.ledger(campaign.path) and not receipts
            assert scope[0] == campaign.campaign_id and scope[6] == WIRE
            assert hashlib.sha256(scope[7]).hexdigest() == WIRE
            if case == "stale":
                old = APPROVALS["approve"]
                assert old.allow and old.scope[0:1] != scope[0:1] and old.scope[2:4] != scope[2:4]
                assert old.scope[4:8] == scope[4:8]
                # Give the old affirmative decision a current clock sample so that
                # the binding itself, not timestamp rejection, decides this probe.
                replay = l2.Consent(old.scope, time.monotonic(), old.allow)
                APPROVALS["stale_probe"] = True
                return replay
            if case == "expiry":
                waited.wait(35)
            decision = l2.Consent(scope, time.monotonic(), case not in {"deny", "expiry"})
            APPROVALS[case] = decision
            return decision
        except BaseException as error:
            errors.append(error)
            raise

    with ExitStack() as stack:
        receiver = l2.serve(stack, tls.secure_server(ThreadingHTTPServer(("127.0.0.1", 0), Receiver), certs))
        class Connection(l2.trial._ProviderConnection):
            def connect(self):
                super().connect()
                if case == "withdraw":
                    (root / "l2-approval.json").rename(root / "withdrawn.json")
                if case == "cancel":
                    active[0].cancel_requested.set()
        active = []

        def transport(deadline):
            return Connection(context, 30, deadline=deadline, resolve=lambda _: "127.0.0.1",
                              port=receiver.server_port)
        # Only observe the production gate instance; do not substitute its checks.
        original = l2.L2Gate
        class Observe(original):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                active.append(self)
        fallback = io.StringIO()
        def sink(report):
            if case != "report_failure":
                return l2.publish_report(report)
            with (patch("project_maya.pilot_entry.write_json", side_effect=OSError("fixture")),
                  redirect_stdout(fallback)):
                return l2.publish_report(report)
        read_bytes = Path.read_bytes
        documents = l2.LocalSQLiteVectorRetriever.documents
        def native_read(path):
            if path == root / "run/hermes/native.json":
                assert read_bytes(path)
                return b"{"
            return read_bytes(path)
        def memory_read(store):
            if receipts:
                raise sqlite3.OperationalError("fixture readback failure")
            return documents(store)
        try:
            with ExitStack() as faults:
                faults.enter_context(patch.object(l2, "L2Gate", Observe))
                faults.enter_context(redirect_stdout(fallback if case != "report_failure" else io.StringIO()))
                if case == "native_readback_failure":
                    faults.enter_context(patch.object(Path, "read_bytes", native_read))
                if case == "memory_readback_failure":
                    faults.enter_context(patch.object(l2.LocalSQLiteVectorRetriever, "documents", memory_read))
                report, persisted = l2.run(root, memory, bound, PACKAGE, fixture, Secret(),
                    verified=verified, connection=transport, review_input=decide, output=prompt,
                    allow_recall=case != "forbidden", report_sink=sink)
        finally:
            waited.set()
    assert not errors, errors
    result = report["result"]
    readback = case.endswith("_readback_failure")
    sends = int(case in {"approve", "report_failure"} or readback)
    committed = int(sends or case in {"cancel", "withdraw"})
    reason = {"approve": "completed", "deny": "operator_denied", "expiry": "approval_expired",
              "stale": "operator_denied", "missing": "memory_empty", "forbidden": "memory_denied",
              "cancel": "cancelled_after_dispatch", "withdraw": "l2_activation_required",
              "report_failure": "completed", "native_readback_failure": "l2_readback_failed",
              "memory_readback_failure": "l2_readback_failed"}[case]
    previous.write(root / "checks.json", {"reason": result["reason"], "http_attempts": report["http_attempts"],
                   "dispatches": result["dispatches"], "receipts": receipts, "persisted": persisted,
                   "readback_failed": result.get("readback_failed", [])})
    assert result["reason"] == reason and not result["audit_unresolved"], result
    assert result["dispatches"] == committed and result["delivery_committed"] is bool(sends)
    assert report["http_attempts"] == len(receipts) == sends and all(r["valid"] for r in receipts)
    assert len(previous.ledger(campaign.path)) == committed
    if committed:
        refuse(active[0].reserve_dispatch, "l2_reservation_consumed")
    assert report["child_exit"] == 0 and report["child_stop"] == "natural" and report["listeners_closed"]
    if case != "native_readback_failure":
        assert report["native_provider_calls"] == 1 and Path(report["native_runtime_origin"]) == fixture.FORK / "run_agent.py"
    else:
        assert report["native_provider_calls"] is None
    terminals = [e["metadata"] for e in previous.events(root / "run/audit.jsonl")
                 if e["event_type"] == "pilot.terminal_outcome"]
    assert len(terminals) == 1 and terminals[0]["terminal_reason"] == reason
    assert terminals[0]["http_attempts"] == str(sends)
    assert previous.business(memory / "business.sqlite3") == before
    assert l2.memory_hashes(memory) == bound["snapshot"]["files"]
    if readback:
        assert result["outcome"] == "uncertain" and result["readback_failed"] == [case.split("_")[0]]
        assert result["answer"] is None and result["sources"] == []
        assert report["provider_response_observed"]
        assert terminals[0]["delivery_committed"] == "true"
    elif sends:
        assert json.loads(result["answer"])["answer"] == "Payment within 30 days of invoice."
        assert [s["id"] for s in result["sources"]] == [l2.SOURCE]
    else:
        assert result["answer"] is None
    if case not in {"missing", "forbidden"}:
        preview, line, _ = prompt.getvalue().rsplit("\n", 2)
        shown = json.loads(preview)
        assert shown["sha256"] == WIRE and shown["destination"] == l2.trial.PROPOSED_ENDPOINT
        assert hashlib.sha256(l2.encoded(shown["payload"])).hexdigest() == WIRE
        assert re.fullmatch(r"Type [0-9a-f]{8} to approve or n to deny, then press Enter \(30-second window\)\.", line)
    else:
        assert not prompt.getvalue()
    if case == "report_failure":
        value = json.loads(fallback.getvalue())
        assert not persisted and value["http_attempts"] == value["dispatches"] == 1
        assert value["delivery_committed"] and value["answer"] is None
    else:
        assert persisted
    print(case, "PASS", flush=True)


def boundaries(fixture, verified):
    root, memory, campaign, bound, _ = setup("boundaries", verified)
    def run(**kwargs):
        return l2.run(root, memory, kwargs.pop("bound", bound), PACKAGE, fixture, None,
                      verified=verified, **kwargs)
    def never(_):
        raise AssertionError("bad binding reached transport")
    refuse(run, "l2_live_disabled")
    refuse(lambda: run(connection=never, bound={**bound, "state_root": str(memory)}), "l2_binding_mismatch")
    refuse(lambda: run(connection=never, bound={**bound, "artifact": {"manifest_sha256": "0"*64}}),
           "l2_binding_mismatch")
    refuse(lambda: run(connection=never, bound={**bound, "campaign": bound["prior"]["campaign"]}),
           "l2_binding_mismatch")
    refuse(lambda: run(connection=never, bound={**bound, "prior": {**bound["prior"], "attempts": 0}}),
           "l2_binding_mismatch")
    refuse(lambda: l2.verified_inputs(PACKAGE, ARCHIVE, "0"*64, previous.MANIFEST, previous.SPENT[1]),
           "l2_artifact_mismatch")
    refuse(lambda: l2.verified_inputs(PACKAGE, ARCHIVE, ARCHIVE_SHA, "0"*64, previous.SPENT[1]),
           "l2_artifact_mismatch")
    refuse(lambda: l2.verified_inputs(PACKAGE, ARCHIVE, ARCHIVE_SHA, previous.MANIFEST, previous.SPENT[0]),
           "l2_prior_debit_mismatch")
    changed = OUT / "changed-debit"
    changed.mkdir()
    shutil.copyfile(previous.SPENT[1] / "l1-attempt.json", changed / "l1-attempt.json")
    shutil.copyfile(previous.SPENT[1] / "campaign.sqlite3", changed / "campaign.sqlite3")
    with closing(sqlite3.connect(changed / "campaign.sqlite3")) as db, db:
        db.execute("DELETE FROM reservations")
    refuse(lambda: l2.verified_inputs(PACKAGE, ARCHIVE, ARCHIVE_SHA, previous.MANIFEST, changed),
           "l2_prior_debit_mismatch")
    approval = root / "l2-approval.json"
    approval.rename(root / "saved-approval.json")
    refuse(lambda: run(connection=never), "l2_activation_required")
    shutil.copyfile(previous.SPENT[1] / "live-approval.retired.json", approval)
    refuse(lambda: run(connection=never), "l2_activation_required")
    approval.unlink()
    (root / "saved-approval.json").rename(approval)
    records = memory / "records.json"
    original = records.read_bytes()
    records.write_bytes(original + b" ")
    refuse(lambda: run(connection=never), "l2_snapshot_mismatch")
    records.write_bytes(original)
    sidecar = memory / "business.sqlite3-wal"
    sidecar.touch(exist_ok=False)
    refuse(lambda: run(connection=never), "l2_snapshot_mismatch")
    sidecar.unlink()
    with closing(sqlite3.connect(memory / "business.sqlite3")) as db:
        assert db.execute("PRAGMA journal_mode=WAL").fetchone() == ("wal",)
    # A WAL-format database is refused even if it has no sidecar and a matching digest.
    assert not sidecar.exists()
    wal_bound = {**bound, "snapshot": {**bound["snapshot"], "files": {
        name: previous.sha(memory / name) for name in l2.SNAPSHOT_FILES}}}
    saved = previous.read(approval)
    approval.unlink()
    previous.write(approval, {**saved, **wal_bound})
    refuse(lambda: run(connection=never, bound=wal_bound), "l2_snapshot_mismatch")
    assert not (root / "l2-attempt.json").exists() and not previous.ledger(campaign.path)
    barrier = threading.Barrier(2)
    outcomes = []
    def claim():
        barrier.wait()
        try:
            l2.claim(root, campaign, bound)
            outcomes.append("claimed")
        except l2.GateError as error:
            outcomes.append(error.code)
    workers = [threading.Thread(target=claim) for _ in range(2)]
    for worker in workers:
        worker.start()
    for worker in workers:
        worker.join(3)
    assert sorted(outcomes) == ["claimed", "l2_campaign_consumed"]
    refuse(lambda: l2.claim(root, l2.trial.TrialCampaign(campaign.path, campaign.campaign_id), bound),
           "l2_campaign_consumed")
    assert not previous.ledger(campaign.path)
    print("binding and claim checks PASS", flush=True)


def main():
    prior = frozen()
    assert previous.sha(PACKAGE / "manifest.json") == previous.MANIFEST
    manifest = previous.read(PACKAGE / "manifest.json")
    assert {k: v for k, v in prior[str(PACKAGE)].items() if v and k != "manifest.json"} == manifest["files"]
    OUT.mkdir()
    previous.install_guard(PACKAGE / "checks/accept_maya_r1_offline.py")
    fixture = load("l2_fixture", PACKAGE / "checks/accept_maya_r1_offline.py")
    sys.path.remove(str(PACKAGE / "src"))
    fixture.FORK = Path(importlib.metadata.distribution("hermes-agent").locate_file(""))
    tls = load("l2_tls", PACKAGE / "checks/r1_tls_fixture.py")
    try:
        verified = l2.verified_inputs(PACKAGE, ARCHIVE, ARCHIVE_SHA, previous.MANIFEST, previous.SPENT[1])
        boundaries(fixture, verified)
        certs = tls.certificates(OUT / "tls", dns_name=l2.trial.HOST)
        for case in CASES:
            case_run(case, fixture, tls, certs, verified)
        assert APPROVALS["stale_probe"]
    finally:
        unchanged = frozen() == prior
        previous.write(OUT / "preservation.json", {"spent_campaigns_and_payload_unchanged": unchanged})
        assert unchanged
    previous.write(OUT / "verification.json", {"cases": list(CASES), "binding_checks": True,
        "stale_decision_exercised": True, "provider_calls": 0, "real_keys": 0,
        "snapshot_format": "checkpointed-delete-no-sidecars",
        "source_sha256": previous.sha(Path(l2.__file__))})


if __name__ == "__main__":
    assert __debug__ and Path(sys.executable).resolve() == previous.PY
    main()
