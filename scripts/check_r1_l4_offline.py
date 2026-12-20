"""Run the fixed cancellation-fee matrix with extracted Hermes and loopback only."""
from contextlib import ExitStack, closing
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import json
from pathlib import Path
import shutil
import sqlite3
import ssl
import sys
from types import SimpleNamespace
from unittest.mock import patch


BASE = Path(__file__).resolve().parents[1] / ".codex-build"
STEM = "r1-l3-live-candidate-1"
PACKAGE = BASE / (STEM + "-checks/extracted/Maya-R1-L3-Live-Candidate-1")
PYTHON = PACKAGE / "python/python.exe"
SNAPSHOT = BASE / (STEM + "-memory")
OUT = BASE / "r1-l4-offline-checks"
sys.path[:0] = [str(PACKAGE / "checks"), str(Path(__file__).resolve().parent)]

from check_r1_l3_offline import ConsoleFixture, DummyStore, DUMMY, SOURCE as BEACON, evidence
from r1_l2_live_launcher import fixture_from
import r1_l2_entry as entry


WIRE = "c7212678f76d67009aeb0044211b35764bdfd7cf46afc05a13865314177164ef"
QUESTION = "What is Acme cancellation fee?"
ANSWER = "The document does not specify a cancellation fee."
SOURCE = entry.SOURCE
CASES = {
    "approve": "completed",
    "invented-fee": "response_invalid",
    "contradictory-abstention": "response_invalid",
    "beacon-citation": "response_invalid",
    "mixed-citation": "response_invalid",
    "missing-citation": "response_invalid",
    "deny": "operator_denied",
    "expiry": "approval_expired",
    "prior-code": "operator_denied",
    "missing": "memory_empty",
    "forbidden": "memory_denied",
}


class AbstentionGate(entry.L2Gate):
    wire_sha256 = WIRE

    def prepare_body(self, raw):
        if [record["id"] for record in self.memory.records] != [SOURCE]:
            self.memory.require(raw)
            raise entry.GateError(403, "l4_context_mismatch")
        body = entry.trial._TrialGate.prepare_body(self, raw)
        if len(body) != 1504 or hashlib.sha256(body).hexdigest() != WIRE:
            raise entry.GateError(403, "l4_wire_mismatch")
        return body

    def validate_response(self, raw):
        super().validate_response(raw)
        answer = entry.strict_json(self.answer_text.encode())
        if not answer["abstained"] or self.source_ids != [SOURCE] or answer["answer"].strip() != ANSWER:
            self.answer_text, self.usage, self.source_ids = None, None, []
            raise entry.GateError(502, "response_invalid")


