"""Verify a fresh extraction, then run its own offline-only checks with -I."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import zipfile

from scripts.package_maya_reset_stage4 import safe_members

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_tree(root, manifest_sha):
    manifest = root / "manifest.json"
    if sha(manifest) != manifest_sha:
        raise ValueError("manifest_changed")
    expected = json.loads(manifest.read_bytes())["files"]
    actual = {p.relative_to(root).as_posix(): sha(p) for p in root.rglob("*")
              if p.is_file() and p != manifest}
    if actual != expected:
        raise ValueError("extracted_payload_changed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package-output", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    package, output = args.package_output.resolve(), args.output.resolve()
    if not output.is_relative_to(ROOT / ".codex-build"):
        parser.error("use a new build directory")
    output.mkdir(parents=True, exist_ok=False)
    assembly = json.loads((package / "assembly.json").read_bytes())
    archive_path = package / assembly["archive"]
    if sha(archive_path) != assembly["sha256"]:
        raise ValueError("archive_changed")
    extracted = []
    for name in ("Extraction 1 # portable", "Extraction 2 # relocated"):
        target = output / name
        with zipfile.ZipFile(archive_path) as archive:
            safe_members(archive)
            archive.extractall(target)
        root = target / assembly.get("package_root", "Maya-R1-Offline-TLS-1")
        check_tree(root, assembly["manifest_sha256"])
        extracted.append(root)
    env = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR") if k in os.environ}
    env.update(PATH=str(Path(env["SYSTEMROOT"]) / "System32"),
               PYTHONPATH=str(output / "poison-path"), PYTHONHOME=str(output / "poison-home"),
               HERMES_HOME=str(output / "untouched-home"),
               OPENAI_API_KEY="offline-environment-poison-not-a-key")
    sentinel = output / "untouched-home"
    sentinel.mkdir()
    (sentinel / "keep.txt").write_text("Do not modify this synthetic home.")
    before = sha(sentinel / "keep.txt")
    # Import probes on both independent extractions; no checkout path insertion.
    probes = []
    for root in extracted:
        code = ("import importlib.util,json,sys; from pathlib import Path; "
                "p=Path(sys.argv[1]); s=importlib.util.spec_from_file_location('checks',p); "
                "m=importlib.util.module_from_spec(s); s.loader.exec_module(m); "
                "print(json.dumps(m.verify_package()))")
        result = subprocess.run([str(root / "python/python.exe"), "-I", "-B", "-c", code,
                                 str(root / "checks/r1_installed_checks.py")], env=env, cwd=output,
                                capture_output=True, timeout=60)
        (output / (root.parent.name + ".stderr.txt")).write_bytes(result.stderr)
        if result.returncode: raise RuntimeError("installed_import_probe_failed")
        probes.append(json.loads(result.stdout))
    root = extracted[0]
    with (output / "installed-checks.stdout.txt").open("xb") as stdout, (output / "installed-checks.stderr.txt").open("xb") as stderr:
        subprocess.run([str(root / "python/python.exe"), "-I", "-B",
                        str(root / "checks/r1_installed_checks.py"), "--output", str(output / "evidence")],
                       env=env, cwd=output, stdout=stdout, stderr=stderr, check=True, timeout=1800)
    summary = json.loads((output / "evidence/summary.json").read_bytes())
    if assembly.get("trial_candidate"):
        trial_results = {}
        for label, count, flags in (("trial", 6, []), ("trial-report-fault", 1, ["--report-fault"])):
            destination = output / label
            with (output / (label + ".stdout.txt")).open("xb") as stdout, (output / (label + ".stderr.txt")).open("xb") as stderr:
                subprocess.run([str(root / "python/python.exe"), "-I", "-B",
                    str(root / "checks/check_r1_trial_native.py"), "--output", str(destination), *flags],
                    env=env, cwd=output, stdout=stdout, stderr=stderr, check=True, timeout=1200)
            complete = json.loads((destination / "completed.json").read_bytes())
            probes_trial = json.loads((destination / "installed-probes.json").read_bytes())
            if complete != {"cases": count, "live_calls": 0} or not (
                probes_trial["live_disabled"] and probes_trial["key_provisioning_disabled"]
                and probes_trial["escaped_credential_refusals"] == 2
            ):
                raise ValueError("installed_trial_not_qualified")
            trial_results[label] = {**complete, **probes_trial,
                "evidence_sha256": sha(destination / ("report-failure.json" if flags else "results.json"))}
        summary["trial_checks"] = trial_results
    for root in extracted: check_tree(root, assembly["manifest_sha256"])
    assert sha(sentinel / "keep.txt") == before and len(list(sentinel.iterdir())) == 1
    for report in (output / "evidence").glob("*/report.json"):
        # After all owned listeners are stopped, neither port can be connected.
        for event in (report.parent / "audit.jsonl").read_text().splitlines():
            destination = json.loads(event)["metadata"].get("destination", "")
            if destination.startswith("offline:https://127.0.0.1:"):
                port = int(destination.split(":")[3].split("/")[0])
                with socket.socket() as probe:
                    probe.settimeout(.1)
                    assert probe.connect_ex(("127.0.0.1", port)) != 0
                break
    final = {"archive_sha256": assembly["sha256"], "manifest_sha256": assembly["manifest_sha256"],
             "extractions_verified": 2, "payload_files": assembly["payload_files"], "probes": probes,
             "summary": summary, "home_unchanged": True, "live_calls": 0,
             "verifier_sha256": sha(Path(__file__)), "production_qualified": False}
    (output / "verification.json").write_text(json.dumps(final, indent=2) + "\n")
    print(json.dumps(final, indent=2))


if __name__ == "__main__": main()
