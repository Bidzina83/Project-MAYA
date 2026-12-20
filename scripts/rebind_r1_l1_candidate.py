"""Create Candidate 3 from the reviewed Candidate 2 archive, without runtime edits."""
from contextlib import closing
from pathlib import Path
import json
import sqlite3
import zipfile
from uuid import uuid4

from scripts.build_r1_l1_rehearsal import ROOT, encoded, sha
from scripts.check_r1_l1_live_candidate import main as verify
from scripts.package_maya_reset_stage4 import safe_members
from scripts.r1_l1_launcher import binding, trial, write_json


BASE = ROOT / ".codex-build"
SOURCE_NAME = "Maya-R1-L1-Live-Candidate-2"
NAME = "Maya-R1-L1-Live-Candidate-3"
SOURCE_SHA = "bf40f77f2d28e8ab342d12adc04f2fc21f338a102eaed90933d0dac6563ab8df"
SOURCE_MANIFEST = "853fb61ac934847b52644b9e12c86ef2ee91507598a8ebc9405b5509d3b44ab8"
WIRE_SHA = "8217947f9c2268ce63f0487ecd7e3d1c7e1a2270643ffcd96d7a3a151e2fd832"
SOURCE_ID = "1ad79a8aa88e461ba763e2afb258b329"


def inventory(root):
    return {p.relative_to(root).as_posix(): sha(p.read_bytes()) if p.is_file() else None
            for p in root.rglob("*")}


def main():
    assert __debug__, "verification requires assertions"
    old = BASE / "r1-l1-live-candidate-2"
    spent = BASE / "r1-l1-live-candidate-2-state"
    output = BASE / "r1-l1-live-candidate-3"
    state = BASE / "r1-l1-live-candidate-3-state"
    evidence = BASE / "r1-l1-live-candidate-3-checks"
    assert not any(p.exists() for p in (output, state, evidence))
    source = old / (SOURCE_NAME + ".zip")
    archive = output / (NAME + ".zip")
    assert sha(source.read_bytes()) == SOURCE_SHA
    marker = json.loads((spent / "l1-attempt.json").read_bytes())
    assert marker["campaign"] == SOURCE_ID
    prior = inventory(spent)
    profile = Path(marker["profile_root"])
    assert profile.parent == BASE
    prior_evidence = inventory(profile)
    a = json.loads((old / "assembly.json").read_bytes())
    assert a["sha256"] == SOURCE_SHA and a["manifest_sha256"] == SOURCE_MANIFEST
    with zipfile.ZipFile(source) as packaged:
        prefix = SOURCE_NAME + "/"
        original = packaged.read(prefix + "manifest.json")
        assert sha(original) == SOURCE_MANIFEST
        manifest = json.loads(original)
        auth = manifest["l1_authorization"]
        assert auth == a["campaign"] and auth["campaign_id"] == SOURCE_ID
        assert auth["state_root"] == str(spent) and auth["body_sha256"] == WIRE_SHA
        assert manifest["live_enabled"] is False and manifest["key_provisioning_enabled"] is False
        files = manifest["files"]
        assert set(safe_members(packaged)) == {prefix + f for f in files} | {prefix + "manifest.json"}
        ledger_id = uuid4().hex
        assert ledger_id != SOURCE_ID
        auth.update(campaign_id=ledger_id, state_root=str(state),
                    archive_location=archive.relative_to(BASE).as_posix())
        raw = encoded(manifest)
        output.mkdir()
        with zipfile.ZipFile(archive, "x", zipfile.ZIP_DEFLATED, compresslevel=3) as dest:
            for member, digest in files.items():
                data = packaged.read(prefix + member)
                assert sha(data) == digest, member
                dest.writestr(NAME + "/" + member, data)
            dest.writestr(NAME + "/manifest.json", raw)
    with zipfile.ZipFile(archive) as packaged:
        assert set(safe_members(packaged)) == {NAME + "/" + f for f in files} | {NAME + "/manifest.json"}
        assert packaged.read(NAME + "/manifest.json") == raw
        assert all(sha(packaged.read(NAME + "/" + f)) == digest for f, digest in files.items())
    differences = {k for k in auth if auth[k] != a["campaign"][k]}
    assert differences == {"archive_location", "campaign_id", "state_root"}
    assert {**manifest, "l1_authorization": a["campaign"]} == json.loads(original)
    a.update(archive=archive.name, package_root=NAME, sha256=sha(archive.read_bytes()),
             manifest_sha256=sha(raw), campaign=auth)
    state.mkdir()
    ledger = trial.TrialCampaign.initialize(state / "campaign.sqlite3")
    with closing(sqlite3.connect(ledger.path)) as db, db:
        db.execute("PRAGMA synchronous=FULL")
        db.execute("UPDATE campaign SET id=?", (ledger_id,))
    descriptor = binding(a, auth["model"], ledger_id)
    sidecar = {"archive_sha256": a["sha256"], "manifest_sha256": a["manifest_sha256"]}
    write_json(state / "campaign.json", descriptor)
    write_json(state / "artifact.json", sidecar)
    template = json.loads((old / "approval-template.NOT-AUTHORIZED.json").read_bytes())
    assert template["decision"] == "NOT APPROVED" and template["expires_utc"] == "NOT SET"
    write_json(output / "approval-template.NOT-AUTHORIZED.json",
               {**template, **descriptor, **sidecar, "state_root": str(state)})
    write_json(output / "assembly.json", a)
    try:
        verify(3, spent_state=spent)
    finally:
        assert sha(source.read_bytes()) == SOURCE_SHA and inventory(spent) == prior
        assert inventory(profile) == prior_evidence
    write_json(evidence / "rebind-verification.json", {
        "source_sha256": SOURCE_SHA, "source_manifest_sha256": SOURCE_MANIFEST,
        "source_campaign": SOURCE_ID, "new_campaign": ledger_id,
        "identical_payload_files": len(files), "manifest_binding_changes": sorted(differences),
        "wire_sha256": WIRE_SHA, "source_campaign_and_run_evidence_unchanged": True,
    })


if __name__ == "__main__":
    main()
