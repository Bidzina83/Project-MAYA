"""Extract and exercise the actual internal pilot ZIP without checkout imports."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import socket
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path):
    return json.loads(path.read_bytes())


def check_tree(root):
    manifest = read_json(root / "manifest.json")
    actual = {str(p.relative_to(root)).replace("\\", "/"): sha(p)
              for p in root.rglob("*") if p.is_file() and p != root / "manifest.json"}
    if actual != manifest["files"]:
        raise ValueError("extracted_package_changed")


INJECT = """
import sys
from pathlib import Path
from unittest.mock import patch
import project_maya.pilot_entry as e
mode, data = sys.argv[1:3]
if mode in {'report_write', 'report_fsync'}:
    original = e.write_json
    def fault(path, value):
        if path.name == 'report.json':
            if mode == 'report_fsync':
                with patch.object(e.os, 'fsync', side_effect=OSError('synthetic fsync fault')):
                    return original(path, value)
            raise OSError('synthetic report fault')
        return original(path, value)
    e.write_json = fault
if mode == 'read_denied':
    e.read_policy = lambda records: e.PolicyAuthorizationGateway(())
if mode in {'empty', 'store_failure'}:
    original_bind = e.MemoryModelGate.bind_memory
    def bind(self, store, records, gateway):
        original_bind(self, store, records, gateway,
                      search_query='no_such_fixture_term' if mode == 'empty' else 'Acme')
        if mode == 'store_failure': store.close()
    e.MemoryModelGate.bind_memory = bind
if mode == 'source_changed':
    original_review = e.ConsoleReview.__call__
    def review(self, request):
        approved = original_review(self, request)
        if approved:
            writer = e.LocalSQLiteVectorRetriever(Path(data) / 'business.sqlite3')
            try:
                record = next(r for r in writer.documents() if r['content'] == e.ALLOWED_TEXT)
                writer.upsert(dict(record, content='synthetic changed source'))
            finally: writer.close()
        return approved
    e.ConsoleReview.__call__ = review
