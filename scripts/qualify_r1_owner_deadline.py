"""Frozen, fail-fast source qualification only. Never builds or contacts a provider."""
import argparse
import hashlib
import importlib.metadata
import ipaddress
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
TARGETED = ("tests/test_r1_offline_tls.py", "tests/test_r1_owner_deadline.py")
BROAD = ("tests/test_r1_offline.py", "tests/test_r1_amendments.py",
    "tests/test_pilot_model_gate.py", "tests/test_pilot_business_memory.py", "tests/test_pilot_entry.py",
    "tests/test_pilot_packaging.py", "tests/test_sqlite_inspection_paths.py",
    "tests/test_project_context_guard.py", "tests/test_phase1_secrets.py")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2)


def guard(event, args):
    if event == "socket.connect":
        if not ipaddress.ip_address(args[1][0]).is_loopback:
            raise PermissionError("qualification_loopback_only")
    if event == "socket.getaddrinfo" and args[0] not in (None, "127.0.0.1", "::1", "localhost"):
        raise PermissionError("qualification_no_external_dns")


def verify(output):
    frozen = json.loads((output / "freeze.json").read_bytes())
    for name, digest in frozen["inputs"].items():
        if sha(ROOT / name) != digest:
            raise ValueError("qualification_input_changed:" + name)
    for name, digest in frozen["artifacts"].items():
        if sha(ROOT / name) != digest:
            raise ValueError("preserved_artifact_changed")


def execute_phase(output, phase):
    import pytest
    verify(output)
    records = []
    class Recorder:
        def pytest_collection_finish(self, session):
            write(output / (phase + "-inventory.json"), [item.nodeid for item in session.items])

        def pytest_runtest_logreport(self, report):
            if report.when == "call" or report.failed or report.skipped:
                records.append({"nodeid": report.nodeid, "when": report.when,
                    "outcome": report.outcome, "seconds": report.duration})

    os.environ["MAYA_R1_OWNER_EVIDENCE"] = str(output / "observations")
    status = int(pytest.main([*(TARGETED if phase == "targeted" else BROAD), "-q", "-x",
        "-p", "no:cacheprovider", "--junitxml=" + str(output / (phase + ".xml"))], plugins=[Recorder()]))
    write(output / (phase + "-outcomes.json"), {"exit_code": status, "records": records})
    verify(output)
    return status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--phase", choices=("targeted", "broad"))
    args = parser.parse_args()
    sys.addaudithook(guard)
    output = args.output.resolve()
    if not output.is_relative_to(ROOT / ".codex-build"):
        parser.error("qualification output must be a new build-area directory")
    if args.phase:
        return execute_phase(output, args.phase)
    output.mkdir(parents=True, exist_ok=False)
    (output / "observations").mkdir()
    inputs = [*sorted((ROOT / "src/project_maya").rglob("*.py")),
        ROOT / "src/project_maya/r1_system_instruction.txt", *[ROOT / n for n in (*TARGETED, *BROAD)],
        ROOT / "scripts/qualify_r1_owner_deadline.py", ROOT / "scripts/r1_installed_checks.py",
        ROOT / "scripts/r1_tls_fixture.py", ROOT / "scripts/trace_maya_r1_timing.py",
        ROOT / "tests/test_pilot_model_gate.py", ROOT / "AGENTS.md", ROOT / "PROJECT_MAYA.md",
        ROOT / "docs/product/project-maya-product-specification-v3.md",
        ROOT / "docs/architecture/maya_r1_deadline_correction_contract.md"]
    if (ROOT / "tests/conftest.py").exists(): inputs.append(ROOT / "tests/conftest.py")
    paths = [".codex-build/reset-stage4-packaging-20261211/Maya-Reset-Pilot-Internal.zip",
        ".codex-build/r1-installed-tls-20261211-candidate2/Maya-R1-Offline-TLS-2.zip",
        ".codex-build/r1-tokenizer-0.12.0-verified/manifest.json",
        ".codex-build/r1-installed-tls-20261211-source-tests-qualified.xml"]
    write(output / "freeze.json", {"schema": "maya.r1.owner-deadline.source.v1",
        "inputs": {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(set(inputs))},
        "artifacts": {n: sha(ROOT / n) for n in paths}, "python": sys.version,
        "python_sha256": sha(Path(sys.executable)),
        "installed": sorted((d.metadata["Name"], d.version) for d in importlib.metadata.distributions()),
        "targeted": TARGETED, "broad": BROAD, "targeted_attempts": 1,
        "slow_observations": {"alone": 3, "loaded": 3, "budget_seconds": .15,
            "strict_dispatch_limit_seconds": 1, "byte_interval_seconds": .025,
            "load_workers": 2, "load_worker_seconds": 8},
        "build_authorized": False, "live_enabled": False, "production_qualified": False})
    env = {k: v for k, v in os.environ.items() if k in {
        "SYSTEMROOT", "WINDIR", "PATH", "TEMP", "TMP", "USERPROFILE", "APPDATA", "LOCALAPPDATA"}}
    env["HERMES_DISABLE_LAZY_INSTALLS"] = "1"
    for phase in ("targeted", "broad"):
        with (output / (phase + ".stdout.txt")).open("xb") as stdout, (output / (phase + ".stderr.txt")).open("xb") as stderr:
            result = subprocess.run([sys.executable, "-B", "-m", "scripts.qualify_r1_owner_deadline",
                "--output", str(output), "--phase", phase], cwd=ROOT, env=env,
                stdout=stdout, stderr=stderr, timeout=480)
        verify(output)
        print(phase, "exit", result.returncode, flush=True)
        if result.returncode:
            write(output / "stopped.json", {"phase": phase, "exit_code": result.returncode,
                "stop_rule_active": True, "further_phase_started": False, "live_calls": 0})
            return result.returncode
    write(output / "completed.json", {"targeted_passed": True, "broad_passed": True,
        "input_hashes_unchanged": True, "build_performed": False, "live_calls": 0,
        "source_results_accepted": False, "installed_qualification": False})
    return 0


if __name__ == "__main__": raise SystemExit(main())
