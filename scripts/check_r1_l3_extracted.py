"""Verify the exact extracted L3 launcher and replay the two corrections offline."""
from contextlib import nullcontext, redirect_stderr, redirect_stdout
import importlib.util
import io
from pathlib import Path
import sys
from unittest.mock import patch


def main(package, descriptor, pin, state, out):
    python = package / "python/python.exe"
    assert __debug__ and Path(sys.executable).resolve() == python
    sys.path[:0] = [str(package / "checks"), str(Path(__file__).resolve().parent)]
    import check_r1_l3_offline as probe
    import r1_l3_live_launcher as launcher
    entry, evidence = launcher.entry, probe.evidence
    modules = (launcher, launcher.launcher, entry)
    assert all(Path(m.__file__).parent == package / "checks" for m in modules)
    assert Path(launcher.launcher.verify_binding.__code__.co_filename).parent == package / "checks"
    assert Path(entry.trial.__file__).is_relative_to(package / "python")
    evidence.install_guard(package / "checks/accept_maya_r1_offline.py", python=python)
    results = {}

    def invoke(label, action, *, pin=pin, live=False, reason=None):
        flags = ["--binding", str(descriptor), "--binding-sha256", pin, "--campaign", str(state)]
        err, stdout = io.StringIO(), io.StringIO()
        with redirect_stderr(err), redirect_stdout(stdout):
            status = launcher.main([action, *flags, *(["--live"] if live else [])])
        assert (status, err.getvalue().strip()) == ((2, "l2_refused:" + reason) if reason else (0, ""))
        results[label] = reason or "passed"
        return stdout.getvalue()

    assert entry.strict_json(invoke("exact_binding", "verify").encode()) == {
        "binding_verified": True, "live_enabled": False}
    invoke("wrong_pin", "verify", pin="0" * 64, reason="l2_binding_mismatch")
    invoke("default_run", "run", reason="l2_live_disabled")
    invoke("default_provision", "provision", reason="l2_live_disabled")
    # Avoid writing a lock to the candidate's pristine campaign.
    with patch.object(launcher.launcher, "own_campaign", return_value=nullcontext()):
        invoke("absent_activation_run", "run", live=True, reason="l2_activation_required")
        invoke("absent_activation_provision", "provision", live=True, reason="l2_activation_required")
    assert {p.name for p in state.iterdir()} == {"campaign.sqlite3"}
    assert not evidence.ledger(state / "campaign.sqlite3")

    binding = evidence.read(descriptor)
    scope = binding["scope"]
    bound = launcher.launcher.verify_binding(descriptor, pin, state, package=package,
        live_capable=True, case="L3", wire=launcher.WIRE, verify_inputs=launcher.verify_inputs)
    assert bound["snapshot"] == scope["snapshot"]
    assert bound["prior"]["attempts"] == 2 and bound["prior"]["reserved_microusd"] == 40000
    assert entry.memory_hashes(probe.SNAPSHOT) == bound["snapshot"]["files"]
    probe.OUT = out / "correction-probes"
    probe.OUT.mkdir()
    verified = bound["artifact"], bound["prior"]
    layouts = probe.snapshot_layouts(verified)
    assert layouts == {"siblings": True, "same": False, "snapshot-ancestor": False, "snapshot-descendant": False}

    fixture = launcher.launcher.fixture_from(package)
    spec = importlib.util.spec_from_file_location("l3_extracted_tls", package / "checks/r1_tls_fixture.py")
    tls = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tls)
    certs = tls.certificates(probe.OUT / "tls", dns_name=entry.trial.HOST)
    wire = entry.encoded(evidence.read(probe.BASE / "r1-trial-offline-20261212-verification1/evidence/beacon/wire.json"))
    assert len(wire) == 1488
    records = evidence.read(probe.SNAPSHOT / "records.json")
    turns = {}
    for case in ("approve", "post-connect-expiry"):
        turns[case], _ = probe.run_case(case, package, fixture, tls, certs, verified, wire, records, None)
    assert turns["approve"]["attempts"] == 1
    assert turns["post-connect-expiry"]["attempts"] == 0
    assert {p.name for p in state.iterdir()} == {"campaign.sqlite3"}
    assert not evidence.ledger(state / "campaign.sqlite3")
    entry.write_json(out / "launcher-checks.json", {"checks": results, "turns": turns,
        "snapshot_layouts_accepted": layouts, "campaign": bound["campaign"], "prior": bound["prior"],
        "wire_sha256": bound["wire_sha256"], "bound_campaign_reservations": 0,
        "activation_written": False, "keys_created": 0, "provider_calls": 0})
    print("Extracted bindings, default-off refusals, snapshot layouts and send boundary PASS", flush=True)


if __name__ == "__main__":
    package, descriptor, pin, state, out = sys.argv[1:]
    main(Path(package), Path(descriptor), pin, Path(state), Path(out))
