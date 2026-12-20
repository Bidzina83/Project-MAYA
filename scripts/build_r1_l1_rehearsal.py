"""Assemble and read back a new rehearsal ZIP without rebuilding the runtime."""
import argparse
import base64
import csv
import hashlib
import io
import json
from pathlib import Path
import zipfile
from uuid import uuid4

from scripts.package_maya_reset_stage4 import safe_members

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".codex-build/r1-trial-offline-20261212-candidate1/Maya-R1-Trial-Offline-1.zip"
BASE_SHA = "ca32eadd40d10b677f840870b46fabc89c05c4eae1b5897057420e93ead15b14"
NAME = "Maya-R1-L1-Rehearsal-2"
CORRECTED_INPUTS = {
    "scripts/r1_l1_launcher.py": "2ffc63d69263d1025e7779f2325d6939cab972bb9ed9893d3395d69c5eb9a720",
    "src/project_maya/r1_offline_tls.py": "65b8d6cd26c122403269d42acd7d213f308b778ac39f49bcb3e511bd05c837b0",
    "src/project_maya/pilot_entry.py": "a3a87669287b9fbcf6190cc0faa5632b9ab08ad7f86abb9f7003184b2a215b62",
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def build(output, campaign_root=None, *, live_candidate=False):
    if sha(BASE.read_bytes()) != BASE_SHA:
        raise ValueError("accepted_base_changed")
    launcher = Path(__file__).with_name("r1_l1_launcher.py").read_bytes()
    receipt = ROOT / ".codex-build/r1-trial-offline-20261212-resumed/trial/payment/report.json"
    known = json.loads(receipt.read_bytes())
    if (known["result"]["sources"][0]["id"].encode() not in launcher
            or known["receipts"][0]["sha256"].encode() not in launcher):
        raise ValueError("l1_launcher_does_not_match_accepted_payment")
    manifest_binding = None
    name = NAME
    launcher_version = 2
    if campaign_root is not None:
        from scripts.r1_l1_launcher import PROVIDER_MODEL, WIRE_SHA, trial
        name = "Maya-R1-L1-Bound-Offline-1"
        launcher_version = 3
        manifest_binding = {"campaign_id": uuid4().hex, "state_root": str(campaign_root),
            "scope": "offline-rehearsal-only", "body_sha256": WIRE_SHA,
            "endpoint": trial.PROPOSED_ENDPOINT, "model": PROVIDER_MODEL}
        if live_candidate:
            name = "Maya-R1-L1-Live-Candidate-2"
            launcher_version = 5
            manifest_binding.update(scope="l1-live-candidate",
                archive_location=(output / (name + ".zip")).relative_to(campaign_root.parent).as_posix())
    additions = {
        "checks/r1_l1_launcher.py": launcher,
        "Run-R1-L1.cmd": b'@echo off\r\n"%~dp0python\\python.exe" -I -B "%~dp0checks\\r1_l1_launcher.py" %*\r\n',
        "README-L1.txt": (
            "INTERNAL L1 OFFLINE REHEARSAL. No real key or live call.\n"
            "Use an ordinary Windows terminal. Run-R1-L1.cmd accepts initialize, run, stop, or cleanup.\n"
            "Each action requires --rehearse --campaign <state-root> --profile <profile-root>.\n"
            "Use the campaign provisioned alongside the bound artifact. Never remove an attempt marker.\n"
            "Cleanup removes the local dummy credential, not the ledger or audit.\n"
        ).encode(),
        "provenance/l1-launcher.json": encoded({"base_sha256": BASE_SHA,
            "launcher_sha256": sha(launcher), "builder_sha256": sha(Path(__file__).read_bytes()),
            "launcher_version": launcher_version, "live_enabled": False,
            "reviewed_corrections": CORRECTED_INPUTS if live_candidate else {}}),
    }
    overrides = {}
    if live_candidate:
        for source, digest in CORRECTED_INPUTS.items():
            payload = (ROOT / source).read_bytes()
            if sha(payload) != digest:
                raise ValueError("reviewed_l1_source_changed:" + source)
            if source.startswith("src/"):
                overrides["python/Lib/site-packages/" + source[4:]] = payload
        additions["README-L1.txt"] = (
            "INTERNAL L1 LIVE-CAPABLE CANDIDATE, DISABLED BY DEFAULT.\n"
            "No live approval is shipped. Do not provision a key or run before review and approval.\n"
            "Keep the ZIP at its recorded location alongside the fresh campaign state.\n"
            "Only the fixed L1 synthetic request and the bound campaign are supported.\n"
        ).encode()
    output.mkdir(parents=True, exist_ok=False)
    archive = output / (name + ".zip")
    with zipfile.ZipFile(BASE) as base:
        members = safe_members(base)
        prefix = BASE.stem + "/"
        manifest = json.loads(base.read(prefix + "manifest.json"))
        files = manifest["files"]
        if set(members) != {prefix + n for n in files} | {prefix + "manifest.json"} or set(additions) & files.keys():
            raise ValueError("l1_payload_inventory")
        if overrides:
            site = "python/Lib/site-packages/"
            record, = [n for n in files if n.startswith(site + "project_maya-") and n.endswith("/RECORD")]
            rows = list(csv.reader(io.StringIO(base.read(prefix + record).decode("utf-8"))))
            seen = set()
            for row in rows:
                path = site + row[0]
                if path in overrides:
                    payload = overrides[path]
                    row[1:] = ["sha256=" + base64.urlsafe_b64encode(
                        hashlib.sha256(payload).digest()).decode().rstrip("="), str(len(payload))]
                    seen.add(path)
            if seen != overrides.keys():
                raise ValueError("l1_correction_missing_record")
            updated = io.StringIO(newline="")
            csv.writer(updated, lineterminator="\n").writerows(rows)
            overrides[record] = updated.getvalue().encode()
        with zipfile.ZipFile(archive, "x", zipfile.ZIP_DEFLATED, compresslevel=3) as out:
            for member, digest in files.items():
                data = base.read(prefix + member)
                if sha(data) != digest:
                    raise ValueError("l1_base_payload_changed")
                out.writestr(name + "/" + member, overrides.get(member, data))
            for member, data in additions.items():
                out.writestr(name + "/" + member, data)
            manifest["files"].update({name: sha(data) for name, data in {**additions, **overrides}.items()})
            manifest.update(launcher_version=str(launcher_version), live_enabled=False, key_provisioning_enabled=False)
            if manifest_binding is not None:
                manifest["l1_authorization"] = manifest_binding
            raw_manifest = encoded(manifest)
            out.writestr(name + "/manifest.json", raw_manifest)
    with zipfile.ZipFile(archive) as out:
        names = safe_members(out)
        expected = {**manifest["files"], "manifest.json": sha(raw_manifest)}
        if set(names) != {name + "/" + n for n in expected} or any(
                sha(out.read(name + "/" + n)) != h for n, h in expected.items()):
            raise ValueError("l1_archive_readback")
    assembly = {"archive": archive.name, "sha256": sha(archive.read_bytes()), "package_root": name,
                "manifest_sha256": sha(raw_manifest), "payload_files": len(manifest["files"]),
                "live_enabled": False, "base_sha256": BASE_SHA}
    if manifest_binding is not None:
        import sqlite3
        from contextlib import closing
        from scripts.r1_l1_launcher import binding, write_json
        campaign_root.mkdir(exist_ok=False)
        ledger = trial.TrialCampaign.initialize(campaign_root / "campaign.sqlite3")
        with closing(sqlite3.connect(ledger.path)) as db, db:
            db.execute("PRAGMA synchronous=FULL")
            db.execute("UPDATE campaign SET id=?", (manifest_binding["campaign_id"],))
        write_json(campaign_root / "campaign.json", binding(assembly, manifest_binding["model"],
                                                            manifest_binding["campaign_id"]))
        if live_candidate:
            write_json(campaign_root / "artifact.json", {
                "archive_sha256": assembly["sha256"], "manifest_sha256": assembly["manifest_sha256"]})
            template = {**binding(assembly, manifest_binding["model"], manifest_binding["campaign_id"]),
                "schema": "maya.r1.l1.operator-approval.v1",
                "decision": "NOT APPROVED", "archive_sha256": assembly["sha256"],
                "state_root": str(campaign_root), "max_attempts": 1, "reserve_microusd": 20000,
                "expires_utc": "NOT SET"}
            (output / "approval-template.NOT-AUTHORIZED.json").write_bytes(encoded(template))
        assembly["campaign"] = manifest_binding
    (output / "assembly.json").write_bytes(encoded(assembly))
    print(json.dumps(assembly), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--bound-campaign", type=Path)
    parser.add_argument("--live-candidate", action="store_true")
    args = parser.parse_args()
    if not args.output.resolve().is_relative_to(ROOT / ".codex-build"):
        parser.error("use a new workspace build directory")
    campaign = args.bound_campaign.resolve() if args.bound_campaign else None
    if campaign and (not campaign.is_relative_to(ROOT / ".codex-build") or campaign.exists()
                     or campaign.is_relative_to(args.output.resolve())):
        parser.error("use a separate new campaign directory in the build area")
    if args.live_candidate and (not campaign or campaign.parent != args.output.resolve().parent):
        parser.error("live candidate requires a new sibling campaign directory")
    build(args.output.resolve(), campaign, live_candidate=args.live_candidate)
