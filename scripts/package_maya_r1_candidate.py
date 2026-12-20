"""Assemble a new offline-only candidate from verified, cached inputs; no downloads."""
import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

from scripts.package_maya_reset_stage4 import safe_members, sha, wheel_info, TOOLING

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".codex-build/reset-stage4-packaging-20261211"
ACCEPTED = ROOT / ".codex-build/r1-amended-offline-20261211-final"
TOKENIZER = ROOT / ".codex-build/r1-tokenizer-0.12.0-verified"
BASE_SHA = "636d3edbce8524f85b7dc5b649106eb228dd9056039c977c5abf8e849478f7ca"
OWNER = ROOT / ".codex-build/r1-owner-deadline-20261212-source"
VERSION = "0.0.0+r1.offline.tls.3"
TRIAL_VERSION = "0.0.0+r1.trial.offline.1"
NOTICE_FILES = ("setup.py", "setup.cfg", "pyproject.toml", "MAYA-PROPRIETARY-NOTICE.txt")


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def verify_trial_source():
    from project_maya.r1_provider_trial import LIVE_TRIAL_ENABLED
    if LIVE_TRIAL_ENABLED is not False:
        raise ValueError("trial_not_disabled")
    evidence = (
        ("r1-trial-corrected-native-20261212", 6,
         "251e36f6263498b07ae2a667220593763b7b6f9bc18bed5f2626686962bc582c",
         "45772ad7a86d6685b55320e4212fdc50941e61c48b2c72598beaff70a55ccc2e"),
        ("r1-trial-report-fix-20261212", 1,
         "32b62ed18bf87fd7fe55426f392769965bfd0d31ed86b222b1bbfc74aab9b7ac",
         "741712df4550ff3ae3b73e2d45652c9b7721e38131863d4f056cde7735e01737"),
    )
    inputs = {}
    for name, cases, freeze_hash, results_hash in evidence:
        path = ROOT / ".codex-build" / name
        if (sha(path / "freeze.json") != freeze_hash or sha(path / "results.json") != results_hash
                or json.loads((path / "completed.json").read_bytes()) != {"cases": cases, "live_calls": 0}):
            raise ValueError("trial_evidence_changed:" + name)
        inputs.update(json.loads((path / "freeze.json").read_bytes())["inputs"])
    # Build only the accepted runtime inventory and take all other app assets from
    # the frozen candidate through the exact wheel-to-candidate comparison below.
    for name, digest in inputs.items():
        # The installed runner has packaging-only path/probe additions; the
        # accepted runtime and original fixture must still match byte for byte.
        if name == "scripts/check_r1_trial_native.py":
            continue
        if sha(ROOT / name) != digest:
            raise ValueError("accepted_trial_input_changed:" + name)
    expected = {n for n in inputs if n.startswith("src/project_maya/") and n.endswith(".py")}
    if expected != {p.relative_to(ROOT).as_posix() for p in (ROOT / "src/project_maya").rglob("*.py")
                    if "__pycache__" not in p.parts}:
        raise ValueError("trial_runtime_inventory_changed")
    accepted = json.loads((ACCEPTED / "freeze.json").read_bytes())["sources"]
    for name in NOTICE_FILES:
        if name in accepted and sha(ROOT / name) != accepted[name]:
            raise ValueError("trial_build_metadata_changed:" + name)
    build_inputs = {name: sha(ROOT / name) for name in (*NOTICE_FILES,
        "scripts/check_r1_trial_native.py", "scripts/package_maya_r1_candidate.py",
        "scripts/package_maya_reset_stage4.py", "scripts/r1_installed_checks.py",
        "scripts/r1_installed_deadline.py", "scripts/r1_deadline_load.py",
        "scripts/verify_maya_r1_candidate.py")}
    return {"accepted_source_inputs": inputs, "accepted_evidence": evidence,
            "build_inputs": build_inputs}


