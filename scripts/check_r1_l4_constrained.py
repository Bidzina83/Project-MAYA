"""Qualify the scoped handoff with the frozen Hermes installation and TLS loopback."""
from contextlib import ExitStack, closing, redirect_stdout
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import io
import json
from pathlib import Path
import shutil
import sqlite3
import ssl
import subprocess
import sys
from types import SimpleNamespace
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".codex-build"
STEM = "maya-r1-l4-live-candidate-2"
FROZEN = BASE / (STEM + "-checks/extracted/Maya-R1-L4-Live-Candidate-2")
OUT = BASE / "r1-l4-constrained-correction"
OVERLAY = ("pilot_model_gate.py", "r1_offline.py", "pilot_entry.py")


def unsupported_snapshot(root, memory):
    from project_maya.governance import PolicyAuthorizationGateway, PolicyRule
    from project_maya.memory.business import BusinessMemoryService
    from project_maya.memory.retriever import GovernedMemoryRetriever, MemoryRetriever
    from project_maya.memory.sqlite_vector import LocalSQLiteVectorRetriever
    from project_maya.pilot_business_memory import FIELDS
    from project_maya.pilot_entry import write_json
    from project_maya.pilot_model_gate import DurablePilotAudit

    documents = root / "documents"
    documents.mkdir()
    document = documents / "acme.txt"
    document.write_text("R1_ACME Acme PO1042: payment within 30 days of invoice.", encoding="ascii")
    memory.mkdir()
    db = memory / "business.sqlite3"
    actor = "synthetic-importer"
    gateway = PolicyAuthorizationGateway(tuple(PolicyRule(capability, actor_id=actor)
                                               for capability in ("memory.ingest", "memory.write")))
    with closing(LocalSQLiteVectorRetriever(db)) as store, closing(DurablePilotAudit(root / "import.jsonl")) as audit:
        governed = GovernedMemoryRetriever(MemoryRetriever(store), gateway, actor_id=actor, audit_sink=audit)
        assert BusinessMemoryService(store, governed).ingest_document(document, documents)["chunks"] == 1
        record, = store.documents()
    with closing(sqlite3.connect(db)) as conn:
        assert conn.execute("PRAGMA journal_mode=DELETE").fetchone() == ("delete",)
    write_json(memory / "records.json", {record["id"]: {key: record[key] for key in FIELDS}})
    return record["id"]


