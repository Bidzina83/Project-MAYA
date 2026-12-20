"""Assemble and qualify one default-off Beacon candidate from the frozen L2 capsule."""
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path
import zipfile

import check_r1_l3_offline as baseline
from package_r1_l2_default_off import expected_members
import r1_l3_live_launcher as launcher


entry, evidence = baseline.entry, baseline.evidence
BASE = baseline.BASE
STEM = "r1-l3-live-candidate-1"
NAME = "Maya-R1-L3-Live-Candidate-1"
OUT, STATE, MEMORY, CHECKS = (BASE / (STEM + suffix) for suffix in ("", "-state", "-memory", "-checks"))
BASE_BINDING = BASE / baseline.STEM / "binding.json"
BASE_PIN = "92cdbf9928d060206ffbe7c1f56a55c2188a48087931844fa116d41183d724ef"
SOURCES = {
    "r1_l2_entry.py": "60d8af666cdd8177d8e043d8f62fcd62c3d6745ad4484ecd60ea0dd07ecdae36",
    "r1_l2_live_launcher.py": "90811c2f94049adc99771e7639a29ab7fe2c690802a9c1d4fc46f48f4f561c41",
    "r1_l2_packaged_launcher.py": "07e62049257ea50b16c581e9aa637bbca12f26d2958358ac60666af4080cc9f0",
    "r1_l3_live_launcher.py": "2b53ee0691dcfb5628a3faa2696b09f73cc4733942e5483428f299a2166c4c99",
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def assemble():
    assert entry.digest(BASE_BINDING) == BASE_PIN
    frozen = evidence.read(BASE_BINDING)
    old_scope = frozen["scope"]
    base_archive = Path(frozen["archive"])
    _, l1 = entry.verified_inputs(baseline.PACKAGE, base_archive, frozen["archive_sha256"],
                                 frozen["manifest_sha256"], evidence.SPENT[1])
    l2_state = Path(old_scope["state_root"])
    prior = launcher.verify_l2_debit(l2_state, l1)
    snapshot_hashes = old_scope["snapshot"]["files"]
    assert entry.memory_hashes(baseline.SNAPSHOT) == snapshot_hashes
    correction = baseline.OUT.with_name(baseline.OUT.name + "-correction")
    accepted = evidence.read(correction / "verification.json")
    assert accepted["wire_sha256"] == launcher.WIRE and not accepted["activation_written"]
    assert accepted["provider_calls"] == accepted["keys_created"] == 0
    assert accepted["snapshot_layouts_accepted"] == {
        "siblings": True, "same": False, "snapshot-ancestor": False, "snapshot-descendant": False}
    result = accepted["cases"]["post-connect-expiry"]
    assert result["reason"] == "approval_expired" and result["dispatches"] == 1 and result["attempts"] == 0
    payload = {}
    for name, expected in SOURCES.items():
        data = Path(__file__).with_name(name).read_bytes()
        assert sha(data) == expected, name
        payload["checks/" + name] = data

    for directory in (OUT, STATE, MEMORY, CHECKS):
        directory.mkdir()
    for name in snapshot_hashes:
        shutil.copyfile(baseline.SNAPSHOT / name, MEMORY / name)
    assert entry.memory_hashes(MEMORY) == snapshot_hashes
    campaign = entry.trial.TrialCampaign.initialize(STATE / "campaign.sqlite3")
    assert campaign.campaign_id not in {prior["campaign"], prior["l1_campaign"]}
    archive = OUT / (NAME + ".zip")
    scope = {"case": "L3", "campaign": campaign.campaign_id, "state_root": str(STATE),
             "archive": str(archive), "l1_state": str(evidence.SPENT[1]), "l2_state": str(l2_state),
             "snapshot": {"path": str(MEMORY), "files": snapshot_hashes}, "prior": prior}
    prefix = baseline.PACKAGE.name + "/"
    with zipfile.ZipFile(base_archive) as source:
        manifest = entry.strict_json(source.read(prefix + "manifest.json"))
        old_files = manifest["files"]
        expected_members(source, {prefix + n for n in old_files} | {prefix + "manifest.json"})
        wrapper_path = prefix + "Run-R1-L2.cmd"
        wrapper = source.read(wrapper_path)
        assert sha(wrapper) == old_files["Run-R1-L2.cmd"] and wrapper.count(b"r1_l2_live_launcher.py") == 1
        payload["Run-R1-L3.cmd"] = wrapper.replace(b"r1_l2_live_launcher.py", b"r1_l3_live_launcher.py")
        payload["README-L3.txt"] = (
            b"Internal L3 Beacon trial candidate. Default off; no activation or credential included.\n"
            b"Use Run-R1-L3.cmd and the independently recorded binding SHA-256.\n"
            b"Keep the archive, snapshot, and campaign in their bound locations.\n"
            b"Live provisioning and run require separate operator authorizations.\n"
            b"Review the exact Beacon request and use the displayed one-time code.\n"
            b"Cleanup removes only the local credential; provider revocation is separate.\n")
        inherited = {k: v for k, v in old_files.items()
                     if k not in {"Run-R1-L2.cmd", "README-L2.txt"} and k not in payload}
        files = {**inherited, **{name: sha(raw) for name, raw in payload.items()}}
        for key in ("l2_authorization", "l2_live_capable"):
            del manifest[key]
        manifest.update(files=files, launcher_version=NAME, l3_authorization=scope, l3_live_capable=True,
                        live_enabled=False, key_provisioning_enabled=False)
        manifest_bytes = entry.encoded(manifest)
        with zipfile.ZipFile(archive, "x", zipfile.ZIP_DEFLATED, compresslevel=3) as dest:
            for name, digest in files.items():
                raw = payload[name] if name in payload else source.read(prefix + name)
                assert sha(raw) == digest, name
                dest.writestr(NAME + "/" + name, raw)
            dest.writestr(NAME + "/manifest.json", manifest_bytes)
    extract = CHECKS / "extracted"
    with zipfile.ZipFile(archive) as capsule:
        expected_members(capsule, {NAME + "/" + n for n in files} | {NAME + "/manifest.json"})
        capsule.extractall(extract)
    artifact = {"archive_sha256": entry.digest(archive), "manifest_sha256": sha(manifest_bytes)}
    descriptor = OUT / "binding.json"
    entry.write_json(descriptor, {"schema": "maya.r1.l3.package-binding.v1", "archive": str(archive),
                                  "scope": scope, **artifact})
    return extract / NAME, descriptor, artifact, len(files), len(inherited)


def qualify(package, descriptor, artifact, files, inherited):
    snapshot = {p: evidence.inventory(p) for p in (STATE, MEMORY, package, OUT)}
    pin = entry.digest(descriptor)
    script = Path(__file__).with_name("check_r1_l3_extracted.py")
    args = [str(package / "python/python.exe"), "-I", "-B", str(script), str(package),
            str(descriptor), pin, str(STATE), str(CHECKS)]
    result = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True, timeout=360)
    (CHECKS / "runner.stdout.txt").write_bytes(result.stdout)
    (CHECKS / "runner.stderr.txt").write_bytes(result.stderr)
    print(result.stdout.decode(), end="", flush=True)
    assert result.returncode == 0, result.stderr.decode()
    assert snapshot == {p: evidence.inventory(p) for p in snapshot}
    assert {p.name for p in STATE.iterdir()} == {"campaign.sqlite3"}
    entry.write_json(CHECKS / "verification.json", {
        **artifact, "binding_sha256": pin, "payload_files": files, "unchanged_baseline_files": inherited,
        "source_sha256": SOURCES, **evidence.read(CHECKS / "launcher-checks.json")})


def main():
    assert __debug__ and Path(sys.executable).resolve() == baseline.PYTHON
    assert not any(p.exists() for p in (OUT, STATE, MEMORY, CHECKS))
    retained = tuple(p for p in BASE.iterdir() if p.name.startswith(("r1-l1-", "r1-l2-", "r1-l3-")))
    l1_profile = Path(evidence.read(evidence.SPENT[1] / "l1-attempt.json")["profile_root"])
    retained = (*retained, l1_profile)

    def inventory():
        return {p: evidence.inventory(p) if p.is_dir() else entry.digest(p) for p in retained}

    original = inventory()
    try:
        qualify(*assemble())
    finally:
        unchanged = inventory() == original
        if CHECKS.is_dir():
            entry.write_json(CHECKS / "preservation.json", {"spent_campaigns_and_artifacts_unchanged": unchanged})
        assert unchanged


if __name__ == "__main__":
    main()