def run_case(case, fixture, tls, certs, wire, direct, records, old_code, *, live_launcher=None):
    root, memory = OUT / case, OUT / (case + "-memory")
    root.mkdir()
    shutil.copytree(SNAPSHOT, memory)
    db = memory / "business.sqlite3"
    if case == "missing":
        with closing(sqlite3.connect(db)) as connection, connection:
            for table in ("memory_records", "memory_records_fts"):
                assert connection.execute(f"DELETE FROM {table} WHERE record_id=?", (SOURCE,)).rowcount == 1
    before = evidence.business(db)
    assert BEACON in {row[0] for row in before["memory_records"]}
    campaign = entry.trial.TrialCampaign.initialize(root / "campaign.sqlite3")
    bound = entry.binding(root, campaign.campaign_id, direct[0],
                          {"path": str(memory), "files": entry.memory_hashes(memory)}, direct[1],
                          case="L4", wire=WIRE)
    receipts = []
    console = ConsoleFixture(case, old_code)
    secret = DummyStore()
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.load_verify_locations(cafile=str(certs / "ca.pem"))
    approval = root / "l4-approval.json"
    response = {
        "answer": {"invented-fee": "The fee is $25.", "contradictory-abstention":
                   "No cancellation fee applies."}.get(case, ANSWER),
        "source_ids": {"beacon-citation": [BEACON], "mixed-citation": [SOURCE, BEACON],
                       "missing-citation": []}.get(case, [SOURCE]),
        "abstained": case != "invented-fee",
    }

    class Receiver(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            pass

        def do_POST(self):
            self.connection.settimeout(2)
            length = int(self.headers["Content-Length"])
            raw = self.rfile.read(length) if length == len(wire) else b""
            valid = (raw == wire and self.path == "/v1/chat/completions"
                     and self.headers.get("Host") == entry.trial.HOST
                     and self.headers.get("Authorization") == "Bearer " + DUMMY)
            receipts.append({"valid": valid, "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)})
            body = entry.encoded({"model": entry.PROVIDER_MODEL, "id": "chatcmpl-l4-offline",
                "usage": {"prompt_tokens": 326, "completion_tokens": 80, "total_tokens": 406},
                "choices": [{"finish_reason": "stop", "message": {"role": "assistant",
                                                                 "content": json.dumps(response)}}]})
            self.send_response(200 if valid else 400)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    def authority():
        assert not approval.exists()
        return b"l4-offline-fixture-only"

    connected = []

    class ExpiringConnection(entry.trial._ProviderConnection):
        def connect(self):
            super().connect()
            self.remaining()
            connected.append(True)

    try:
        with ExitStack() as stack:
            receiver = entry.serve(stack, tls.secure_server(ThreadingHTTPServer(("127.0.0.1", 0), Receiver), certs))
            if case == "post-connect-expiry":
                clock = entry.ApprovalWindow.clock

                def expiry_clock(window):
                    now = clock(window)
                    return window.deadline if connected else now

                stack.enter_context(patch.object(entry.ApprovalWindow, "clock", expiry_clock))

            def transport(deadline):
                kind = ExpiringConnection if case == "post-connect-expiry" else entry.trial._ProviderConnection
                return kind(context, 30, deadline=deadline,
                    resolve=lambda _: "127.0.0.1", port=receiver.server_port)

            if live_launcher is None:
                report, persisted = entry.run(root, memory, bound, PACKAGE, fixture, secret, verified=direct,
                    trial_profile=("L4", QUESTION, "R1_ACME", SOURCE, AbstentionGate),
                    rehearsal_authority=authority, connection=transport,
                    review_stream=console, output=console, allow_recall=case != "forbidden")
            else:
                def verify(_path, _pin, state, *, package, allow_consumed, live_capable):
                    assert state == root and package == PACKAGE and not live_capable
                    live_launcher.launcher.verify_campaign(state, campaign.campaign_id,
                        allow_consumed=allow_consumed, case="L4")
                    return bound

                rehearsal = SimpleNamespace(verify=verify, authority=authority, connection=transport,
                    secret=secret, review_options={"review_stream": console, "output": console,
                                                  "allow_recall": case != "forbidden"})
                flags = ["--binding", str(root / "unused.json"), "--binding-sha256", "0" * 64,
                         "--campaign", str(root)]
                if console.interactive:
                    assert sys.stdin.isatty() and sys.stdout.isatty()
                    print("OFFLINE L4. Enter only the displayed approval code.", flush=True)
                status = live_launcher.main(["run", *flags], package=PACKAGE, rehearsal=rehearsal)
                assert status == (0 if case != "post-connect-expiry" and CASES[case] in {
                    "completed", "operator_denied", "approval_expired"} else 2)
                report = evidence.read(root / "run/report.json")
                persisted = True
                assert live_launcher.main(["run", *flags], package=PACKAGE, rehearsal=rehearsal) == 2
                for _ in range(2):
                    assert live_launcher.main(["cleanup", *flags], package=PACKAGE, rehearsal=rehearsal) == 0
                assert not secret.present
    finally:
        console.done.set()
        secret.delete(entry.trial.TRIAL_REF)
    assert persisted and report == evidence.read(root / "run/report.json")
    assert not secret.contains(entry.trial.TRIAL_REF) and not approval.exists() and not list(root.rglob("*.secret"))
    reason = CASES[case]
    attempts = int(reason in {"completed", "response_invalid"})
    result = report["result"]
    assert report["case"] == "L4" and report["rehearsal"] and report["campaign"] == bound["campaign"]
    assert result["reason"] == reason and not result["audit_unresolved"], result
    dispatches = int(case == "post-connect-expiry") or attempts
    assert report["http_attempts"] == len(receipts) == attempts and result["dispatches"] == dispatches
    assert report["provider_response_observed"] is bool(attempts)
    assert receipts == ([{"valid": True, "sha256": WIRE, "bytes": 1504}] if attempts else [])
    assert report["child_exit"] == 0 and report["child_stop"] == "natural" and report["listeners_closed"]
    for port in (*report["ports"], receiver.server_port):
        evidence.assert_closed(port)
    events = evidence.events(root / "run/audit.jsonl")
    terminal, = [item["metadata"] for item in events if item["event_type"] == "pilot.terminal_outcome"]
    assert terminal["campaign"] == bound["campaign"] and terminal["terminal_reason"] == reason
    assert terminal["http_attempts"] == str(attempts) and terminal["dispatches"] == str(dispatches)
    assert evidence.read(root / "l4-attempt.json") == bound
    assert evidence.ledger(campaign.path) == ([(terminal["turn"], WIRE)] if dispatches else [])
    if case in {"missing", "forbidden"}:
        assert not console.getvalue()
    else:
        preview, _, _ = console.getvalue().rsplit("\n", 2)
        shown = json.loads(preview)
        assert shown["sha256"] == WIRE and shown["destination"] == entry.trial.PROPOSED_ENDPOINT
        assert entry.encoded(shown["payload"]) == wire and terminal["body_sha256"] == WIRE
    if dispatches:
        decision, = [item for item in events if item["event_type"] == "pilot.operator_decision"]
        assert decision["decision"] == "allow" and decision["metadata"]["turn"] == terminal["turn"]
    if case == "post-connect-expiry":
        assert connected == [True] and result["outcome"] == "uncertain"
    if case == "prior-code":
        assert old_code and console.code != old_code
    if case in {"approve", "console-fresh"}:
        assert json.loads(result["answer"]) == response and result["delivery_committed"]
        source, = result["sources"]
        assert source["id"] == SOURCE and source["source_hash"] == records[SOURCE]["source_hash"]
        assert source["source_path"] == "acme.txt"
    else:
        assert result["answer"] is None and not result["sources"] and not result["delivery_committed"]
    assert evidence.business(db) == before and entry.memory_hashes(memory) == bound["snapshot"]["files"]
    print(case, "PASS", flush=True)
    summary = {"reason": reason, "attempts": attempts, "receipts": receipts, "turn": terminal["turn"],
               "delivered": result["delivery_committed"]}
    evidence.write(root / "checks.json", summary)
    return summary, console.code


def main(*, live_launcher=None, console_only=False):
    assert __debug__ and Path(sys.executable).resolve() == PYTHON
    assert Path(entry.__file__).parent == PACKAGE / "checks"
    evidence.install_guard(PACKAGE / "checks/accept_maya_r1_offline.py", python=PYTHON)
    descriptor = BASE / STEM / "binding.json"
    assert entry.digest(descriptor) == "01ee24ae5fa7e9a4d3c815f14afdf3afeb4fbc2f546ce6a91f37a3e87f331c40"
    binding = evidence.read(descriptor)
    archive = Path(binding["archive"])
    artifact, l1 = entry.verified_inputs(PACKAGE, archive, binding["archive_sha256"],
                                       binding["manifest_sha256"], evidence.SPENT[1])
    assert entry.memory_hashes(SNAPSHOT) == binding["scope"]["snapshot"]["files"]
    saved = BASE / "r1-trial-offline-20261212-verification1/evidence/abstain/wire.json"
    payload = evidence.read(saved)
    wire = entry.encoded(payload)
    assert len(wire) == 1504 and hashlib.sha256(wire).hexdigest() == WIRE
    records = evidence.read(SNAPSHOT / "records.json")
    memory_line, = [line for line in payload["messages"][1]["content"].splitlines()
                    if line.startswith('{"notice":')]
    assert json.loads(memory_line)["records"] == [records[SOURCE]]
    state = BASE / (STEM + "-state")
    spent = (*evidence.SPENT, Path(binding["scope"]["l2_state"]), state)
    l1_home = Path(evidence.read(evidence.SPENT[1] / "l1-attempt.json")["profile_root"])
    archives = [archive, *(BASE / f"r1-l1-live-candidate-{n}/Maya-R1-L1-Live-Candidate-{n}.zip" for n in (2, 3)),
                BASE / "r1-l2-live-candidate-2/Maya-R1-L2-Live-Candidate-2.zip"]

    def inventory():
        return ({p: evidence.inventory(p) for p in (*spent, l1_home, SNAPSHOT, PACKAGE)},
                {p: evidence.sha(p) for p in archives})

    before = inventory()
    fixture = fixture_from(PACKAGE)
    spec = importlib.util.spec_from_file_location("l4_tls", PACKAGE / "checks/r1_tls_fixture.py")
    tls = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tls)
    OUT.mkdir()
    results, old_code = {}, None
    try:
        certs = tls.certificates(OUT / "tls", dns_name=entry.trial.HOST)
        prior = {"campaign": binding["scope"]["campaign"], "attempts": 3, "reserved_microusd": 60000}
        if live_launcher is not None:
            prior = live_launcher.verify_l3_debit(state,
                live_launcher.beacon.verify_l2_debit(spent[2], l1))
            from check_r1_l4_live import check_boundaries
            if not console_only:
                check_boundaries(live_launcher, OUT, state, prior, artifact, l1)
            CASES.update({"post-connect-expiry": "approval_expired", "console-fresh": "completed"})
        direct = artifact, prior
        selected = ("console-fresh",) if console_only else (c for c in CASES if c != "console-fresh")
        for case in selected:
            results[case], code = run_case(case, fixture, tls, certs, wire, direct, records, old_code,
                                           live_launcher=live_launcher)
            if case == "approve":
                old_code = code
    finally:
        unchanged = inventory() == before
        evidence.write(OUT / "preservation.json", {"spent_campaigns_and_artifacts_unchanged": unchanged})
        assert unchanged
    evidence.write(OUT / "verification.json", {"cases": results, "wire_sha256": WIRE, "source": SOURCE,
        "provider_calls": 0, "activation_written": False, "keys_created": 0})


if __name__ == "__main__":
    main()