def suite(package, out, *, launcher_check=False, extracted_bound=None):
    scripts, checks = str(ROOT / "scripts"), str(package / "checks")
    sys.path[:0] = [checks, scripts] if extracted_bound else [scripts, checks]
    import r1_l4_constrained as profile
    import r1_l4_live_launcher as l4
    if launcher_check:
        import r1_l4_constrained_live_launcher as live
        if extracted_bound is None:
            from check_r1_l4_constrained_launch import qualify_binding
        assert all(Path(module.__file__).resolve().parent == (package / "checks" if extracted_bound else ROOT / "scripts")
                   for module in (l4, live, live.launcher, live.entry))
    from project_maya import pilot_entry, pilot_model_gate, r1_offline
    from check_r1_l4_offline import ConsoleFixture, DummyStore, DUMMY, evidence

    e = profile.entry
    python = package / "python/python.exe"
    assert Path(sys.executable).resolve() == python and __debug__
    assert e.publish_report is pilot_entry.publish_report
    for module in (pilot_model_gate, r1_offline, pilot_entry):
        path = Path(module.__file__)
        assert path.is_relative_to(package / "python") and path.read_bytes() == (
            ROOT / "src/project_maya" / path.name).read_bytes()
    evidence.install_guard(package / "checks/accept_maya_r1_offline.py", python=python)
    snapshot = BASE / (STEM + "-memory")
    binding = evidence.read(BASE / STEM / "binding.json")
    assert e.memory_hashes(snapshot) == binding["scope"]["snapshot"]["files"]
    records = evidence.read(snapshot / "records.json")
    assert records[profile.SOURCE]["content"] == profile.CONTENT
    fixture = l4.launcher.fixture_from(package)
    spec = importlib.util.spec_from_file_location("l4_constrained_tls", package / "checks/r1_tls_fixture.py")
    tls = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tls)
    certs = tls.certificates(out / "tls", dns_name=e.trial.HOST)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.load_verify_locations(cafile=str(certs / "ca.pem"))
    historic = BASE / "r1-trial-offline-20261212-verification1/evidence"
    base = evidence.read(historic / "abstain/wire.json")
    base["messages"][0]["content"] = profile.INSTRUCTION.decode()
    constrained_wire = e.encoded(base)
    assert profile.INSTRUCTION_SHA == hashlib.sha256(profile.INSTRUCTION).hexdigest()
    assert len(constrained_wire) == profile.WIRE_BYTES and hashlib.sha256(constrained_wire).hexdigest() == profile.WIRE
    assert b"Beacon" not in constrained_wire
    payment_wire = e.encoded(evidence.read(historic / "payment/wire.json"))
    assert hashlib.sha256(payment_wire).hexdigest() == e.WIRE
    evidence.write(out / "wire.json", base)
    outcome = {"outcome": "not_specified", "source_ids": [profile.SOURCE]}
    for invalid in ({**outcome, "amount": 0}, {**outcome, "outcome": "waived"},
                    {**outcome, "source_ids": []}, {**outcome, "source_ids": [profile.SOURCE, "wrong"]},
                    {"answer": profile.ANSWER}, None):
        try:
            gate = object.__new__(profile.ConstrainedGate)
            gate.validate_answer_content(invalid)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid outcome accepted")
    prior = {"campaign": binding["scope"]["campaign"], "attempts": 5, "reserved_microusd": 100000}
    if extracted_bound:
        prior = extracted_bound["prior"]
    elif launcher_check:
        prior = qualify_binding(out, binding, evidence, snapshot)
    artifact = {"manifest_sha256": e.digest(package / "manifest.json")}
    cases = {
        "approve": "completed", "malformed": "response_invalid", "missing-signal": "response_invalid",
        "wrong-citation": "response_invalid", "lost-proof": "l4_source_proof_failed",
        "cancel-before-delivery": "cancelled_after_dispatch", "missing": "memory_empty",
        "forbidden": "memory_denied", "deny": "operator_denied", "prior-code": "operator_denied",
        "post-connect-expiry": "approval_expired", "profile-changed": "scope_changed",
        "wire-changed": "wire_changed", "unsupported-source": "l4_source_proof_failed",
        "ordinary-payment": "completed", "report-fault": "completed", "audit-fault": "terminal_audit_failed",
    }
    results, old_code = {}, None
    for case, expected in cases.items():
        if launcher_check and case not in {"approve", "prior-code", "lost-proof", "wrong-citation",
                                           "post-connect-expiry", "wire-changed", "report-fault", "ordinary-payment"}:
            continue
        root, memory = out / case, out / (case + "-memory")
        root.mkdir()
        source_id = profile.SOURCE
        if case == "unsupported-source":
            source_id = unsupported_snapshot(root, memory)
            assert source_id != profile.SOURCE
        else:
            shutil.copytree(snapshot, memory)
        db = memory / "business.sqlite3"
        if case == "missing":
            with closing(sqlite3.connect(db)) as conn, conn:
                for table in ("memory_records", "memory_records_fts"):
                    assert conn.execute(f"DELETE FROM {table} WHERE record_id=?", (profile.SOURCE,)).rowcount == 1
        campaign = e.trial.TrialCampaign.initialize(root / "campaign.sqlite3")
        ordinary = case == "ordinary-payment"
        through_launcher = launcher_check and not ordinary
        trial_case = live.CASE if through_launcher else "L4"
        wire, pin = (payment_wire, e.WIRE) if ordinary else (constrained_wire, profile.WIRE)
        bound = e.binding(root, campaign.campaign_id, artifact, {"path": str(memory),
            "files": e.memory_hashes(memory)}, prior, case=trial_case, wire=pin)
        console = ConsoleFixture(case, old_code)
        secret = DummyStore()
        receipts, sent, upstream, gates, connected = [], [], [], [], []
        response = ({"answer": "Payment is due within 30 days of invoice.", "abstained": False,
                     "source_ids": [profile.SOURCE]} if ordinary else outcome)
        text = json.dumps(response)
        if case == "malformed":
            text = '{"outcome":'
        elif case == "missing-signal":
            text = "{}"
        elif case == "wrong-citation":
            text = json.dumps({**outcome, "source_ids": ["wrong"]})

        class Receiver(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass

            def do_POST(self):
                self.connection.settimeout(2)
                size = int(self.headers["Content-Length"])
                assert size == len(wire) and self.rfile.read(size) == wire
                assert self.path == "/v1/chat/completions" and self.headers["Authorization"] == "Bearer " + DUMMY
                receipts.append(pin)
                body = e.encoded({"model": e.PROVIDER_MODEL, "id": "chatcmpl-constrained-fixture",
                    "usage": {"prompt_tokens": 326, "completion_tokens": 69, "total_tokens": 395},
                    "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": text}}]})
                upstream.append(body)
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        def model_server(gate):
            gates.append(gate)
            server = pilot_model_gate.build_pilot_server(gate)
            handler = server.RequestHandlerClass

            class Observed(handler):
                def reply(self, status, body):
                    if status == 200 and self.path == "/v1/chat/completions":
                        sent.append(body)
                    super().reply(status, body)

            server.RequestHandlerClass = Observed
            return server

        base_gate = (e.L2Gate if ordinary else
                     live.TRIAL_PROFILE[-1] if through_launcher else profile.ConstrainedGate)

        class Gate(base_gate):
            def event(self, kind, state, **extra):
                super().event(kind, state, **extra)
                if kind == "response_delivery" and case == "lost-proof":
                    self.memory.records = []
                if kind == "response_delivery" and case == "cancel-before-delivery":
                    self.cancel_requested.set()
                if kind == "operator_decision" and case == "profile-changed":
                    self.instruction_sha256 = "0" * 64
                if kind == "operator_decision" and case == "wire-changed":
                    assert self._scope() == self._bound_scope and self.prepared_wire == wire
                    self.prepared_wire += b" "

        class Connection(e.trial._ProviderConnection):
            def connect(self):
                super().connect()
                connected.append(True)

        with ExitStack() as stack, io.StringIO() as stream, redirect_stdout(stream):
            receiver = e.serve(stack, tls.secure_server(ThreadingHTTPServer(("127.0.0.1", 0), Receiver), certs))
            def transport(deadline):
                return Connection(context, 30, deadline=deadline, resolve=lambda _: "127.0.0.1",
                                  port=receiver.server_port)
            def authority():
                assert not (root / f"{trial_case.lower()}-approval.json").exists()
                return b"l4-constrained-loopback"
            stack.enter_context(patch.object(e, "build_pilot_server", model_server))
            if case == "post-connect-expiry":
                clock = e.ApprovalWindow.clock
                def expiry_clock(window):
                    now = clock(window)
                    return window.deadline if connected else now
                stack.enter_context(patch.object(e.ApprovalWindow, "clock", expiry_clock))
            if case == "report-fault":
                stack.enter_context(patch.object(pilot_entry, "write_json", side_effect=OSError("report_fault")))
            if case == "audit-fault":
                original_write = e.DurablePilotAudit.write
                def audit_write(self, record):
                    if record.event_type == "pilot.terminal_outcome":
                        raise OSError("audit_fault")
                    return original_write(self, record)
                stack.enter_context(patch.object(e.DurablePilotAudit, "write", audit_write))
            try:
                if through_launcher:
                    def verify(*_args, **_kwargs):
                        return bound

                    def observed_run(*args, **kwargs):
                        result_pair = original_run(*args, **kwargs)
                        observed.append(result_pair)
                        return result_pair

                    observed, original_run = [], e.run
                    rehearsal = SimpleNamespace(verify=verify, authority=authority, connection=transport,
                        secret=secret, review_options={"review_stream": console, "output": console})
                    args = ["--binding", str(out / "source-rehearsal.json"), "--binding-sha256", "0" * 64,
                            "--campaign", str(root)]
                    with patch.object(live, "TRIAL_PROFILE", (*live.TRIAL_PROFILE[:-1], Gate)), patch.object(
                            e, "run", observed_run), patch.object(live.launcher, "fixture_from", return_value=fixture):
                        status = live.main(["run", *args], package=package, rehearsal=rehearsal)
                        (report, persisted), = observed
                        assert status == (0 if case in {"approve", "prior-code"} else 2)
                        assert live.main(["run", *args], package=package, rehearsal=rehearsal) == 2
                        assert len(observed) == 1
                    with redirect_stdout(io.StringIO()):
                        assert live.main(["cleanup", *args], package=package, rehearsal=rehearsal) == 0
                else:
                    report, persisted = e.run(root, memory, bound, package, fixture, secret, verified=(artifact, prior),
                        trial_profile=("L4", e.QUESTION if ordinary else profile.QUESTION, "R1_ACME", source_id, Gate),
                        rehearsal_authority=authority, connection=transport, review_stream=console, output=console,
                        allow_recall=case != "forbidden")
            finally:
                console.done.set()
                if not through_launcher:
                    secret.delete(e.trial.TRIAL_REF)
            stdout = json.loads(stream.getvalue())
        result = report["result"]
        assert result["reason"] == expected, (case, result)
        assert persisted == (case != "report-fault")
        sends = int(case not in {"missing", "forbidden", "deny", "prior-code", "post-connect-expiry",
                                "profile-changed", "wire-changed", "unsupported-source"})
        assert report["http_attempts"] == len(receipts) == sends
        delivered = case in {"approve", "ordinary-payment", "report-fault", "audit-fault"}
        assert len(sent) == int(delivered) and result["delivery_committed"] is delivered
        if delivered:
            if ordinary:
                assert sent == upstream and json.loads(result["answer"]) == response
            else:
                local = json.loads(sent[0])["choices"][0]["message"]["content"]
                assert json.loads(local) == {"answer": profile.ANSWER, "abstained": True, "source_ids": [profile.SOURCE]}
                assert b"not_specified" not in sent[0]
                if case != "audit-fault":
                    assert result["answer"] == local
        else:
            assert result["answer"] is None and result["sources"] == []
        if case == "report-fault":
            assert not stdout["report_persisted"] and stdout["http_attempts"] == 1 and stdout["delivery_committed"]
        else:
            assert stdout == evidence.read(root / "run/report.json")
        rejection = result.get("response_rejection")
        if case in {"malformed", "missing-signal", "wrong-citation"}:
            rules = {"malformed": [], "missing-signal": ["outcome_schema", "outcome_code", "citation_list"],
                     "wrong-citation": ["citation_list"]}[case]
            assert rejection == {"stage": "l4_constrained" if rules else "shared_validation",
                "failed_rules": rules, "validated_usage": {
                    "prompt_tokens": 326, "completion_tokens": 69, "total_tokens": 395} if rules else None}
        else:
            assert rejection is None
        if not ordinary:
            validated = sends and case != "malformed"
            handoff = {"upstream_response_sha256": hashlib.sha256(upstream[0]).hexdigest()
                       if validated and rejection is None else None,
                       "local_response_sha256": hashlib.sha256(sent[0]).hexdigest() if delivered else None,
                       "provider_response_observed": bool(sends),
                       "validated_usage": {"prompt_tokens": 326, "completion_tokens": 69,
                                           "total_tokens": 395} if validated else None}
            assert result["response_handoff"] == handoff
            if case == "report-fault":
                assert stdout["response_handoff"] == handoff and stdout["answer"] is None
        else:
            assert "response_handoff" not in result
        dispatches = sends or int(case == "post-connect-expiry")
        assert result["dispatches"] == dispatches
        assert evidence.ledger(campaign.path) == ([(gates[0].turn, pin)] if dispatches else [])
        audit = evidence.events(root / "run/audit.jsonl")
        terminal = [item["metadata"] for item in audit if item["event_type"] == "pilot.terminal_outcome"]
        if case == "audit-fault":
            assert not terminal and result["audit_unresolved"]
        else:
            t, = terminal
            assert t["body_sha256"] == (pin if console.getvalue() else "")
            if delivered and not ordinary:
                assert t["local_response_sha256"] == hashlib.sha256(sent[0]).hexdigest()
                assert t["response_sha256"] == hashlib.sha256(upstream[0]).hexdigest()
        if console.getvalue():
            shown = json.loads(console.getvalue().rsplit("\n", 2)[0])
            assert shown["sha256"] == pin and e.encoded(shown["payload"]) == wire
        if case == "unsupported-source":
            assert result["memory_status"] == "ready" and not console.getvalue()
            assert all(item["event_type"] != "pilot.operator_decision" for item in audit)
        if case == "approve":
            old_code = console.code
        assert report["child_exit"] == 0 and report["listeners_closed"]
        for port in (*report["ports"], receiver.server_port):
            evidence.assert_closed(port)
        assert e.memory_hashes(memory) == bound["snapshot"]["files"] and not secret.present
        results[case] = {"reason": expected, "attempts": sends, "delivered": delivered}
        evidence.write(root / "checks.json", results[case])
        print(case, "PASS", flush=True)
    evidence.write(out / "verification.json", {"cases": results, "fixture_schema_rejections": 6,
        "profile": profile.PROFILE, "wire_bytes": profile.WIRE_BYTES, "wire_sha256": profile.WIRE,
        "instruction_sha256": profile.INSTRUCTION_SHA, "provider_calls": 0, "activation_written": False,
        "keys_created": 0, "launcher_rehearsal": launcher_check, "build_created": False})


