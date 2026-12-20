"""Finish missing checks after the interrupted trial-1 verification."""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import socket
import subprocess
import sys

from scripts.verify_maya_r1_candidate import ROOT, check_tree, sha

BUILD = ROOT / ".codex-build"
PACKAGE = BUILD / "r1-trial-offline-20261212-candidate1"
ORIGINAL = BUILD / "r1-trial-offline-20261212-verification1"
OUTPUT = BUILD / "r1-trial-offline-20261212-resumed"
ARCHIVE_SHA = "ca32eadd40d10b677f840870b46fabc89c05c4eae1b5897057420e93ead15b14"
CASES = ("payment", "payment_restart", "beacon", "abstain", "injection", "paraphrase",
         "deny", "expiry", "read_denied", "store_failure", "missing_key", "source_changed",
         "cancel_before", "audit_before", "401", "429", "500", "malformed", "citation",
         "length", "disconnect", "slow", "cancel_after", "cancel_delivery", "audit_after",
         "terminal_fault", "budget")


def read(path):
    return json.loads(path.read_bytes())


def main(phase):
    a = read(PACKAGE / "assembly.json")
    assert sha(PACKAGE / a["archive"]) == a["sha256"] == ARCHIVE_SHA
    assert a["live_enabled"] is False
    roots = [p / a["package_root"] for p in (ORIGINAL / "Extraction 1 # portable",
                                            ORIGINAL / "Extraction 2 # relocated")]
    root = roots[0]
    checks = root / "checks"
    previous = ORIGINAL / "evidence"
    if phase == "remaining":
        OUTPUT.mkdir(exist_ok=False)
    env = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR") if k in os.environ}
    env.update(PATH=str(Path(env["SYSTEMROOT"]) / "System32"),
               PYTHONPATH=str(OUTPUT / "poison-path"), PYTHONHOME=str(OUTPUT / "poison-home"),
               HERMES_HOME=str(ORIGINAL / "untouched-home"),
               OPENAI_API_KEY="offline-environment-poison-not-a-key",
               HTTPS_PROXY="http://127.0.0.1:1", HTTP_PROXY="http://127.0.0.1:1")

    def run(label, *args, timeout=480):
        with (OUTPUT / (label + ".stdout.txt")).open("xb") as out, (OUTPUT / (label + ".stderr.txt")).open("xb") as err:
            subprocess.run([str(root / "python/python.exe"), "-I", "-B", *map(str, args)],
                           cwd=OUTPUT, env=env, stdout=out, stderr=err, timeout=timeout, check=True)
        print(label, "PASS", flush=True)

    if phase == "remaining":
        code = """import importlib.util,sys
from pathlib import Path
s = importlib.util.spec_from_file_location('checks', sys.argv[1])
m = importlib.util.module_from_spec(s)
s.loader.exec_module(m)
o = Path(sys.argv[2])
f, t = m.configure_fixture(o)
t.certificates(o / 'disposable-tls')
a = f.DurablePilotAudit(o / 'import-audit.jsonl')
try:
    records = f.seed(o, a)
finally:
    a.close()
m.save(o / 'records.json', records)
ids = {}
for case in sys.argv[3:]:
    c = f.Campaign.initialize(o / (case + '.sqlite3'))
    ids[case] = c.campaign_id
    if case == 'budget':
        for i in range(12):
            c.reserve(str(i), 'a' * 64)
m.save(o / 'campaigns.json', ids)
"""
        run("setup", "-c", code, checks / "r1_installed_checks.py", OUTPUT, *CASES[22:])
        ids = read(OUTPUT / "campaigns.json")
        for case in CASES[22:]:
            run(case, checks / "r1_installed_checks.py", "--output", OUTPUT, "--case", case,
                "--campaign", OUTPUT / (case + ".sqlite3"), "--campaign-id", ids[case])
    elif phase in {"trial", "trial-report-fault"}:
        flags = ["--report-fault"] if phase == "trial-report-fault" else []
        run(phase, checks / "check_r1_trial_native.py", "--output", OUTPUT / phase, *flags, timeout=840)
    else:
        initial = read(previous / "results.json")
        assert tuple(x["case"] for x in initial) == CASES[:22]
        rows = initial + [read(OUTPUT / c / "report.json") for c in CASES[22:]]
        assert tuple(x["case"] for x in rows) == CASES and all(x["passed"] for x in rows)
        assert rows[0]["receipts"][0]["sha256"] == rows[1]["receipts"][0]["sha256"]
        tls = read(previous / "tls-probes.json")
        slow = [read(f) for f in sorted(previous.glob("headers-*/report.json"))]
        assert len(tls) == 5 and all(x["passed"] for x in tls)
        assert len(slow) == 6 and all(x["passed"] and x["dispatch_seconds"] < 1 for x in slow)
        for label, count in (("trial", 6), ("trial-report-fault", 1)):
            d = OUTPUT / label
            assert read(d / "completed.json") == dict(cases=count, live_calls=0)
            probe = read(d / "installed-probes.json")
            assert probe["live_disabled"] and probe["key_provisioning_disabled"]
            assert probe["escaped_credential_refusals"] == 2
            reports = list(d.glob("*/report.json")) if count == 6 else [d / "report-failure.json"]
            assert len(reports) == count
            for report in reports:
                row = read(report)
                assert row["listeners_closed"] and row["receipts_joined"] and row["child_exit"] == 0
                for port in row["ports"]:
                    with closing(socket.socket()) as s:
                        s.settimeout(.15)
                        assert s.connect_ex(("127.0.0.1", port)) != 0
        assert not list(OUTPUT.rglob("*.secret"))
        for rt in roots:
            check_tree(rt, a["manifest_sha256"])
        home = ORIGINAL / "untouched-home"
        assert (home / "keep.txt").read_text() == "Do not modify this synthetic home."
        assert len(list(home.iterdir())) == 1
        final = dict(archive_sha256=ARCHIVE_SHA, manifest_sha256=a["manifest_sha256"],
                     extractions_verified=2, payload_files=a["payload_files"],
                     initial_regression_passes=22, continuation_regression_passes=5,
                     native_regression_passes=len(rows), tls_probes=len(tls),
                     slow_header_seconds=[x["dispatch_seconds"] for x in slow],
                     trial_cases=6, trial_report_faults=1, live_calls=0, live_enabled=False,
                     key_provisioning_enabled=False, production_qualified=False,
                     initial_evidence=str(ORIGINAL), continuation_driver_sha256=sha(Path(__file__)))
        with (OUTPUT / "verification.json").open("x", encoding="utf-8") as stream:
            json.dump(final, stream, indent=2)
        print(json.dumps(final, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("remaining", "trial", "trial-report-fault", "reconcile"))
    main(parser.parse_args().phase)
