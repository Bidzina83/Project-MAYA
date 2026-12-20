"""Build the default-off L4 follow-up from the pinned Candidate 1 archive."""
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

import check_r1_l4_live as checks
from package_r1_l3_live import SOURCES as INHERITED_SOURCES, expected_members, sha


probe, l4 = checks.probe, checks.launcher
entry, evidence = l4.entry, probe.evidence
BASE = probe.BASE
NAME = "Maya-R1-L4-Live-Candidate-2"
STEM = NAME.lower()
OUT, STATE, MEMORY, CHECKS = (BASE / (STEM + suffix) for suffix in ("", "-state", "-memory", "-checks"))
PREVIOUS = "maya-r1-l4-live-candidate-1"
BASE_PIN = "2c90bb2badf372539149e5fceed53bb8b1007b0b8a2e4f63de0fa9d27f30ea2d"
PUBLISHER = "python/Lib/site-packages/project_maya/pilot_entry.py"
SOURCES = {
    **{"checks/" + name: pin for name, pin in INHERITED_SOURCES.items()},
    "checks/r1_l2_live_launcher.py": "9f375f9eb6bd5b74aede4ba7e5ad6ea351cf2574af4684d304b04b298621273b",
    "checks/r1_l4_live_launcher.py": "68f0de59852492b30a6590e608beb46faadeb8860a7e9404369edbb4a91e265b",
    PUBLISHER: "e5b9f61c8dda2d40ba60cbf5b39393220074ed85db1540d171baed2a62887f84",
}


def build():
    base_binding = BASE / PREVIOUS / "binding.json"
    assert entry.digest(base_binding) == BASE_PIN
    baseline = evidence.read(base_binding)
    old = baseline["scope"]
    old_archive = Path(baseline["archive"])
    l1_state, l2_state, l3_state, l4_state = (Path(old[key]) for key in
                                             ("l1_state", "l2_state", "l3_state", "state_root"))
    installed = BASE / (PREVIOUS + "-checks/extracted/Maya-R1-L4-Live-Candidate-1")
    _, l1 = entry.verified_inputs(installed, old_archive, baseline["archive_sha256"],
                                 baseline["manifest_sha256"], l1_state)
    prior = l4.verify_spent_l4_debit(l4_state, l4.verify_l3_debit(l3_state, l4.beacon.verify_l2_debit(l2_state, l1)))
    snapshot = Path(old["snapshot"]["path"])
    assert entry.memory_hashes(snapshot) == old["snapshot"]["files"]
    source_checks = BASE / "r1-l4-followup-source-checks-3"
    accepted = evidence.read(source_checks / "verification.json")
    assert accepted["prior"] == prior and len(accepted["checks"]) == 28
    assert len(accepted["wording"]["accepted_combinations"]) == 16
    assert evidence.read(source_checks / "preservation.json")["spent_campaigns_and_candidate_unchanged"]
    root = Path(__file__).resolve().parents[1]
    payload = {
        "checks/r1_l4_live_launcher.py": (root / "scripts/r1_l4_live_launcher.py").read_bytes(),
        "checks/r1_l2_live_launcher.py": (root / "scripts/r1_l2_live_launcher.py").read_bytes(),
        PUBLISHER: (root / "src/project_maya/pilot_entry.py").read_bytes(),
    }
    assert all(sha(data) == SOURCES[name] for name, data in payload.items())

    for directory in (OUT, STATE, MEMORY, CHECKS):
        directory.mkdir()
    for name in entry.SNAPSHOT_FILES:
        shutil.copyfile(snapshot / name, MEMORY / name)
    assert entry.memory_hashes(MEMORY) == old["snapshot"]["files"]
    campaign = entry.trial.TrialCampaign.initialize(STATE / "campaign.sqlite3")
    assert campaign.campaign_id not in {prior[k] for k in ("campaign", "l1_campaign", "l2_campaign", "l3_campaign")}
    archive = OUT / (NAME + ".zip")
    scope = {"case": "L4", "campaign": campaign.campaign_id, "state_root": str(STATE),
             "archive": str(archive), "prior": prior, "l1_state": str(l1_state),
             "l2_state": str(l2_state), "l3_state": str(l3_state), "l4_spent_state": str(l4_state),
             "snapshot": {"path": str(MEMORY), "files": old["snapshot"]["files"]}}
    prefix = installed.name + "/"
    with zipfile.ZipFile(old_archive) as source:
        manifest = entry.strict_json(source.read(prefix + "manifest.json"))
        old_files = manifest["files"]
        expected_members(source, {prefix + name for name in old_files} | {prefix + "manifest.json"})
        assert all(old_files[name] == pin for name, pin in SOURCES.items() if name not in payload)
        inherited = {k: v for k, v in old_files.items() if k not in payload}
        assert not inherited.keys() & payload.keys()
        files = {**inherited, **{k: sha(v) for k, v in payload.items()}}
        manifest.update(files=files, launcher_version=NAME, l4_authorization=scope, l4_live_capable=True,
                        live_enabled=False, key_provisioning_enabled=False)
        manifest_bytes = entry.encoded(manifest)
        with zipfile.ZipFile(archive, "x", zipfile.ZIP_DEFLATED, compresslevel=3) as dest:
            for name, pin in files.items():
                data = payload[name] if name in payload else source.read(prefix + name)
                assert sha(data) == pin, name
                dest.writestr(NAME + "/" + name, data)
            dest.writestr(NAME + "/manifest.json", manifest_bytes)
    extract = CHECKS / "extracted"
    with zipfile.ZipFile(archive) as capsule:
        expected_members(capsule, {NAME + "/" + n for n in files} | {NAME + "/manifest.json"})
        capsule.extractall(extract)
    artifact = {"archive_sha256": entry.digest(archive), "manifest_sha256": sha(manifest_bytes)}
    binding = OUT / "binding.json"
    entry.write_json(binding, {"schema": "maya.r1.l4.package-binding.v1", "archive": str(archive),
                               "scope": scope, **artifact})
    return extract / NAME, binding, artifact, len(files), len(inherited)