def main(*, launcher_check=False):
    assert __debug__ and Path(sys.executable).resolve() == FROZEN / "python/python.exe"
    sys.path.insert(0, str(ROOT / "scripts"))
    from check_r1_l2_restart import inventory, write, SPENT

    roots = (*SPENT, FROZEN, BASE / STEM, BASE / "maya-r1-l4-live-candidate-1", BASE / (STEM + "-memory"),
             *(BASE / (stem + "-state") for stem in ("r1-l2-live-candidate-2", "r1-l3-live-candidate-1",
                                                     "maya-r1-l4-live-candidate-1", STEM)))
    before = {p: inventory(p) for p in roots}
    output = BASE / "r1-l4-constrained-launch-correction" if launcher_check else OUT
    output.mkdir()
    try:
        package = output / "offline-extraction"
        shutil.copytree(FROZEN, package)
        for name in OVERLAY:
            shutil.copyfile(ROOT / "src/project_maya" / name, package / "python/Lib/site-packages/project_maya" / name)
        result = subprocess.run([str(package / "python/python.exe"), "-I", "-B", str(Path(__file__).resolve()),
                                 str(package), str(output), *(["--launcher"] if launcher_check else [])],
                                timeout=900, capture_output=True)
        (output / "runner.stdout.txt").write_bytes(result.stdout)
        (output / "runner.stderr.txt").write_bytes(result.stderr)
        print(result.stdout.decode(), end="", flush=True)
        assert result.returncode == 0, result.stderr.decode(errors="replace")
    finally:
        unchanged = before == {p: inventory(p) for p in roots}
        write(output / "preservation.json", {"spent_campaigns_and_artifacts_unchanged": unchanged})
        assert unchanged


if __name__ == "__main__":
    if len(sys.argv) >= 3:
        suite(Path(sys.argv[1]), Path(sys.argv[2]), launcher_check=sys.argv[3:] == ["--launcher"])
    else:
        main(launcher_check=sys.argv[1:] == ["--launcher"])
