"""Reconcile a stop after the bound launcher sent its synthetic TLS request."""
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import socket
import sqlite3
import subprocess
import time
import zipfile

from scripts.build_r1_l1_rehearsal import BASE, BASE_SHA, ROOT
from scripts.package_maya_reset_stage4 import safe_members
from scripts.verify_maya_r1_candidate import check_tree


def main():
    b = ROOT / ".codex-build"
    build = b / "r1-l1-bound-offline-1"
    output = b / "r1-l1-bound-offline-1-checks"
    output.mkdir()
    load = lambda p: json.loads(p.read_bytes())
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    a = load(build / "assembly.json")
    archive = build / a["archive"]
    assert sha(archive) == a["sha256"] and sha(BASE) == BASE_SHA
    with zipfile.ZipFile(archive) as z:
        safe_members(z)
        z.extractall(output / "Extracted # bound")
    package = output / "Extracted # bound" / a["package_root"]
    check_tree(package, a["manifest_sha256"])
    manifest = load(package / "manifest.json")
    assert manifest["live_enabled"] is False and manifest["key_provisioning_enabled"] is False
    assert manifest["l1_authorization"] == a["campaign"]
    campaign = Path(a["campaign"]["state_root"])
    profile = output / "profile"
    launcher = package / "checks/r1_l1_launcher.py"
    env = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR") if k in os.environ}
    env["PATH"] = str(Path(env["SYSTEMROOT"]) / "System32")

    def cmd(action, state=campaign, p=profile, rehearsal=True, flags=()):
        return [str(package / "python/python.exe"), "-I", "-B", str(launcher), action,
                "--campaign", str(state), "--profile", str(p),
                *(["--rehearse"] if rehearsal else []), *flags]

    def run(label, action, *, expect=0, reason=None, **kwargs):
        result = subprocess.run(cmd(action, **kwargs), input=b"y\n", capture_output=True,
                                cwd=output, env=env, timeout=150)
        (output / (label + ".stdout.txt")).write_bytes(result.stdout)
        (output / (label + ".stderr.txt")).write_bytes(result.stderr)
        assert result.returncode == expect, (label, result.returncode, result.stderr)
        if reason:
            assert reason.encode() in result.stderr, (label, result.stderr)
        print(label, "PASS", flush=True)

    run("disabled", "run", rehearsal=False, expect=2, reason="provider_trial_disabled")
    other = output / "other-campaign"
    run("other-refused", "initialize-campaign", state=other, expect=2,
        reason="l1_campaign_not_authorized")
    assert not other.exists()
    run("no-reinitialize", "initialize-campaign", expect=2, reason="l1_campaign_already_provisioned")
    run("profile-init", "initialize")
    observed = profile / "run/dispatch-observed.json"
    with (output / "active.stdout.txt").open("xb") as out, (output / "active.stderr.txt").open("xb") as err:
        with subprocess.Popen(cmd("run", flags=("--hold-response",)), cwd=output, env=env,
                              stdin=subprocess.PIPE, stdout=out, stderr=err) as p:
            try:
                p.stdin.write(b"y\n")
                p.stdin.flush()
                deadline = time.monotonic() + 150
                while not observed.exists():
                    assert p.poll() is None and time.monotonic() < deadline
                    time.sleep(.05)
                # The receipt is synced before the fixture closes its response.
                run("active-stop", "stop")
                assert p.wait(timeout=45) == 2
            finally:
                if p.poll() is None:
                    stop = subprocess.run(cmd("stop"), cwd=output, env=env, capture_output=True, timeout=12)
                    try:
                        p.wait(timeout=40)
                    except subprocess.TimeoutExpired:
                        p.kill()
                        p.wait(timeout=10)
    receipt = load(observed)
    report = load(profile / "run/report.json")
    result = report["result"]
    assert receipt["wire_verified"] and receipt["sha256"] == a["campaign"]["body_sha256"]
    assert report["http_attempts"] == result["dispatches"] == 1 and report["receipts"] == [receipt]
    assert result["outcome"] == "uncertain" and result["reason"] == "cancelled_after_dispatch"
    assert not result["delivery_committed"] and result["answer"] is None and not result["audit_unresolved"]
    assert report["child_stop"] == "host_stop" and report["child_exit"] is not None
    assert report["listeners_closed"] and report["receipts_joined"] and not list(profile.rglob("*.secret"))
    for port in report["ports"]:
        with closing(socket.socket()) as s:
            s.settimeout(.15)
            assert s.connect_ex(("127.0.0.1", port)) != 0
    events = [json.loads(line) for line in (profile / "run/audit.jsonl").read_text().splitlines()]
    terminal, = [e["metadata"] for e in events if e["event_type"] == "pilot.terminal_outcome"]
    assert terminal["terminal_reason"] == "cancelled_after_dispatch" and terminal["http_attempts"] == "1"
    with closing(sqlite3.connect((campaign / "campaign.sqlite3").as_uri() + "?mode=ro", uri=True)) as db:
        assert db.execute("SELECT turn,wire_hash FROM reservations").fetchall() == [
            (terminal["turn"], receipt["sha256"])]
    marker = campaign / "l1-attempt.json"
    before = sha(marker)
    run("cleanup", "cleanup")
    run("restart-refused", "run", expect=2, reason="FileExistsError")
    fresh = output / "fresh"
    run("fresh-init", "initialize", p=fresh)
    run("fresh-refused", "run", p=fresh, expect=2, reason="FileExistsError")
    assert sha(marker) == before and not (fresh / "run").exists()
    assert sha(archive) == a["sha256"] and sha(BASE) == BASE_SHA
    check_tree(package, a["manifest_sha256"])
    final = dict(archive_sha256=a["sha256"], manifest_sha256=a["manifest_sha256"],
                 campaign_id=a["campaign"]["campaign_id"], exact_loopback_receipts=1,
                 reservations=1, http_attempts=1, outcome=result["outcome"], reason=result["reason"],
                 delivery_committed=False, child_exit=report["child_exit"], listeners_closed=True,
                 dummy_removed=True, other_campaign_refused=True, restart_refused=True,
                 fresh_profile_refused=True, live_enabled=False, live_calls=0)
    (output / "verification.json").write_text(json.dumps(final, indent=2), encoding="utf-8")
    print(json.dumps(final), flush=True)


if __name__ == "__main__":
    main()
