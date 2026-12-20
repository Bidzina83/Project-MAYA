"""Verify installed-module diagnostics on a disposable, offline extraction."""
import hashlib
import importlib.util
from pathlib import Path
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".codex-build"
STEM = "maya-r1-l4-live-candidate-1"
NAME = "Maya-R1-L4-Live-Candidate-1"
FROZEN = BASE / (STEM + "-checks") / "extracted" / NAME
OUT = BASE / "r1-l4-diagnostics-integration-2"
ZIP = BASE / STEM / (NAME + ".zip")
OVERLAY = {
    "checks/r1_l4_live_launcher.py": ROOT / "scripts/r1_l4_live_launcher.py",
    "python/Lib/site-packages/project_maya/pilot_entry.py": ROOT / "src/project_maya/pilot_entry.py",
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def child(package, out):
    python = package / "python/python.exe"
    assert Path(sys.executable).resolve() == python and __debug__
    sys.path[:0] = [str(package / "checks"), str(ROOT / "scripts")]
    import r1_l4_live_launcher as l4
    from project_maya import pilot_entry
    # The historical fixture modifies sys.path for its own source tests.
    original_path = sys.path[:]
    try:
        import check_r1_l4_offline as probe
    finally:
        sys.path[:] = original_path

    entry, evidence = l4.entry, probe.evidence
    assert entry.publish_report is pilot_entry.publish_report
    for module, relative in ((l4, "checks/r1_l4_live_launcher.py"),
                             (pilot_entry, "python/Lib/site-packages/project_maya/pilot_entry.py")):
        path = package / relative
        assert Path(module.__file__) == path and digest(path) == digest(OVERLAY[relative])
    evidence.install_guard(package / "checks/accept_maya_r1_offline.py", python=python)
    probe.PACKAGE = package
    probe.PYTHON = python
    probe.SNAPSHOT = BASE / (STEM + "-memory")
    probe.OUT = out / "turns"
    probe.OUT.mkdir()
    scope = evidence.read(BASE / STEM / "binding.json")["scope"]
    assert entry.memory_hashes(probe.SNAPSHOT) == scope["snapshot"]["files"]
    # This is not an authorized package binding. Only the existing offline
    # rehearsal path can run here, with the overlay manifest digest.
    artifact = {"manifest_sha256": digest(package / "manifest.json")}
    direct = artifact, scope["prior"]
    wire = entry.encoded(evidence.read(
        BASE / "r1-trial-offline-20261212-verification1/evidence/abstain/wire.json"))
    assert hashlib.sha256(wire).hexdigest() == l4.WIRE
    fixture = l4.launcher.fixture_from(package)
    spec = importlib.util.spec_from_file_location("l4_diagnostics_tls", package / "checks/r1_tls_fixture.py")
    tls = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tls)
    certs = tls.certificates(out / "tls", dns_name=entry.trial.HOST)
    records = evidence.read(probe.SNAPSHOT / "records.json")
    cases = {"approve": [], "invented-fee": ["abstention_flag", "wording"],
             "contradictory-abstention": ["wording"], "missing-citation": ["citation_list"],
             "beacon-citation": []}
    results = {}
    for case, rules in cases.items():
        summary, _ = probe.run_case(case, fixture, tls, certs, wire, direct, records, None, live_launcher=l4)
        run = probe.OUT / case / "run"
        report = evidence.read(run / "report.json")
        terminal, = [e["metadata"] for e in evidence.events(run / "audit.jsonl")
                     if e["event_type"] == "pilot.terminal_outcome"]
        receipt = report["result"].get("response_rejection")
        if case == "approve":
            assert receipt is None and "response_rejection_stage" not in terminal
        else:
            expected = {"stage": "l4_abstention" if rules else "shared_validation", "failed_rules": rules,
                        "validated_usage": {"prompt_tokens": 326, "completion_tokens": 80,
                                            "total_tokens": 406} if rules else None}
            assert receipt == expected and report["usage"] is None
            assert terminal["response_rejection_stage"] == expected["stage"]
            assert terminal["response_rejection_rules"] == ",".join(rules)
            assert {k.removeprefix("rejected_response_"): int(v) for k, v in terminal.items()
                    if k.startswith("rejected_response_")} == (expected["validated_usage"] or {})
            for path in (run / "report.json", run / "audit.jsonl"):
                assert not any(x in path.read_bytes() for x in (b"The fee is $25.", b"No cancellation fee applies."))
        results[case] = {**summary, "response_rejection": receipt}
    evidence.write(out / "verification.json", {"cases": results, "installed_overlay": True,
        "release_package_qualified": False, "provider_calls": 0, "keys_created": 0, "activation_written": False,
        "overlay_sha256": {name: digest(package / name) for name in OVERLAY}})


def main():
    assert __debug__ and Path(sys.executable).resolve() == FROZEN / "python/python.exe"
    sys.path.insert(0, str(ROOT / "scripts"))
    from check_r1_l2_restart import inventory, write

    roots = (FROZEN, *(BASE / (stem + "-state") for stem in
              ("r1-l1-live-candidate-2", "r1-l1-live-candidate-3", "r1-l2-live-candidate-2",
               "r1-l3-live-candidate-1", STEM)), BASE / (STEM + "-memory"))

    def snapshot():
        assert all(p.is_dir() for p in roots)
        return {p: inventory(p) for p in roots}, digest(ZIP)

    before = snapshot()
    OUT.mkdir()
    try:
        package = OUT / "disposable-extraction"
        shutil.copytree(FROZEN, package)
        for relative, source in OVERLAY.items():
            shutil.copyfile(source, package / relative)
        result = subprocess.run([str(package / "python/python.exe"), "-I", "-B", str(Path(__file__).resolve()),
                                 str(package), str(OUT)], capture_output=True, timeout=480)
        (OUT / "runner.stdout.txt").write_bytes(result.stdout)
        (OUT / "runner.stderr.txt").write_bytes(result.stderr)
        assert result.returncode == 0, result.stderr.decode(errors="replace")
    finally:
        unchanged = snapshot() == before
        write(OUT / "preservation.json", {"spent_campaigns_and_candidate_unchanged": unchanged})
        assert unchanged
    print("Installed launcher and publisher: five offline turns PASS", flush=True)


if __name__ == "__main__":
    if len(sys.argv) == 3:
        child(*(Path(arg) for arg in sys.argv[1:]))
    else:
        main()
