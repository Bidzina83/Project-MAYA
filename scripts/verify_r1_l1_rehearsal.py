"""Check the extracted L1 launcher, including interrupted-turn recovery."""
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import time
import zipfile

from scripts.build_r1_l1_rehearsal import ROOT, NAME, BASE, BASE_SHA
from scripts.package_maya_reset_stage4 import safe_members
from scripts.verify_maya_r1_candidate import check_tree


def main():
    build = ROOT / ".codex-build/r1-l1-rehearsal-20261212-v2"
    output = ROOT / ".codex-build/r1-l1-rehearsal-20261212-v2-checks"
    output.mkdir()
    a = json.loads((build / "assembly.json").read_bytes())
    archive = build / a["archive"]
    hashfile = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    assert hashfile(archive) == a["sha256"] and hashfile(BASE) == BASE_SHA
    with zipfile.ZipFile(archive) as z:
        safe_members(z)
        z.extractall(output / "Extracted # rehearsal")
    package = output / "Extracted # rehearsal" / NAME
    check_tree(package, a["manifest_sha256"])
    py = package / "python/python.exe"
    launcher = package / "checks/r1_l1_launcher.py"
    env = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR", "PATH") if k in os.environ}
    env.update(OPENAI_API_KEY="synthetic-environment-canary", PYTHONPATH=str(output / "untrusted-path"))

    def command(action, profile, offline=True):
        return [str(py), "-I", "-B", str(launcher), action, "--profile", str(profile),
                *(["--rehearse"] if offline else [])]

    def run(label, action, profile, *, data=None, code=0, offline=True):
        result = subprocess.run(command(action, profile, offline), input=data, cwd=output,
                                env=env, capture_output=True, timeout=150)
        (output / (label + ".stdout.txt")).write_bytes(result.stdout)
        (output / (label + ".stderr.txt")).write_bytes(result.stderr)
        assert result.returncode == code, (label, result.returncode)
        return result

    disabled = output / "disabled"
    assert b"provider_trial_disabled" in run("disabled", "initialize", disabled, code=2, offline=False).stderr
    assert not disabled.exists()
    outcomes = {}
    for label, data, count, reason in (
        ("deny", b"n\n", 0, "operator_denied"),
        ("approve", b"y\n", 1, "completed"),
    ):
        profile = output / label
        run(label + "-init", "initialize", profile)
        run(label, "run", profile, data=data)
        report = json.loads((profile / "run/report.json").read_bytes())
        result = report["result"]
        assert result["reason"] == reason and report["http_attempts"] == count
        assert result["dispatches"] == count and result["delivery_committed"] == bool(count)
        assert report["receipts_joined"] and report["listeners_closed"] and report["child_exit"] == 0
        assert not list(profile.rglob("*.secret"))
        with closing(sqlite3.connect((profile / "campaign.sqlite3").as_uri() + "?mode=ro", uri=True)) as db:
            assert db.execute("SELECT count(*) FROM reservations").fetchone() == (count,)
        marker = hashfile(profile / "l1-attempt.json")
        run(label + "-replay", "run", profile, data=b"y\n", code=2)
        run(label + "-reinit", "initialize", profile, code=2)
        run(label + "-cleanup", "cleanup", profile)
        assert hashfile(profile / "l1-attempt.json") == marker
        outcomes[label] = reason
        print(label, "PASS", flush=True)

    profile = output / "expiry"
    run("expiry-init", "initialize", profile)
    with (output / "expiry.stdout.txt").open("xb") as out, (output / "expiry.stderr.txt").open("xb") as err:
        with subprocess.Popen(command("run", profile), cwd=output, env=env, stdin=subprocess.PIPE,
                              stdout=out, stderr=err) as process:
            try:
                assert process.wait(timeout=150) == 0
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait(timeout=10)
    report = json.loads((profile / "run/report.json").read_bytes())
    assert report["result"]["reason"] == "approval_expired" and report["http_attempts"] == 0
    assert report["listeners_closed"] and not list(profile.rglob("*.secret"))
    outcomes["expiry"] = "approval_expired"
    print("expiry PASS", flush=True)

    # An interrupted setup can leave a marker and a dummy blob. Seed those
    # states directly without orphaning a native subprocess on purpose.
    profile = output / "recovery"
    run("recovery-init", "initialize", profile)
    import importlib.util
    spec = importlib.util.spec_from_file_location("l1_review", ROOT / "scripts/r1_l1_launcher.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    runtime = {"manifest_sha256": a["manifest_sha256"]}
    model = json.loads((profile / "profile.json").read_bytes())["model"]
    module.claim(profile, runtime, model)
    store = module.WindowsDPAPISecretStore(profile / "secrets")
    store.write(module.trial.TRIAL_REF, module.DUMMY)
    with module.own_profile(profile):
        run("cleanup-while-owned", "cleanup", profile, code=2)
    assert store.contains(module.trial.TRIAL_REF)
    run("recovery-cleanup", "cleanup", profile)
    assert not store.contains(module.trial.TRIAL_REF)
    run("recovery-replay", "run", profile, data=b"y\n", code=2)
    assert (profile / "l1-attempt.json").is_file() and (profile / "campaign.sqlite3").is_file()
    check_tree(package, a["manifest_sha256"])
    assert hashfile(archive) == a["sha256"] and hashfile(BASE) == BASE_SHA
    final = dict(archive_sha256=a["sha256"], manifest_sha256=a["manifest_sha256"], outcomes=outcomes,
                 disabled_refusal=True, restart_refusal=True, synthetic_recovery=True,
                 live_enabled=False, live_calls=0, real_key_provisioned=False)
    (output / "verification.json").write_text(json.dumps(final, indent=2))
    print(json.dumps(final), flush=True)


if __name__ == "__main__":
    main()
