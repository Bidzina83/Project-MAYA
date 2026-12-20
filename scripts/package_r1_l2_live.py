"""Build and independently check a default-off, live-capable L2 capsule."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

import check_r1_l2_live_launcher as baseline
from package_r1_l2_default_off import expected_members, sha
import r1_l2_entry as entry


BASE = baseline.BASE
STEM = "r1-l2-live-candidate-2"
NAME = "Maya-R1-L2-Live-Candidate-2"
OUT, STATE, MEMORY, CHECKS = (BASE / (STEM + suffix)
                              for suffix in ("", "-state", "-memory", "-checks"))
SOURCES = {
    "r1_l2_entry.py": "7f7c1820d746dbf55b0ede5e7d48d1550202df4b62109a6e1baa051a67c05c36",
    "r1_l2_live_launcher.py": "d2a4b564fe5f1befc0cf4f7c261cb029a4d93513db8aa5a427d91baec208882d",
    "r1_l2_packaged_launcher.py": "cc824fc9b1e5a56833e3464e9d7d8e726263d77e3bfada55b94fec553bf4ff26",
}


def assemble():
    base = baseline.launcher.verify_binding(baseline.DESCRIPTOR, baseline.PIN,
                                            baseline.BASELINE, package=baseline.PACKAGE)
    scope = baseline.previous.read(baseline.DESCRIPTOR)["scope"]
    expected_snapshot = base["snapshot"]["files"]
    assert entry.memory_hashes(baseline.MEMORY) == expected_snapshot
    payload = {}
    for name, expected in SOURCES.items():
        raw = Path(__file__).with_name(name).read_bytes()
        assert sha(raw) == expected, name
        payload["checks/" + name] = raw
    for directory in (OUT, STATE, MEMORY, CHECKS):
        directory.mkdir()
    for name in expected_snapshot:
        shutil.copyfile(baseline.MEMORY / name, MEMORY / name)
    assert entry.memory_hashes(MEMORY) == expected_snapshot
    campaign = entry.trial.TrialCampaign.initialize(STATE / "campaign.sqlite3")
    assert campaign.campaign_id not in {base["campaign"], entry.L1_CAMPAIGN}
    archive = OUT / (NAME + ".zip")
    scope.update(campaign=campaign.campaign_id, state_root=str(STATE), archive=str(archive),
                 snapshot={"path": str(MEMORY), "files": expected_snapshot})
    base_archive = Path(baseline.previous.read(baseline.DESCRIPTOR)["archive"])
    prefix = baseline.PACKAGE.name + "/"
    with zipfile.ZipFile(base_archive) as source:
        manifest = json.loads(source.read(prefix + "manifest.json"))
        old_files = manifest["files"]
        expected_members(source, {prefix + n for n in old_files} | {prefix + "manifest.json"})
        wrapper = source.read(prefix + "Run-R1-L2.cmd")
        assert wrapper.count(b"r1_l2_packaged_launcher.py") == 1
        payload["Run-R1-L2.cmd"] = wrapper.replace(b"r1_l2_packaged_launcher.py", b"r1_l2_live_launcher.py")
        payload["README-L2.txt"] = (
            b"Internal L2 live-capable trial candidate. Default off. No activation or key is included.\n"
            b"Keep the bound archive, memory, and campaign in their recorded locations.\n"
            b"Use the independently recorded binding digest. Do not derive it from an activation file.\n"
            b"Live provisioning and run require separate operator authorization.\n"
            b"Review the complete payload and enter the displayed one-use code to approve.\n"
            b"Cleanup removes the local credential only; revoke the provider key separately.\n")
        files = {**old_files, **{name: sha(raw) for name, raw in payload.items()}}
        manifest.update(files=files, l2_authorization=scope, l2_live_capable=True,
                        live_enabled=False, key_provisioning_enabled=False)
        raw_manifest = entry.encoded(manifest)
        with zipfile.ZipFile(archive, "x", zipfile.ZIP_DEFLATED, compresslevel=3) as dest:
            for name in files:
                raw = payload[name] if name in payload else source.read(prefix + name)
                assert sha(raw) == files[name], name
                dest.writestr(NAME + "/" + name, raw)
            dest.writestr(NAME + "/manifest.json", raw_manifest)
    extract = CHECKS / "extracted"
    with zipfile.ZipFile(archive) as capsule:
        expected_members(capsule, {NAME + "/" + n for n in files} | {NAME + "/manifest.json"})
        capsule.extractall(extract)
    package = extract / NAME
    binding = OUT / "binding.json"
    artifact = {"archive_sha256": entry.digest(archive), "manifest_sha256": sha(raw_manifest)}
    entry.write_json(binding, {"schema": "maya.r1.l2.package-binding.v1", "archive": str(archive),
                               "scope": scope, **artifact})
    bound = entry.binding(STATE, campaign.campaign_id, artifact, scope["snapshot"], base["prior"])
    entry.write_json(OUT / "approval-template.NOT-AUTHORIZED.json",
                     {**bound, "decision": "NOT APPROVED", "expires_utc": "NOT SET"})
    return package, binding, bound, len(files), len(files) - len(payload)


def qualify(package, binding, bound, file_count, unchanged_count):
    before = {p: baseline.previous.inventory(p) for p in (STATE, MEMORY, package)}
    pin = entry.digest(binding)
    py = package / "python/python.exe"
    script = Path(__file__).with_name("check_r1_l2_extracted_live.py")
    args = [str(py), "-I", "-B", str(script), str(package), str(binding), pin, str(STATE), str(CHECKS)]
    result = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True, timeout=180)
    (CHECKS / "runner.stdout.txt").write_bytes(result.stdout)
    (CHECKS / "runner.stderr.txt").write_bytes(result.stderr)
    print(result.stdout.decode(), end="", flush=True)
    assert result.returncode == 0, result.stderr.decode()
    assert {p: baseline.previous.inventory(p) for p in before} == before
    assert set(p.name for p in STATE.iterdir()) == {"campaign.sqlite3"}
    assert entry.memory_hashes(MEMORY) == bound["snapshot"]["files"]
    entry.write_json(CHECKS / "verification.json", {
        **bound["artifact"], "binding_sha256": pin, "campaign": bound["campaign"],
        "payload_files": file_count, "unchanged_baseline_files": unchanged_count,
        "verified_source_sha256": SOURCES,
        **baseline.previous.read(CHECKS / "launcher-checks.json")})


def main():
    assert __debug__ and Path(sys.executable).resolve() == baseline.previous.PY
    from check_r1_l2_entry import frozen
    def preserved():
        candidate1 = tuple(BASE / ("r1-l2-live-candidate-1" + suffix)
                           for suffix in ("", "-state", "-memory", "-checks"))
        return {**frozen(), **baseline.preservation(),
                **{str(p): baseline.previous.inventory(p) for p in candidate1},
                str(baseline.PACKAGE): baseline.previous.inventory(baseline.PACKAGE)}
    original = preserved()
    try:
        qualify(*assemble())
    finally:
        unchanged = preserved() == original
        if CHECKS.is_dir():
            entry.write_json(CHECKS / "preservation.json", {"spent_l1_and_baselines_unchanged": unchanged})
        assert unchanged


if __name__ == "__main__":
    main()