if mode == 'invalid_response': e.ANSWER = 'unapproved synthetic response'
raise SystemExit(e.main(['--synthetic-pilot', '--data-dir', data, *sys.argv[3:]]))
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package-output", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    package, output = args.package_output.resolve(), args.output.resolve()
    if not output.is_relative_to(ROOT / ".codex-build"):
        raise ValueError("verification_output_outside_workspace")
    output.mkdir(parents=True, exist_ok=False)
    assembly = read_json(package / "assembly.json")
    archive_path = package / assembly["archive"]
    if sha(archive_path) != assembly["sha256"]:
        raise ValueError("archive_digest_mismatch")
    results = []
    env = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR") if k in os.environ}
    env.update(PATH=str(Path(env["SYSTEMROOT"]) / "System32"),
               LOCALAPPDATA=str(output / "Local App Data"),
               PYTHONPATH=str(output / "poison-pythonpath"),
               PYTHONHOME=str(output / "poison-pythonhome"),
               HERMES_HOME=str(output / "production-home-sentinel"),
               OPENAI_API_KEY="synthetic-not-a-real-credential")
    sentinel = output / "production-home-sentinel"
    sentinel.mkdir()
    (sentinel / "keep.txt").write_text("Synthetic sentinel; not production data.", encoding="ascii")
    sentinel_before = {p.name: sha(p) for p in sentinel.iterdir()}
    extracted = []
    for number in (1, 2):
        target = output / f"Extraction {number} # portable"
        with zipfile.ZipFile(archive_path) as archive:
            for name in archive.namelist():
                p = PurePosixPath(name)
                if p.is_absolute() or ".." in p.parts or ":" in name or "\\" in name:
                    raise ValueError("unsafe_zip_member")
            archive.extractall(target)
        root = target / "Maya-Reset-Pilot"
        check_tree(root)
        if sha(root / "manifest.json") != assembly["manifest_sha256"]:
            raise ValueError("manifest_digest_mismatch")
        extracted.append(root)
    root = extracted[0]
    python = root / "python/python.exe"
    probe = """
import importlib.metadata as m, json, pathlib, sys, ssl, sqlite3
from project_maya.pilot_entry import verify_runtime
base=pathlib.Path(sys.prefix).resolve()
assert all(pathlib.Path(p).resolve().is_relative_to(base) for p in sys.path)
print(json.dumps({'runtime':verify_runtime(),'prefix':str(base),'executable':sys.executable,
 'paths':sys.path,'sqlite':sqlite3.sqlite_version,
 'distributions':sorted((d.metadata['Name'],d.version) for d in m.distributions())}))
"""
    checked = subprocess.run([str(python), "-I", "-B", "-c", probe], cwd=output, env=env,
                             capture_output=True, timeout=30)
    (output / "import-probe.stdout.txt").write_bytes(checked.stdout)
    (output / "import-probe.stderr.txt").write_bytes(checked.stderr)
    if checked.returncode:
        raise RuntimeError("embedded_import_probe_failed")
    probe_result = json.loads(checked.stdout)
    inputs = read_json(package / "inputs.json")
    normalize = lambda name: name.lower().replace("_", "-").replace(".", "-")
    assert {normalize(n): v for n, v in probe_result["distributions"]} == {
        n: r["version"] for n, r in inputs["graph"].items()}
    (output / "import-probe.json").write_text(json.dumps(probe_result, indent=2), encoding="utf-8")
    data = output / "Persistent business data #1"
    seen = set()
    initial_import_hash = None

    def execute(case, *, choice=b"y\n", mode=None, initialize=False, data_dir=data, package_root=root):
        nonlocal seen, initial_import_hash
        executable = package_root / "python/python.exe"
        arguments = [str(executable), "-I", "-B"]
        if mode:
            arguments += ["-c", INJECT, mode, str(data_dir)]
        else:
            arguments += ["-m", "project_maya.pilot_entry", "--synthetic-pilot", "--data-dir", str(data_dir)]
        if initialize:
            arguments += ["--initialize"]
        stdout_path, stderr_path = output / (case + ".stdout.txt"), output / (case + ".stderr.txt")
        with stdout_path.open("xb") as stdout, stderr_path.open("xb") as stderr:
            process = subprocess.Popen(arguments, cwd=output, env=env, stdin=subprocess.PIPE,
                                       stdout=stdout, stderr=stderr)
            try:
                if choice is None:
                    process.wait(timeout=110)
                    process.stdin.close()
                else:
                    process.communicate(choice, timeout=110)
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait(timeout=10)
        if mode in {"report_write", "report_fsync"}:
            fallback = json.loads(stdout_path.read_bytes().splitlines()[-1])
            run = Path(fallback["run_path"])
            report = read_json(run / "report.json") if mode == "report_fsync" else None
            assert process.returncode == 2 and fallback["answer"] is None, case
            assert fallback["outcome"] == "report_write_failed" and not fallback["report_persisted"], case
            assert fallback["dispatches"] == 1 and fallback["delivery_committed"], case
            assert fallback["turn_reason"] == "completed", case
            assert fallback["child_exit"] == 0 and fallback["child_stop"] == "natural", case
            assert fallback["receipts_joined"] and not fallback["audit_unresolved"], case
            ports, reason, expected = fallback["ports"], "completed", 1
            assert (run / "report.json").exists() is (mode == "report_fsync"), case
        else:
            candidates = set((data_dir / "runs").glob("*/report.json")) - seen
            if len(candidates) != 1:
                raise RuntimeError(case + " missing report; inspect retained stdout/stderr")
            report_path = candidates.pop()
            seen.add(report_path)
            run, report = report_path.parent, read_json(report_path)
            reason = {"read_denied": "memory_denied", "empty": "memory_empty", "store_failure": "memory_failed",
                      "source_changed": "memory_changed", "invalid_response": "response_invalid"}.get(mode)
            if reason is None:
                reason = "completed" if choice == b"y\n" else "operator_denied"
            if choice is None:
                reason = "approval_expired"
            assert report["result"]["reason"] == reason, case
            assert process.returncode == (2 if mode else 0), case
            assert bool(report["result"]["answer"]) is (reason == "completed"), case
            assert len(report["result"]["sources"]) == int(reason == "completed"), case
            assert report["child_exit"] == 0 and report["child_stop"] == "natural", case
            assert report["receipts_joined"], case
            expected = int(reason in {"completed", "response_invalid"})
            ports = report["ports"]
        native = read_json(run / "hermes/native.json")
        assert native["completed"] is (reason == "completed"), case
        assert native["failed"] is (reason != "completed"), case
        assert Path(native["runtime_origin"]).resolve().is_relative_to(package_root), case
        assert Path(native["maya_origin"]).resolve().is_relative_to(package_root), case
        receipts = read_json(run / "receiver.json")
        assert len(receipts) == expected and all(r["context_verified"] for r in receipts), case
        audit = [json.loads(line) for line in (run / "audit.jsonl").read_bytes().splitlines()]
        terminal = [e for e in audit if e["event_type"] == "pilot.terminal_outcome"]
        assert len(terminal) == 1 and terminal[0]["metadata"]["terminal_reason"] == reason, case
        assert all(r["sha256"] == terminal[0]["metadata"]["body_sha256"] for r in receipts), case
        for port in ports:
            with socket.socket() as sock:
                sock.settimeout(0.25)
                assert sock.connect_ex(("127.0.0.1", port)) != 0, case
        assert not (data_dir / ".pilot-running").exists(), case
        if data_dir == data:
            current = sha(data_dir / "import-audit.jsonl")
            assert initial_import_hash is None or current == initial_import_hash, case
            initial_import_hash = current
        check_tree(package_root)
        results.append({"case": case, "passed": True, "exit": process.returncode, "reason": reason,
                        "receipts": len(receipts), "audit_sha256": sha(run / "audit.jsonl"),
                        "stdout_sha256": sha(stdout_path), "run": str(run)})
        (output / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
        print(case, "PASS", flush=True)

    execute("approve", initialize=True)
    execute("restart_deny", choice=b"n\n")
    execute("restart_approve")
    execute("eof_denies", choice=b"")
    execute("invalid_input_denies", choice=b"yes\n")
    execute("timeout_denies", choice=None)
    execute("report_write_failed", mode="report_write")
    execute("report_fsync_failed", mode="report_fsync")
    for mode in ("read_denied", "empty", "store_failure", "source_changed", "invalid_response"):
        execute(mode, mode=mode, initialize=True, data_dir=output / ("Control " + mode))
    execute("second_clean_extraction", initialize=True, data_dir=output / "Second extraction data", package_root=extracted[1])
    for case, flags, target in (("refuse_reinitialize", ["--initialize"], data),
                                ("missing_profile", [], output / "missing-profile")):
        failed = subprocess.run([str(python), "-I", "-B", "-m", "project_maya.pilot_entry",
            "--synthetic-pilot", "--data-dir", str(target), *flags], cwd=output, env=env,
            input=b"y\n", capture_output=True, timeout=15)
        assert failed.returncode == 2 and b'"answer": null' in failed.stdout, case
        results.append({"case": case, "passed": True, "exit": 2})
    inspect = """
from pathlib import Path
import json,sys
from project_maya.pilot_entry import load_profile
from project_maya.memory.sqlite_vector import inspect_local_vector_store
p=Path(sys.argv[1]); store, records=load_profile(p)
assert len(store.documents())==2; store.close()
result=inspect_local_vector_store(p/'business.sqlite3')
assert result['status']=='ready' and result['integrity']=='ok'
print(json.dumps(result))
"""
    inspected = subprocess.run([str(python), "-I", "-B", "-c", inspect, str(data)], cwd=output,
                               env=env, capture_output=True, timeout=15)
    assert inspected.returncode == 0
    (output / "inspection.json").write_bytes(inspected.stdout)
    cmd = Path(env["SYSTEMROOT"]) / "System32/cmd.exe"
    command_line = f'"{cmd}" /d /s /c ""{root / "Start-Maya.cmd"}" --initialize"'
    launched = subprocess.run(command_line,
        cwd=output, env=env, input=b"y\n", capture_output=True, timeout=110)
    (output / "launcher.stdout.txt").write_bytes(launched.stdout)
    (output / "launcher.stderr.txt").write_bytes(launched.stderr)
    assert launched.returncode == 0 and b"Pilot exit code: 0" in launched.stdout
    launcher_data = Path(env["LOCALAPPDATA"]) / "MayaResetPilot/synthetic-v1"
    launcher_report = read_json(next((launcher_data / "runs").glob("*/report.json")))
    assert launcher_report["result"]["reason"] == "completed" and len(launcher_report["receipts"]) == 1
    results.append({"case": "windows_launcher", "passed": True, "exit": 0})
    assert {p.name: sha(p) for p in sentinel.iterdir()} == sentinel_before
    for path in extracted:
        check_tree(path)
    assert sha(archive_path) == assembly["sha256"]
    (output / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    (output / "verification.json").write_text(json.dumps({"cases": len(results), "all_passed": True,
        "archive_sha256": sha(archive_path), "results_sha256": sha(output / "results.json"),
        "verifier_sha256": sha(Path(__file__)), "clean_windows_qualified": False,
        "production_qualified": False, "redistribution_approved": False}, indent=2), encoding="utf-8")
    print("Extracted package:", len(results), "cases PASS", flush=True)


if __name__ == "__main__":
    main()
