"""Run the frozen native synthetic matrix with the trial gate over local TLS."""
import argparse
from contextlib import redirect_stdout
import hashlib
import importlib.metadata
import importlib.util
import io
import json
import ssl
from pathlib import Path
import sys
from unittest.mock import patch

def load_fixture(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


fixture = load_fixture("accept_maya_r1_offline")
tls = load_fixture("r1_tls_fixture")
from project_maya import r1_provider_trial as trial
from project_maya.pilot_entry import publish_report


def publish_trial_report(output, report):
    return publish_report({**report, "schema": "maya.r1.trial.offline.report.v1",
        "report_path": str(output / report["case"] / "report.json"),
        "receipts_joined": len(report["receipts"]) == report["result"]["dispatches"]
        and all(r["wire_verified"] for r in report["receipts"])})


def installed_probes():
    from types import SimpleNamespace
    from project_maya.pilot_model_gate import GateError
    assert trial.LIVE_TRIAL_ENABLED is False
    for action in (
        lambda: trial.open_trial_gate(campaign=None, secret_root=None),
        lambda: trial.open_trial_gate(campaign=None, secret_root=None, selected=True),
        lambda: trial.provision_trial_key(None),
        lambda: trial._TrialGate.open_upstream_connection(None, deadline=0),
    ):
        try:
            action()
        except GateError as error:
            assert error.code in {"provider_trial_disabled", "provider_trial_not_selected"}
        else:
            raise AssertionError("trial_entry_not_disabled")
    for field in ("answer", "response_id"):
        gate = trial._TrialGate.__new__(trial._TrialGate)
        gate._credential = fixture.DUMMY_KEY
        gate.memory = SimpleNamespace(records=[{"id": "source"}])
        gate.provider_response_id = ""
        escaped = r"\u006d" + fixture.DUMMY_KEY[1:]
        answer = json.dumps({"answer": "Payment due", "source_ids": ["source"], "abstained": False})
        if field == "answer":
            answer = answer.replace("Payment due", escaped)
        payload = json.dumps({"id": "chatcmpl-fixture", "model": fixture.PROVIDER_MODEL,
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
            "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": answer}}]})
        if field == "response_id":
            payload = payload.replace("chatcmpl-fixture", "chatcmpl-" + escaped)
        assert fixture.DUMMY_KEY not in payload
        try:
            gate.validate_response(payload.encode())
        except GateError as error:
            assert error.code == "response_invalid"
        else:
            raise AssertionError("reflected_credential_accepted")
        assert gate.answer_text is None and not gate.provider_response_id


def main(output, *, report_fault=False):
    sys.addaudithook(fixture.network_guard)
    installed = (fixture.ROOT / "manifest.json").is_file()
    if installed:
        if output.is_relative_to(fixture.ROOT):
            raise ValueError("output_must_be_outside_package")
        sys.path.remove(str(fixture.ROOT / "src"))
        fixture.FORK = Path(importlib.metadata.distribution("hermes-agent").locate_file(""))
        fixture.TOKENIZER_ROOT = fixture.ROOT / "r1-tokenizer"
        maya_origin = Path(trial.__file__).resolve()
        if not maya_origin.is_relative_to(fixture.ROOT / "python"):
            raise ValueError("trial_import_not_packaged")
        installed_probes()
    elif not output.is_relative_to(fixture.ROOT / ".codex-build"):
        raise ValueError("use a new workspace build directory")
    output.mkdir(parents=True, exist_ok=False)
    if installed:
        fixture.write(output / "installed-probes.json", {
            "live_disabled": True, "key_provisioning_disabled": True,
            "escaped_credential_refusals": 2, "trial_origin": str(maya_origin)})
    runtime_root = maya_origin.parent if installed else fixture.ROOT / "src/project_maya"
    tracked = [Path(__file__), Path(tls.__file__), Path(fixture.__file__),
        *sorted(runtime_root.rglob("*.py")),
        runtime_root / "r1_system_instruction.txt",
        fixture.TOKENIZER_ROOT / "manifest.json"]
    def inventory():
        return {p.relative_to(fixture.ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in tracked}
    frozen = inventory()
    cases = ("payment",) if report_fault else fixture.BASELINE_CASES
    fixture.write(output / "freeze.json", {"inputs": frozen, "cases": cases,
        "report_fault": report_fault,
        "python": sys.version, "external_enabled": False})
    certs = tls.certificates(output / "tls", dns_name=trial.HOST)
    original_serve = fixture.serve

    def serve(stack, server):
        if server.RequestHandlerClass.__name__ == "Receiver":
            tls.secure_server(server, certs)
        return original_serve(stack, server)

    class FixtureGate(trial._TrialGate):
        def __init__(self, *args, upstream_port, upstream_seconds, secret_store, **kwargs):
            self.fixture_port = upstream_port
            secret_store.write(trial.TRIAL_REF, fixture.DUMMY_KEY)
            super().__init__(*args, secret_store=secret_store, **kwargs)

        def open_upstream_connection(self, *, deadline):
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            context.load_verify_locations(cafile=str(certs / "ca.pem"))
            return trial._ProviderConnection(context, self.upstream_seconds,
                deadline=deadline, resolve=lambda _: "127.0.0.1", port=self.fixture_port)

        def close(self):
            try:
                super().close()
            finally:
                self.secret_store.delete(trial.TRIAL_REF)

    fixture.serve, fixture.R1OfflineGate = serve, FixtureGate
    audit = fixture.DurablePilotAudit(output / "import-audit.jsonl")
    try:
        records = fixture.seed(output, audit)
    finally:
        audit.close()
    campaign = trial.TrialCampaign.initialize(output / "campaign.sqlite3")
    reports = []
    for case in cases:
        report = fixture.run_case(output, case, trial.TrialCampaign(campaign.path, campaign.campaign_id),
            records, persist_report=False)
        assert report["passed"] and report["listeners_closed"] and report["live_calls"] == 0
        if report_fault:
            stdout = io.StringIO()
            with patch("project_maya.pilot_entry.write_json", side_effect=OSError("private fixture error")), redirect_stdout(stdout):
                assert not publish_trial_report(output, report)
            fallback = json.loads(stdout.getvalue())
            assert fallback["outcome"] == "report_write_failed" and not fallback["report_persisted"]
            assert fallback["dispatches"] == fallback["receiver_receipts"] == 1
            assert fallback["delivery_committed"] and fallback["answer"] is None
            assert fallback["turn_reason"] == "completed" and not fallback["audit_unresolved"]
            assert fallback["child_exit"] == 0 and fallback["listeners_closed"]
            assert "private fixture error" not in stdout.getvalue() and "native" not in fallback
            assert not (output / case / "report.json").exists()
            fixture.write(output / "report-failure.json", fallback)
            print(stdout.getvalue(), end="", flush=True)
            reports.append({"case": case, "report_failure_handled": True})
        elif not publish_trial_report(output, report):
            raise RuntimeError("trial_report_write_failed")
        else:
            reports.append(report)
        fixture.write(output / "results.json", reports)
        print(case, "PASS", flush=True)
    assert not list(output.rglob("*.secret"))
    assert inventory() == frozen
    fixture.write(output / "completed.json", {"cases": len(reports), "live_calls": 0})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--report-fault", action="store_true")
    args = parser.parse_args()
    main(args.output.resolve(), report_fault=args.report_fault)
