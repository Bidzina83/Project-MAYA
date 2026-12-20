"""Offline checks of the exact default-off artifact. No live approval is installed."""
from contextlib import closing
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import zipfile

from scripts.build_r1_l1_rehearsal import BASE, BASE_SHA, CORRECTED_INPUTS, ROOT
from scripts.package_maya_reset_stage4 import safe_members
from scripts.verify_maya_r1_candidate import check_tree
from scripts import r1_l1_launcher as launcher


def main(candidate=2, *, spent_state=None):
    b = ROOT / ".codex-build"
    build = b / f"r1-l1-live-candidate-{candidate}"
    out = b / f"r1-l1-live-candidate-{candidate}-checks"
    out.mkdir()
    read = lambda p: json.loads(p.read_bytes())
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    a = read(build / "assembly.json")
    archive = build / a["archive"]
    assert sha(archive) == a["sha256"] and sha(BASE) == BASE_SHA
    with zipfile.ZipFile(archive) as z:
        safe_members(z)
        z.extractall(out / "Extracted # default off")
    package = out / "Extracted # default off" / a["package_root"]
    check_tree(package, a["manifest_sha256"])
    for source, digest in CORRECTED_INPUTS.items():
        installed = ("python/Lib/site-packages/" + source[4:] if source.startswith("src/")
                     else "checks/" + Path(source).name)
        assert sha(package / installed) == digest
    manifest = read(package / "manifest.json")
    state = Path(a["campaign"]["state_root"])
    assert manifest["l1_authorization"] == a["campaign"]
    assert launcher.authorized_campaign(state, manifest) == a["campaign"]["campaign_id"]
    runtime = {"archive_sha256": a["sha256"], "manifest_sha256": a["manifest_sha256"]}
    assert read(state / "artifact.json") == runtime
    assert launcher.archive_binding(state, a, manifest) == a["sha256"]
    assert not (state / "live-approval.json").exists()
    descriptor_before = sha(state / "campaign.json")
    ledger_before = sha(state / "campaign.sqlite3")

    tests = ("missing", "unapproved", "valid", "expired", "wrong_archive", "wrong_campaign",
             "wrong_body", "wrong_model", "wrong_endpoint", "wrong_manifest", "wrong_state",
             "extra_attempt", "bool_attempt", "long_expiry", "duplicate")
    # Only a disposable directory and an in-process verifier are used for approval
    # cases; none of these records is passed to a launcher or a secret store.
    mock = out / "validator-only"
    mock.mkdir()
    binding = {**a["campaign"], "state_root": str(mock)}
    mock_manifest = {**manifest, "l1_authorization": binding}
    template = read(build / "approval-template.NOT-AUTHORIZED.json")
    assert template["decision"] == "NOT APPROVED"
    now = datetime(2026, 12, 12, tzinfo=timezone.utc)
    expires = lambda t: t.strftime("%Y-%m-%dT%H:%M:%SZ")
    changes = {"expired": {"expires_utc": expires(now)}, "wrong_archive": {"archive_sha256": "0"*64},
        "wrong_campaign": {"campaign": "other"}, "wrong_body": {"wire_sha256": "0"*64},
        "wrong_model": {"model": "other"}, "wrong_endpoint": {"endpoint": "https://example.invalid"},
        "wrong_manifest": {"manifest_sha256": "0"*64}, "wrong_state": {"state_root": str(state)},
        "extra_attempt": {"max_attempts": 2}, "bool_attempt": {"max_attempts": True},
        "long_expiry": {"expires_utc": expires(now + timedelta(hours=2))}}
    file = mock / "live-approval.json"
    for case in tests:
        if case != "missing":
            value = {**template, "decision": "approve-one-live-L1", "state_root": str(mock),
                     "expires_utc": expires(now + timedelta(minutes=15)), **changes.get(case, {})}
            if case == "unapproved":
                value["decision"] = "NOT APPROVED"
            raw = json.dumps(value)
            file.write_text(('{"decision":"deny",' + raw[1:]) if case == "duplicate" else raw)
        try:
            launcher.verify_live_approval(mock, runtime, mock_manifest, now=now)
        except launcher.GateError as error:
            assert case != "valid" and error.code == "l1_live_approval_required", case
        else:
            assert case == "valid", case
    file.unlink()

    py = package / "python/python.exe"
    script = package / "checks/r1_l1_launcher.py"
    profile = out / "unused-profile"
    env = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR") if k in os.environ}
    env["PATH"] = str(Path(env["SYSTEMROOT"]) / "System32")
    # Escalate any unexpected DNS, connection, or child launch into a failed
    # test; the wrapper never sets an approval or supplies credential input.
    guard = """import platform,runpy,sys
platform.system()
def guard(event,args):
    if event in {'socket.getaddrinfo','socket.connect','subprocess.Popen'}:
        raise RuntimeError('unexpected_network_or_child')
sys.addaudithook(guard)
sys.argv=sys.argv[1:]
runpy.run_path(sys.argv[0],run_name='__main__')
"""
    refusals = [
            ("default-off", "run", [], state, "provider_trial_disabled"),
            ("wrong-campaign", "run", ["--live"], out / "other", "l1_campaign_not_authorized"),
            ("no-approval-run", "run", ["--live"], state, "l1_live_approval_required"),
            ("no-approval-provision", "provision", ["--live"], state, "l1_live_approval_required"),
            ("fixture-disabled", "run", ["--rehearse"], state, "provider_trial_disabled")]
    if spent_state is not None:
        refusals.append(("spent-campaign", "run", ["--live"], spent_state, "l1_campaign_not_authorized"))
    for label, action, mode, target, reason in refusals:
        result = subprocess.run([str(py), "-I", "-B", "-c", guard, str(script), action,
            "--campaign", str(target), "--profile", str(profile), *mode],
            stdin=subprocess.DEVNULL, capture_output=True, cwd=out, env=env, timeout=150)
        (out / (label + ".stderr.txt")).write_bytes(result.stderr)
        assert result.returncode == 2 and reason.encode() in result.stderr, (label, result.stderr)
        print(label, "PASS", flush=True)
    probe = ROOT / "scripts/probe_r1_l1_packaged_corrections.py"
    with (out / "corrections.stdout.txt").open("xb") as stdout, (out / "corrections.stderr.txt").open("xb") as stderr:
        subprocess.run([str(py), "-I", "-B", str(probe), str(package), str(out / "correction-cases")],
                       cwd=out, env=env, stdout=stdout, stderr=stderr, check=True, timeout=120)
    corrections = read(out / "correction-cases/verification.json")
    assert corrections == {"send_boundary_cases": 4, "report_failure_cases": 3, "live_calls": 0}
    assert not profile.exists() and not (state / "secrets").exists()
    assert set(p.name for p in state.iterdir()) == {"artifact.json", "campaign.json", "campaign.sqlite3"}
    assert sha(state / "campaign.json") == descriptor_before and sha(state / "campaign.sqlite3") == ledger_before
    with closing(sqlite3.connect((state / "campaign.sqlite3").as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        assert db.execute("SELECT count(*) FROM reservations").fetchone() == (0,)
    check_tree(package, a["manifest_sha256"])
    assert sha(archive) == a["sha256"]
    final = {**{k:a[k] for k in ("sha256", "manifest_sha256", "payload_files")},
             "campaign": a["campaign"]["campaign_id"], "approval_validator_cases": len(tests),
             "installed_refusals": len(refusals), "approval_installed": False, "reservations": 0,
             "live_calls": 0, "real_key_provisioned": False, "extracted_corrections": corrections,
             "correction_probe_sha256": sha(probe)}
    (out / "verification.json").write_text(json.dumps(final, indent=2), encoding="utf-8")
    print(json.dumps(final), flush=True)


if __name__ == "__main__":
    main()