def qualify(package, binding, artifact, files, inherited):
    before = {p: evidence.inventory(p) for p in (STATE, MEMORY, package, OUT)}
    pin = entry.digest(binding)
    script = Path(__file__).with_name("check_r1_l4_extracted.py")
    cmd = [str(package / "python/python.exe"), "-I", "-B", str(script), str(package),
           str(binding), pin, str(STATE), str(CHECKS)]
    result = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, timeout=720)
    (CHECKS / "runner.stdout.txt").write_bytes(result.stdout)
    (CHECKS / "runner.stderr.txt").write_bytes(result.stderr)
    print(result.stdout.decode(), end="", flush=True)
    assert result.returncode == 0, result.stderr.decode()
    assert before == {p: evidence.inventory(p) for p in before}
    entry.write_json(CHECKS / "verification.json", {
        **artifact, "binding_sha256": pin, "payload_files": files, "unchanged_baseline_files": inherited,
        "source_sha256": SOURCES, **evidence.read(CHECKS / "launcher-checks.json")})


def main():
    assert __debug__ and Path(sys.executable).resolve() == probe.PYTHON
    assert not any(p.exists() for p in (OUT, STATE, MEMORY, CHECKS))
    original_l1 = Path(evidence.read(evidence.SPENT[1] / "l1-attempt.json")["profile_root"])
    roots = (*evidence.SPENT, original_l1, BASE / "r1-l2-live-candidate-2-state",
             BASE / (probe.STEM + "-state"), probe.PACKAGE, probe.SNAPSHOT,
             *(BASE / name for name in ("r1-l1-live-candidate-2", "r1-l1-live-candidate-3",
                                       "r1-l2-live-candidate-2", probe.STEM,
                                       "r1-l4-live-source-checks", "r1-l4-live-source-console",
                                       PREVIOUS, PREVIOUS + "-state", PREVIOUS + "-memory",
                                       PREVIOUS + "-checks", "r1-l4-followup-source-checks-3")))

    def inventory():
        return {p: evidence.inventory(p) for p in roots}

    before = inventory()
    print("Preservation baseline captured; assembling L4 Candidate 2", flush=True)
    try:
        qualify(*build())
    finally:
        unchanged = inventory() == before
        if CHECKS.is_dir():
            entry.write_json(CHECKS / "preservation.json", {"spent_campaigns_and_artifacts_unchanged": unchanged})
        assert unchanged


if __name__ == "__main__":
    main()
