"""Build real wheels offline and exercise the ordinary installed synthetic entry.

This local installed check copies frozen development dependencies, not a qualified
redistributable wheelhouse. It does not assemble a portable release or installer.
"""
import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tarfile
import venv

ROOT = Path(__file__).resolve().parents[1]
FORK = ROOT.parent / "hermes-agent"
PIN = "b13e2fd6948a59eeb59fe618914147d97a2ee90a"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--prepared-hermes-source", type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    if not output.is_relative_to(ROOT):
        raise ValueError("Output must remain in workspace")
    output.mkdir(parents=True, exist_ok=False)
    env = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR", "PATH", "TEMP", "TMP") if k in os.environ}
    env["PROJECT_MAYA_BUILD_VERSION"] = "0.0.0"
    temporary = output / "tmp"
    temporary.mkdir()
    env.update(TEMP=str(temporary), TMP=str(temporary), PIP_CACHE_DIR=str(output / "pip-cache"))
    def command(argv, label, cwd=output):
        result = subprocess.run([str(a) for a in argv], cwd=cwd, env=env, capture_output=True,
                                timeout=180)
        (output / (label + ".stdout.txt")).write_bytes(result.stdout)
        (output / (label + ".stderr.txt")).write_bytes(result.stderr)
        if result.returncode:
            raise RuntimeError(label + " failed; inspect retained build output")
        return result
    baseline = json.loads((ROOT / ".codex-build/reset-stage1-20261211-corrected/freeze.json").read_text())
    installed = sorted((d.metadata["Name"], d.version) for d in importlib.metadata.distributions())
    if [list(r) for r in installed] != baseline["installed"]:
        raise ValueError("Characterized dependencies changed")
    if command(["git", "-C", FORK, "rev-parse", "HEAD"], "fork-pin").stdout.decode().strip() != PIN:
        raise ValueError("Fork pin changed")
    if command(["git", "-c", "core.fsmonitor=false", "-C", FORK, "status", "--porcelain"], "fork-status").stdout:
        raise ValueError("Fork dirty")
    for name, expected in baseline["source"].items():
        if sha(FORK / name) != expected:
            raise ValueError("Characterized runtime changed")
    if args.prepared_hermes_source:
        fork_copy = args.prepared_hermes_source.resolve()
        if not fork_copy.is_relative_to(ROOT / ".codex-build"):
            raise ValueError("Prepared build source must remain in build area")
        for name, expected in baseline["source"].items():
            if sha(fork_copy / name) != expected:
                raise ValueError("Prepared runtime source changed")
    else:
        archive = output / "hermes-source.tar"
        command(["git", "-C", FORK, "archive", "--format=tar", "--output", archive, PIN], "fork-archive")
        fork_copy = output / "hermes-source"
        with tarfile.open(archive) as source:
            source.extractall(fork_copy, filter="data")
    maya_copy = output / "maya-source"
    maya_copy.mkdir()
    shutil.copytree(ROOT / "src", maya_copy / "src", ignore=shutil.ignore_patterns("__pycache__", "*.egg-info"))
    for name in ("setup.py", "pyproject.toml"):
        shutil.copyfile(ROOT / name, maya_copy / name)
    tooling = ROOT / ".codex-build/hermes-governance-build-tools-20261002/Scripts/python.exe"
    wheels = output / "wheels"
    for name, source in (("maya", maya_copy), ("hermes", fork_copy)):
        command([tooling, "-m", "pip", "wheel", "--no-cache-dir", "--no-deps", "--no-index", "--no-build-isolation",
                 "--wheel-dir", wheels, source], "build-" + name)
    wheel_paths = sorted(wheels.glob("*.whl"))
    if len(wheel_paths) != 2:
        raise ValueError("Expected two real wheels")
    environment = output / "Installed environment #1"
    venv.EnvBuilder(with_pip=False).create(environment)
    dependencies = Path(sys.prefix) / "Lib/site-packages"
    shutil.copytree(dependencies, environment / "Lib/site-packages", dirs_exist_ok=True,
        ignore=shutil.ignore_patterns("__pycache__", "__editable__*", "project_maya*"))
    python = environment / "Scripts/python.exe"
    command([tooling, "-m", "pip", "--python", python, "install", "--force-reinstall", "--no-cache-dir", "--no-index", "--no-deps",
             *wheel_paths], "install")
    sources = {str(p.relative_to(ROOT)): sha(p) for p in
               sorted((ROOT / "src/project_maya").rglob("*.py"))}
    freeze = {"hermes_commit": PIN, "source": sources, "installed_dependencies": installed,
              "wheels": {p.name: sha(p) for p in wheel_paths},
              "entry_sha256": sha(ROOT / "src/project_maya/pilot_entry.py"),
              "harness_sha256": sha(Path(__file__)), "dependency_mode": "copied_frozen_development_install",
              "portable_assembly": False, "production_qualified": False}
    (output / "freeze.json").write_text(json.dumps(freeze, indent=2))
    results = []
    data = output / "Persistent data #1"
    import_hash = None
    before = None
    for case, answer, extra in (("approve", "y\n", ["--initialize"]),
                                ("restart_deny", "n\n", []), ("restart_approve", "y\n", []),
                                ("eof_denies", "", []), ("invalid_input_denies", "yes\n", []),
                                ("timeout_denies", None, [])):
        argv = [str(python), "-I", "-B", "-m", "project_maya.pilot_entry",
                "--synthetic-pilot", "--data-dir", str(data), *extra]
        if answer is None:
            with (output / (case + ".stdout.txt")).open("wb") as stdout, (
                    output / (case + ".stderr.txt")).open("wb") as stderr:
                process = subprocess.Popen(argv, cwd=output, env=env, stdin=subprocess.PIPE,
                                           stdout=stdout, stderr=stderr)
                try:
                    process.wait(timeout=110)
                finally:
                    if process.poll() is None:
                        process.kill()
                        process.wait(timeout=10)
                    process.stdin.close()
            result = subprocess.CompletedProcess(argv, process.returncode,
                (output / (case + ".stdout.txt")).read_bytes(), (output / (case + ".stderr.txt")).read_bytes())
        else:
            result = subprocess.run(argv, cwd=output, env=env, input=answer.encode(),
                                    capture_output=True, timeout=110)
            (output / (case + ".stdout.txt")).write_bytes(result.stdout)
            (output / (case + ".stderr.txt")).write_bytes(result.stderr)
        reports = sorted((data / "runs").glob("*/report.json"))
        if not any(p not in (before or set()) for p in reports):
            raise RuntimeError(case + " failed before report; inspect retained stdout/stderr")
        report_path = next(p for p in reports if p not in (before or set()))
        before = set(reports)
        report = json.loads(report_path.read_text())
        positive = case in {"approve", "restart_approve"}
        audit = [json.loads(line) for line in (report_path.parent / "audit.jsonl").read_text().splitlines()]
        terminal = [e for e in audit if e["event_type"] == "pilot.terminal_outcome"]
        expected_reason = "completed" if positive else "operator_denied"
        if case == "timeout_denies":
            expected_reason = report["result"]["reason"]
            assert expected_reason in {"operator_denied", "approval_expired"}
        assert result.returncode == 0, case
        assert report["result"]["reason"] == expected_reason, case
        assert bool(report["result"]["answer"]) == positive, case
        assert len(report["result"]["sources"]) == int(positive), case
        assert len(report["receipts"]) == int(positive) and report["receipts_joined"], case
        assert report["native"]["completed"] is positive, case
        assert report["child_exit"] == 0 and report["child_stop"] == "natural", case
        assert len(terminal) == 1 and terminal[0]["metadata"]["terminal_reason"] == expected_reason, case
        assert "Type y to approve" in result.stdout.decode(), case
        assert not (data / ".pilot-running").exists(), case
        for port in report["ports"]:
            with socket.socket() as sock:
                sock.settimeout(0.25)
                assert sock.connect_ex(("127.0.0.1", port)) != 0, case
        current = sha(data / "import-audit.jsonl")
        if import_hash is not None:
            assert current == import_hash, case
        import_hash = current
        results.append({"case": case, "passed": True, "report": str(report_path),
                        "report_sha256": sha(report_path), "exit": result.returncode})
        (output / "results.json").write_text(json.dumps(results, indent=2))
        print(case, "PASS", flush=True)
    for case, target, flags in (("refuse_reinitialize", data, ["--initialize"]),
                                ("missing_profile", output / "missing", [])):
        result = subprocess.run([str(python), "-I", "-B", "-m", "project_maya.pilot_entry",
            "--synthetic-pilot", "--data-dir", str(target), *flags], cwd=output, env=env,
            input=b"y\n", capture_output=True, timeout=10)
        assert result.returncode == 2 and b'"answer": null' in result.stdout, case
        results.append({"case": case, "passed": True, "exit": result.returncode})
    assert sha(data / "import-audit.jsonl") == import_hash
    for case, mode in (("report_write_failed", "before_write"), ("report_fsync_failed", "fsync")):
        injection = """
import sys
from unittest.mock import patch
import project_maya.pilot_entry as entry
original = entry.write_json
mode = sys.argv[1]
def failing_report(path, value):
    if path.name == 'report.json':
        if mode == 'fsync':
            with patch.object(entry.os, 'fsync', side_effect=OSError('synthetic report fsync fault')):
                return original(path, value)
        raise OSError('synthetic report write fault')
    return original(path, value)
entry.write_json = failing_report
raise SystemExit(entry.main(sys.argv[2:]))
"""
        result = subprocess.run([str(python), "-I", "-B", "-c", injection, mode,
            "--synthetic-pilot", "--data-dir", str(data)], cwd=output, env=env,
            input=b"y\n", capture_output=True, timeout=110)
        (output / (case + ".stdout.txt")).write_bytes(result.stdout)
        (output / (case + ".stderr.txt")).write_bytes(result.stderr)
        assert result.returncode == 2, case
        fallback = json.loads(result.stdout.decode().splitlines()[-1])
        run = Path(fallback["run_path"])
        assert run.parent == data / "runs" and Path(fallback["audit_path"]) == run / "audit.jsonl", case
        assert Path(fallback["report_path"]) == run / "report.json", case
        assert fallback["outcome"] == "report_write_failed" and fallback["report_persisted"] is False, case
        assert fallback["error_type"] == "OSError" and fallback["answer"] is None, case
        assert fallback["turn_outcome"] == fallback["turn_reason"] == "completed", case
        assert fallback["dispatches"] == fallback["receiver_receipts"] == 1, case
        assert fallback["delivery_committed"] and fallback["receipts_joined"], case
        assert fallback["audit_unresolved"] is False and fallback["listeners_closed"], case
        assert fallback["child_exit"] == 0 and fallback["child_stop"] == "natural", case
        assert "synthetic report" not in result.stdout.decode(), case
        native = json.loads((run / "hermes/native.json").read_text())
        assert native["completed"] is True and native["failed"] is False, case
        receipts = json.loads((run / "receiver.json").read_text())
        assert len(receipts) == 1 and receipts[0]["context_verified"], case
        events = [json.loads(line) for line in (run / "audit.jsonl").read_text().splitlines()]
        terminal = [e for e in events if e["event_type"] == "pilot.terminal_outcome"]
        assert len(terminal) == 1 and terminal[0]["metadata"]["terminal_reason"] == "completed", case
        assert terminal[0]["metadata"]["dispatches"] == "1", case
        assert terminal[0]["metadata"]["delivery_committed"] == "true", case
        assert receipts[0]["sha256"] == terminal[0]["metadata"]["body_sha256"], case
        assert (run / "report.json").exists() is (mode == "fsync"), case
        if mode == "fsync":
            assert json.loads((run / "report.json").read_text())["result"]["dispatches"] == 1, case
        assert sha(data / "import-audit.jsonl") == import_hash, case
        assert not (data / ".pilot-running").exists(), case
        for port in fallback["ports"]:
            with socket.socket() as sock:
                sock.settimeout(0.25)
                assert sock.connect_ex(("127.0.0.1", port)) != 0, case
        results.append({"case": case, "passed": True, "exit": result.returncode,
                        "fallback": fallback, "audit_sha256": sha(run / "audit.jsonl"),
                        "receiver_sha256": sha(run / "receiver.json"),
                        "stdout_sha256": sha(output / (case + ".stdout.txt"))})
        (output / "results.json").write_text(json.dumps(results, indent=2))
        print(case, "PASS", flush=True)
    (output / "results.json").write_text(json.dumps(results, indent=2))
    print("Installed entry: all ten cases PASS", flush=True)


if __name__ == "__main__":
    main()
