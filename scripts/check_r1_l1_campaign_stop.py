"""Offline acceptance for campaign sharing and cooperative active stop."""
import hashlib
import json
import os
from pathlib import Path
import socket
import sqlite3
import subprocess
import time
import zipfile
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor

from scripts.build_r1_l1_rehearsal import BASE, BASE_SHA, ROOT
from scripts.package_maya_reset_stage4 import safe_members
from scripts.verify_maya_r1_candidate import check_tree


def main():
    output = ROOT / ".codex-build/r1-l1-campaign-stop-20261212-corrected"
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    assert sha(BASE) == BASE_SHA
    source = ROOT / "scripts/r1_l1_launcher.py"
    source_sha = sha(source)
    output.mkdir(exist_ok=False)
    with zipfile.ZipFile(BASE) as z:
        safe_members(z)
        z.extractall(output / "Offline test extraction")
    package = output / "Offline test extraction" / BASE.stem
    manifest_path = package / "manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    launcher = package / "checks/r1_l1_launcher.py"
    launcher.write_bytes(source.read_bytes())
    manifest["files"]["checks/r1_l1_launcher.py"] = source_sha
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    manifest_sha = sha(manifest_path)
    check_tree(package, manifest_sha)
    python = package / "python/python.exe"
    env = {key: os.environ[key] for key in ("SYSTEMROOT", "WINDIR") if key in os.environ}
    env["PATH"] = str(Path(env["SYSTEMROOT"]) / "System32")

    def argv(action, campaign, profile=None, offline=True):
        return [str(python), "-I", "-B", str(launcher), action,
                "--campaign", str(campaign), *(["--profile", str(profile)] if profile else []),
                *(["--rehearse"] if offline else [])]

    def run(label, action, campaign, profile=None, *, expect=0, offline=True, data=b""):
        result = subprocess.run(argv(action, campaign, profile, offline), input=data, env=env,
                                cwd=output, timeout=150, capture_output=True)
        (output / (label + ".stdout.txt")).write_bytes(result.stdout)
        (output / (label + ".stderr.txt")).write_bytes(result.stderr)
        assert result.returncode == expect, (label, result.returncode, result.stderr)
        return result

    campaign = output / "campaign"
    first, second, fresh = [output / name for name in ("first", "second", "fresh")]
    assert b"provider_trial_disabled" in run("disabled", "initialize-campaign", campaign,
                                            expect=2, offline=False).stderr
    assert not campaign.exists()
    run("init-campaign", "initialize-campaign", campaign)
    with ThreadPoolExecutor(max_workers=2) as pool:
        tasks = [pool.submit(run, p.name + "-init", "initialize", campaign, p) for p in (first, second)]
        for task in tasks:
            task.result()
    marker = campaign / "l1-attempt.json"
    processes = []
    with (
        (output / "race-first.stdout.txt").open("xb") as out1,
        (output / "race-second.stdout.txt").open("xb") as out2,
        (output / "race-first.stderr.txt").open("xb") as err1,
        (output / "race-second.stderr.txt").open("xb") as err2,
    ):
        try:
            for profile, out, err in ((first, out1, err1), (second, out2, err2)):
                processes.append(subprocess.Popen(argv("run", campaign, profile), stdin=subprocess.PIPE,
                    stdout=out, stderr=err, cwd=output, env=env))
            start_deadline = time.monotonic() + 150
            while True:
                for profile in (first, second):
                    log = output / ("race-" + profile.name + ".stdout.txt")
                    if b"Type y to approve" in log.read_bytes():
                        winner = profile
                        break
                else:
                    assert time.monotonic() < start_deadline and any(p.poll() is None for p in processes)
                    time.sleep(.05)
                    continue
                break
            active = processes[(first, second).index(winner)]
            assert active.poll() is None and list(winner.rglob("*.secret"))
            token = json.loads(marker.read_bytes())
            assert token["profile_root"] == str(winner)
            loser = processes[1 - (first, second).index(winner)]
            # Use the real stop entry point, not a force-kill or simulated state.
            run("active-stop", "stop", campaign, winner)
            assert active.wait(timeout=45) == 2 and loser.wait(timeout=45) == 2
        finally:
            for process in processes:
                if process.poll() is None:
                    process.kill()
                    process.wait(timeout=10)
                process.stdin.close()
    report = json.loads((winner / "run/report.json").read_bytes())
    assert report["child_stop"] == "host_stop" and report["child_exit"] is not None
    assert report["result"]["reason"] == "cancelled"
    assert report["http_attempts"] == report["result"]["dispatches"] == 0 and not report["receipts"]
    assert not report["result"]["delivery_committed"] and report["listeners_closed"]
    for port in report["ports"]:
        with closing(socket.socket()) as sock:
            sock.settimeout(.15)
            assert sock.connect_ex(("127.0.0.1", port)) != 0
    assert not list(winner.rglob("*.secret"))
    with closing(sqlite3.connect((campaign / "campaign.sqlite3").resolve().as_uri() + "?mode=ro", uri=True)) as db:
        assert db.execute("SELECT count(*) FROM reservations").fetchone() == (0,)
    terminal = [e for e in map(json.loads, (winner / "run/audit.jsonl").read_text().splitlines())
                if e["event_type"] == "pilot.terminal_outcome"]
    assert len(terminal) == 1 and terminal[0]["metadata"]["terminal_reason"] == "cancelled"
    marker_sha = sha(marker)
    print("Active stop and concurrent claim PASS", flush=True)
    run("cleanup", "cleanup", campaign, winner)
    run("fresh-init", "initialize", campaign, fresh)
    run("fresh-refusal", "run", campaign, fresh, expect=2, data=b"y\n")
    run("restart-refusal", "run", campaign, winner, expect=2, data=b"y\n")
    run("campaign-reinit-refusal", "initialize-campaign", campaign, expect=2)
    assert not (fresh / "run").exists() and sha(marker) == marker_sha
    check_tree(package, manifest_sha)
    assert sha(source) == source_sha and sha(BASE) == BASE_SHA
    result = dict(launcher_sha256=source_sha, test_manifest_sha256=manifest_sha,
                  active_stop=True, child_exit_observed=True, terminal_cancelled=True,
                  listeners_closed=True, dummy_credential_removed=True, reservations=0,
                  concurrent_refusal=True, fresh_profile_refusal=True, restart_refusal=True,
                  campaign_reinit_refusal=True, live_enabled=False, live_calls=0)
    (output / "verification.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