def assemble(output, *, trial=False):
    from project_maya.r1_token_envelope import LocalTokenizer
    LocalTokenizer(TOKENIZER).verify()
    from scripts.qualify_r1_packaging import verify
    verify_source = verify_trial_source if trial else verify
    qualified = verify_source()
    version = TRIAL_VERSION if trial else VERSION
    package_name = "Maya-R1-Trial-Offline-1" if trial else "Maya-R1-Offline-TLS-3"
    accepted = json.loads((ACCEPTED / "freeze.json").read_bytes())
    owner = json.loads((OWNER / "freeze.json").read_bytes())
    for name, digest in (() if trial else accepted["sources"].items()):
        if name.startswith("src/"):
            digest = owner["inputs"].get(name, digest)
        if name.startswith(("src/", "setup.", "pyproject.")) and sha(ROOT / name) != digest:
            raise ValueError("accepted_r1_input_changed:" + name)
    for name, digest in (() if trial else owner["inputs"].items()):
        if name.startswith("src/") and sha(ROOT / name) != digest:
            raise ValueError("accepted_owner_runtime_changed:" + name)
    base_archive = BASE / "Maya-Reset-Pilot-Internal.zip"
    if sha(base_archive) != BASE_SHA:
        raise ValueError("base_archive_changed")
    output.mkdir(parents=True, exist_ok=False)
    source = output / "source"
    shutil.copytree(ROOT / "src", source / "src", ignore=shutil.ignore_patterns("__pycache__", "*.egg-info"))
    for name in NOTICE_FILES:
        shutil.copyfile(ROOT / name, source / name)
    wheels = output / "wheels"
    wheels.mkdir()
    env = {k: v for k, v in os.environ.items() if k in {"SYSTEMROOT", "WINDIR", "PATH"}}
    env.update(PROJECT_MAYA_BUILD_VERSION=version, PIP_NO_INDEX="1", PIP_CONFIG_FILE=os.devnull)
    built = subprocess.run([str(TOOLING), "-m", "pip", "wheel", "--no-index", "--no-deps",
        "--no-build-isolation", "--no-cache-dir", "--wheel-dir", str(wheels), str(source)],
        env=env, cwd=output, capture_output=True, timeout=180)
    (output / "build.stdout.txt").write_bytes(built.stdout)
    (output / "build.stderr.txt").write_bytes(built.stderr)
    if built.returncode:
        raise RuntimeError("offline_wheel_build_failed")
    wheel = next(wheels.glob("project_maya-*.whl"))
    info = wheel_info(wheel)
    old_inputs = json.loads((BASE / "inputs.json").read_bytes())
    old_maya = next(row for row in old_inputs["wheels"] if row["name"] == "project-maya")
    if info["requires"] != old_maya["requires"] or info["license_metadata"] != "Proprietary":
        raise ValueError("unexpected_dependency_or_license_change")
    stage = output / "staging" / package_name
    stage.mkdir(parents=True)
    with zipfile.ZipFile(base_archive) as archive:
        names = safe_members(archive)
        manifest = json.loads(archive.read("Maya-Reset-Pilot/manifest.json"))
        if {"Maya-Reset-Pilot/" + n for n in manifest["files"]} | {"Maya-Reset-Pilot/manifest.json"} != set(names):
            raise ValueError("base_inventory")
        for name, digest in manifest["files"].items():
            raw = archive.read("Maya-Reset-Pilot/" + name)
            if hashlib.sha256(raw).hexdigest() != digest:
                raise ValueError("base_member_changed")
            # Replace Maya only. Retain every non-Maya runtime/dependency byte.
            if (name.startswith("python/Lib/site-packages/project_maya/")
                    or name.startswith("python/Lib/site-packages/project_maya-")):
                continue
            target = stage / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
    libraries = stage / "python/Lib/site-packages"
    with zipfile.ZipFile(wheel) as archive:
        for name in safe_members(archive):
            if name.endswith("/"):
                continue
            target = libraries / name
            if target.exists():
                raise ValueError("wheel_collision")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(archive.read(name))
    if trial:
        frozen = ROOT / ".codex-build/r1-installed-tls-20261212-candidate3/Maya-R1-Offline-TLS-3.zip"
        if sha(frozen) != "9433578697c67321f5c918c3f186379d0189e919bfe3723e65c8707cc3925f26":
            raise ValueError("preserved_candidate_changed")
        with zipfile.ZipFile(frozen) as baseline:
            prefix = "Maya-R1-Offline-TLS-3/python/Lib/site-packages/"
            old = {n.removeprefix(prefix): hashlib.sha256(baseline.read(n)).hexdigest()
                   for n in baseline.namelist() if n.startswith(prefix + "project_maya/")}
        local = {p.relative_to(libraries).as_posix(): sha(p) for p in (libraries / "project_maya").rglob("*")
                 if p.is_file()}
        frozen_runtime = qualified["accepted_source_inputs"]
        expected = {**old, **{n.removeprefix("src/"): h for n, h in frozen_runtime.items()
                              if n.startswith("src/project_maya/")}}
        other = {p.relative_to(libraries).as_posix(): sha(p) for p in libraries.rglob("*")
                 if p.is_file() and not p.relative_to(libraries).parts[0].endswith(".dist-info")
                 and not p.is_relative_to(libraries / "project_maya")}
        with zipfile.ZipFile(wheel) as built_wheel, zipfile.ZipFile(frozen) as baseline:
            for name in safe_members(built_wheel):
                top = name.split("/", 1)[0]
                if top != "project_maya" and not top.endswith(".dist-info") and not name.endswith("/"):
                    if (prefix + name not in baseline.namelist() or
                            other[name] != hashlib.sha256(baseline.read(prefix + name)).hexdigest()):
                        raise ValueError("trial_wheel_legacy_payload_changed:" + name)
        if local != expected:
            raise ValueError("trial_wheel_runtime_mismatch")
    shutil.copytree(TOKENIZER, stage / "r1-tokenizer", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    checks = stage / "checks"
    checks.mkdir()
    # Reuse the accepted 27-case fixture verbatim, not a second agent loop.
    for name in ("accept_maya_r1_offline.py", "r1_installed_checks.py", "r1_tls_fixture.py",
                 "r1_installed_deadline.py", "r1_deadline_load.py"):
        shutil.copyfile(ROOT / "scripts" / name, checks / name)
    if trial:
        shutil.copyfile(ROOT / "scripts/check_r1_trial_native.py", checks / "check_r1_trial_native.py")
        (stage / "Run-R1-Trial-Checks.cmd").write_bytes(
            b'@echo off\r\n"%~dp0python\\python.exe" -I -B "%~dp0checks\\check_r1_trial_native.py" %*\r\n')
    notices = stage / "notices"
    save(notices / "r1-tokenizer-components.json", json.loads((TOKENIZER / "manifest.json").read_bytes())["components"])
    save(notices / "components.json", [r for r in old_inputs["wheels"] if r["name"] != "project-maya"]
         + [{"file": wheel.name, "sha256": sha(wheel), "origin": "local_source_build", **info}])
    with zipfile.ZipFile(wheel) as archive:
        for name in info["notices"]:
            target = notices / "r1-maya" / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(archive.read(name))
    # The base launcher remains explicitly synthetic; add a separate readiness entry.
    (stage / "Run-R1-Offline-Checks.cmd").write_bytes(
        b'@echo off\r\n"%~dp0python\\python.exe" -I -B "%~dp0checks\\r1_installed_checks.py" %*\r\n')
    (stage / "README-R1.txt").write_text(
        ("INTERNAL TRIAL CANDIDATE - live execution and key provisioning disabled.\n" if trial else
         "INTERNAL OFFLINE TLS READINESS CANDIDATE - not production or a live provider client.\n") +
        ("Run Run-R1-Trial-Checks.cmd --output <new-folder-outside-package> for trial checks.\n" if trial else "") +
        "Run Run-R1-Offline-Checks.cmd --output <new-folder-outside-package>.\n"
        "Checks auto-approve finite synthetic fixtures only; no real key or model calls.\n"
        "One trusted Windows user; no containment or tamper-proof audit.\n"
        "The original Start-Maya.cmd remains the older synthetic pilot, not R1.\n"
        "provenance/r1-inputs.json is authoritative for this candidate; inherited inputs.json/requirements.lock describe the base only.\n"
        "No certificates are installed in Windows trust stores. Disposable test keys stay in the test output.\n"
        "Tokenizer notices are in r1-tokenizer/vendor/*dist-info/licenses and notices/r1-tokenizer-components.json.\n"
        "Redistribution, customer terms, clean-machine and production qualification remain unapproved.\n", encoding="ascii")
    provenance = {"schema": "maya.r1.offline.installed-inputs.v1", "candidate_version": version,
        "base_archive_sha256": BASE_SHA, "base_inputs_sha256": sha(BASE / "inputs.json"),
        "accepted_r1_freeze_sha256": sha(ACCEPTED / "freeze.json"),
        "accepted_owner_freeze_sha256": sha(OWNER / "freeze.json"),
        "packaging_qualification_freeze": qualified,
        "maya_wheel": {"sha256": sha(wheel), **info},
        "tokenizer_manifest_sha256": sha(TOKENIZER / "manifest.json"),
        "unchanged_base_dependencies": [r for r in old_inputs["wheels"] if r["name"] != "project-maya"],
        "source_inputs": {p.relative_to(ROOT).as_posix(): sha(p) for p in [
            ROOT / "setup.py", ROOT / "setup.cfg", ROOT / "pyproject.toml",
            ROOT / "scripts/package_maya_r1_candidate.py", ROOT / "scripts/r1_installed_checks.py",
            ROOT / "scripts/r1_tls_fixture.py", ROOT / "tests/test_r1_offline_tls.py",
            ROOT / "scripts/r1_installed_deadline.py", ROOT / "scripts/r1_deadline_load.py",
            ROOT / "tests/test_r1_deadline_load.py", ROOT / "tests/test_r1_owner_deadline.py",
            *sorted((ROOT / "src/project_maya").rglob("*.py")), ROOT / "src/project_maya/r1_system_instruction.txt"]},
        "live_enabled": False, "production_qualified": False, "redistribution_approved": False}
    if trial:
        provenance["trial_checks_sha256"] = sha(checks / "check_r1_trial_native.py")
        provenance["key_provisioning_enabled"] = False
    save(stage / "provenance/r1-inputs.json", provenance)
    save(output / "inputs.json", provenance)
    members = {p.relative_to(stage).as_posix(): sha(p) for p in sorted(stage.rglob("*")) if p.is_file()}
    save(stage / "manifest.json", {"schema": "maya.r1.offline.installed.v1", "files": members,
        "version": version, "live_enabled": False, "production_qualified": False,
        "redistribution_approved": False, "clean_windows_qualified": False})
    if verify_source() != qualified:
        raise ValueError("packaging_inputs_changed")
    target = output / (package_name + ".zip")
    with zipfile.ZipFile(target, "x", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for file in sorted(stage.rglob("*")):
            if file.is_file(): archive.write(file, stage.name + "/" + file.relative_to(stage).as_posix())
    with zipfile.ZipFile(target) as archive:
        safe_members(archive)
        expected = {**members, "manifest.json": sha(stage / "manifest.json")}
        if set(archive.namelist()) != {stage.name + "/" + name for name in expected}:
            raise ValueError("candidate_archive_inventory")
        for name, digest in expected.items():
            if hashlib.sha256(archive.read(stage.name + "/" + name)).hexdigest() != digest:
                raise ValueError("candidate_archive_readback")
    save(output / "assembly.json", {"archive": target.name, "package_root": stage.name, "sha256": sha(target),
        "manifest_sha256": sha(stage / "manifest.json"), "payload_files": len(members),
        "live_enabled": False, "production_qualified": False, "extracted_verification_complete": False,
        "trial_candidate": trial})
    print(target, sha(target), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--trial", action="store_true")
    args = parser.parse_args()
    output = args.output.resolve()
    if not output.is_relative_to(ROOT / ".codex-build"):
        parser.error("output must be a new workspace build directory")
    assemble(output, trial=args.trial)
