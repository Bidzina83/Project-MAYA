"""Exercise L4 rejection diagnostics without a launcher, sockets or credentials."""
from contextlib import redirect_stdout
import importlib.util
import io
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

import check_r1_l4_live as checks


def main(*, l4=None, publisher=None, out=None):
    l4, probe = l4 or checks.launcher, checks.probe
    e, evidence = l4.entry, probe.evidence
    assert __debug__ and Path(sys.executable).resolve() == probe.PYTHON

    def guard(event, _args):
        if event.startswith("socket.") or event in {"subprocess.Popen", "os.system", "os.startfile"}:
            raise AssertionError("diagnostic fixtures prohibit network and child processes")

    sys.addaudithook(guard)
    if publisher is None:
        source = Path(__file__).resolve().parents[1] / "src/project_maya/pilot_entry.py"
        spec = importlib.util.spec_from_file_location("project_maya._l4_report_source", source)
        publisher = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(publisher)
    out = out or probe.BASE / "r1-l4-diagnostics-checks"
    roots = (*evidence.SPENT, probe.BASE / "r1-l2-live-candidate-2-state",
             probe.BASE / "r1-l3-live-candidate-1-state", probe.BASE / ("maya-" + probe.STEM.replace("l3", "l4") + "-state"))

    def inventory():
        assert all(p.is_dir() for p in roots)
        return {p: evidence.inventory(p) for p in roots}

    before = inventory()
    out.mkdir()
    usage = {"prompt_tokens": 320, "completion_tokens": 75, "total_tokens": 395}
    approved_text = "The document does not specify a cancellation fee."
    private_text = "REJECTED_TEXT_CANARY"
    outcomes = {}
    try:
        wording = checks.check_wording(l4)
        for name, flag, sources, text, stage, rules in (
            ("flag", False, [l4.SOURCE], approved_text, "l4_abstention", ["abstention_flag"]),
            ("citations", True, [], approved_text, "l4_abstention", ["citation_list"]),
            ("wording", True, [l4.SOURCE], private_text, "l4_abstention", ["wording"]),
            ("overlap", False, [l4.SOURCE], private_text, "l4_abstention", ["abstention_flag", "wording"]),
            ("shared", True, ["UNKNOWN_CITATION_CANARY"], private_text, "shared_validation", []),
            ("report-write-fault", True, [l4.SOURCE], private_text, "l4_abstention", ["wording"]),
            ("terminal-audit-fault", True, [l4.SOURCE], private_text, "l4_abstention", ["wording"]),
        ):
            root = out / name
            root.mkdir()
            campaign = e.trial.TrialCampaign.initialize(root / "campaign.sqlite3")
            audit_path = root / "audit.jsonl"
            audit = e.DurablePilotAudit(audit_path)
            gate = l4.AbstentionGate(None, audit, None, campaign=campaign, secret_store=None,
                tokenizer=None, activation=None, snapshot_check=None, approval_window=None)
            gate.memory = SimpleNamespace(records=[{"id": l4.SOURCE}], status="ready", digest="", context="")
            gate.body_hash = l4.WIRE
            campaign.reserve(gate.turn, l4.WIRE)
            gate.dispatches, gate.http_attempts, gate.provider_response_observed = 1, 1, True
            answer = e.encoded({"answer": text, "source_ids": sources, "abstained": flag}).decode()
            body = e.encoded({"model": e.PROVIDER_MODEL, "id": "chatcmpl-diagnostics-fixture",
                "usage": {**usage, "unretained": "EXTRA_USAGE_CANARY"},
                "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": answer}}]})
            try:
                gate.validate_response(body)
            except e.GateError as error:
                assert error.code == "response_invalid"
                gate.state, gate.reason = "uncertain", error.code
            else:
                raise AssertionError("fixture must not validate")
            assert gate.answer_text is None and gate.usage is None and gate.source_ids == []
            expected = {"stage": stage, "failed_rules": rules, "validated_usage": usage if rules else None}
            try:
                if name == "terminal-audit-fault":
                    with patch.object(audit, "write", side_effect=OSError("offline_audit_fault")):
                        result = gate.finalize({})
                else:
                    result = gate.finalize({})
            finally:
                audit.close()
            assert result["response_rejection"] == expected
            assert result["dispatches"] == 1 and not result["delivery_committed"] and result["answer"] is None
            assert evidence.ledger(campaign.path) == [(gate.turn, l4.WIRE)]
            events = evidence.events(audit_path)
            if name == "terminal-audit-fault":
                assert not events and result["audit_unresolved"] and result["reason"] == "terminal_audit_failed"
            else:
                terminal, = events
                fields = terminal["metadata"]
                assert fields["response_rejection_stage"] == stage
                assert fields["response_rejection_rules"] == ",".join(rules)
                assert fields["http_attempts"] == fields["dispatches"] == "1"
                assert fields["provider_response_observed"] == "true" and fields["delivery_committed"] == "false"
                assert {k: fields.get("rejected_response_" + k) for k in usage} == {
                    k: str(v) if rules else None for k, v in usage.items()}
            report = {"report_path": str(root / "report.json"), "result": result, "http_attempts": 1,
                      "provider_response_observed": True, "receipts_joined": False, "receipts": [],
                      "child_exit": 0, "child_stop": "natural", "listeners_closed": True, "ports": []}
            with io.StringIO() as stdout, redirect_stdout(stdout):
                if name == "report-write-fault":
                    with patch.object(publisher, "write_json", side_effect=OSError("offline_report_fault")):
                        assert publisher.publish_report(report) is False
                else:
                    assert publisher.publish_report(report) is True
                raw = stdout.getvalue()
            assert not any(x in raw or x in audit_path.read_text(encoding="utf-8")
                           for x in (private_text, "UNKNOWN_CITATION_CANARY", "EXTRA_USAGE_CANARY"))
            emitted = e.strict_json(raw.encode())
            if name == "report-write-fault":
                assert emitted["response_rejection"] == expected and emitted["provider_response_observed"] is True
                assert emitted["http_attempts"] == emitted["dispatches"] == 1 and not emitted["delivery_committed"]
                assert emitted["answer"] is None and not emitted["report_persisted"]
                assert not (root / "report.json").exists()
                evidence.write(root / "fallback.json", emitted)
            else:
                assert emitted == report == evidence.read(root / "report.json")
            outcomes[name] = expected
            print(name, "PASS", flush=True)
    finally:
        unchanged = before == inventory()
        evidence.write(out / "preservation.json", {"spent_campaigns_unchanged": unchanged})
        assert unchanged
    evidence.write(out / "verification.json", {"cases": outcomes, "wording": wording,
        "provider_calls": 0, "keys_created": 0, "activation_written": False})


if __name__ == "__main__":
    main()
