"""Check the exact extracted L4 artifact with disposable loopback probes."""
from contextlib import nullcontext, redirect_stderr, redirect_stdout
import importlib.util
import io
from pathlib import Path
import sys
from unittest.mock import patch


def main(package, binding, pin, state, out):
    python = package / "python/python.exe"
    assert __debug__ and Path(sys.executable).resolve() == python
    sys.path[:0] = [str(package / "checks"), str(Path(__file__).resolve().parent)]
    import r1_l4_live_launcher as l4
    import check_r1_l4_live as checks
    import check_r1_l4_followup as followup
    import check_r1_l4_diagnostics as diagnostics
    from project_maya import pilot_entry
    probe, entry = checks.probe, l4.entry
    assert all(Path(module.__file__).parent == package / "checks"
               for module in (l4, entry, l4.beacon, l4.launcher))
    assert Path(l4.launcher.verify_binding.__code__.co_filename).parent == package / "checks"
    assert Path(entry.trial.__file__).is_relative_to(package / "python")
    assert Path(pilot_entry.__file__).is_relative_to(package / "python")
    assert entry.publish_report is pilot_entry.publish_report
    manifest = probe.evidence.read(package / "manifest.json")
    for module in (l4, l4.launcher, pilot_entry):
        path = Path(module.__file__)
        assert entry.digest(path) == manifest["files"][path.relative_to(package).as_posix()]
    probe.evidence.install_guard(package / "checks/accept_maya_r1_offline.py", python=python)
    flags = ["--binding", str(binding), "--binding-sha256", pin, "--campaign", str(state)]
    results = {}

    def invoke(label, args, reason=None):
        with io.StringIO() as stdout, io.StringIO() as stderr, redirect_stdout(stdout), redirect_stderr(stderr):
            status = l4.main(args, package=package)
            if reason:
                assert status == 2 and stderr.getvalue().strip() == "l2_refused:" + reason
            else:
                assert status == 0 and entry.strict_json(stdout.getvalue().encode()) == {
                    "binding_verified": True, "live_enabled": False}
        results[label] = reason or "passed"

    invoke("exact_binding", ["verify", *flags])
    invoke("wrong_pin", ["verify", "--binding", str(binding), "--binding-sha256", "0" * 64,
                         "--campaign", str(state)], "l2_binding_mismatch")
    for action in ("run", "provision"):
        invoke("default_" + action, [action, *flags], "l2_live_disabled")
        # No lock file should be written to the bound campaign during qualification.
        with patch.object(l4.launcher, "own_campaign", return_value=nullcontext()):
            invoke("absent_activation_" + action, [action, *flags, "--live"], "l2_activation_required")
    bound = l4.launcher.verify_binding(binding, pin, state, package=package, case="L4", wire=l4.WIRE,
                                       live_capable=True, verify_inputs=l4.verify_inputs)
    assert bound["prior"]["attempts"] == 4 and bound["prior"]["reserved_microusd"] == 80000
    assert {p.name for p in state.iterdir()} == {"campaign.sqlite3"}
    assert not probe.evidence.ledger(state / "campaign.sqlite3")

    probe.PACKAGE = package
    probe.PYTHON = python
    probe.SNAPSHOT = Path(bound["snapshot"]["path"])
    probe.OUT = out / "offline-probes"
    probe.OUT.mkdir()
    scope = probe.evidence.read(binding)["scope"]
    base = probe.evidence.read(probe.BASE / "maya-r1-l4-live-candidate-1/binding.json")
    l1 = {"campaign": bound["prior"]["l1_campaign"], "attempts": 1, "reserved_microusd": 20000,
          "ledger_sha256": bound["prior"]["l1_ledger_sha256"]}
    assert base["scope"]["state_root"] == scope["l4_spent_state"]
    binding_tests = followup.qualify(probe.OUT, l4, probe, bound["artifact"], l1, bound["prior"],
                                    base["scope"], Path(scope["l4_spent_state"]))
    wordings = checks.check_wording(l4)
    fixture = l4.launcher.fixture_from(package)
    spec = importlib.util.spec_from_file_location("l4_extracted_tls", package / "checks/r1_tls_fixture.py")
    tls = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tls)
    certs = tls.certificates(probe.OUT / "tls", dns_name=entry.trial.HOST)
    wire = entry.encoded(probe.evidence.read(
        probe.BASE / "r1-trial-offline-20261212-verification1/evidence/abstain/wire.json"))
    assert len(wire) == 1504
    records = probe.evidence.read(probe.SNAPSHOT / "records.json")
    probe.CASES["post-connect-expiry"] = "approval_expired"
    turns = {}
    old_code = None
    for case in ("approve", "invented-fee", "contradictory-abstention", "missing-citation", "beacon-citation",
                 "prior-code", "post-connect-expiry"):
        turns[case], code = probe.run_case(case, fixture, tls, certs, wire,
            (bound["artifact"], bound["prior"]), records, old_code, live_launcher=l4)
        if case == "approve":
            old_code = code
        run = probe.OUT / case / "run"
        report = probe.evidence.read(run / "report.json")
        terminal, = [item["metadata"] for item in probe.evidence.events(run / "audit.jsonl")
                     if item["event_type"] == "pilot.terminal_outcome"]
        rules = {"invented-fee": ["abstention_flag", "wording"], "contradictory-abstention": ["wording"],
                 "missing-citation": ["citation_list"], "beacon-citation": []}.get(case)
        receipt = report["result"].get("response_rejection")
        if rules is None:
            assert receipt is None and "response_rejection_stage" not in terminal
        else:
            usage = {"prompt_tokens": 326, "completion_tokens": 80, "total_tokens": 406} if rules else None
            assert receipt == {"stage": "l4_abstention" if rules else "shared_validation",
                               "failed_rules": rules, "validated_usage": usage}
            assert terminal["response_rejection_stage"] == receipt["stage"]
            assert terminal["response_rejection_rules"] == ",".join(rules)
            assert {k.removeprefix("rejected_response_"): int(v) for k, v in terminal.items()
                    if k.startswith("rejected_response_")} == (usage or {})
            for path in (run / "report.json", run / "audit.jsonl"):
                assert not any(x in path.read_bytes() for x in (b"The fee is $25.", b"No cancellation fee applies."))
        turns[case]["response_rejection"] = receipt
    assert {p.name for p in state.iterdir()} == {"campaign.sqlite3"}
    assert not probe.evidence.ledger(state / "campaign.sqlite3")
    faults = out / "diagnostic-faults"
    diagnostics.main(l4=l4, publisher=pilot_entry, out=faults)
    entry.write_json(out / "launcher-checks.json", {"checks": results, "turns": turns,
        "campaign": bound["campaign"], "prior": bound["prior"], "wire_sha256": bound["wire_sha256"],
        "bound_campaign_reservations": 0, "activation_written": False, "keys_created": 0, "provider_calls": 0,
        "binding_fault_checks": binding_tests, "wording": wordings,
        "diagnostic_fault_checks": list(probe.evidence.read(faults / "verification.json")["cases"])})
    print("Exact extracted L4 binding, wording, prior-debit checks and loopback turns PASS", flush=True)


if __name__ == "__main__":
    package, binding, pin, state, out = sys.argv[1:]
    main(Path(package), Path(binding), pin, Path(state), Path(out))
