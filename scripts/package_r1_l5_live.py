"""Version one internal default-off L5 package from the accepted L4C baseline."""
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

from check_r1_l2_restart import inventory
from package_r1_l2_default_off import expected_members, sha
import r1_l5_live_launcher as live


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".codex-build"
PREVIOUS = "maya-r1-l4-constrained-default-off-1"
FROZEN = BASE / (PREVIOUS + "-checks/extracted/Maya-R1-L4-Constrained-Default-Off-1")
NAME = "Maya-R1-L5-Default-Off-1"
OUT, STATE, MEMORY, CHECKS = (BASE / (NAME.lower() + suffix) for suffix in ("", "-state", "-memory", "-checks"))
REVIEWED = {
    "checks/r1_l5_offline.py": "33607628a1c94781a3c9db261d6fb120cac28d60cc8aa2af7aef6a54e9ed6bb1",
    "checks/r1_l5_live_launcher.py": "7055ef5c6b9301a8517c8edf49f3a557c76764b3221b7335f46dd8a90215beeb",
}
e = live.entry


def read(path):
    return e.strict_json(path.read_bytes())


def assemble(baseline, prior, payload, previous_binding):
    old = baseline["scope"]
    seed = BASE / "r1-l5-offline-rehearsal-2/seed"
    assert e.memory_hashes(seed) == live.SNAPSHOT_PINS
    for folder in (OUT, STATE, MEMORY, CHECKS):
        folder.mkdir()
    for name in e.SNAPSHOT_FILES:
        shutil.copyfile(seed / name, MEMORY / name)
    assert e.memory_hashes(MEMORY) == live.SNAPSHOT_PINS
    campaign = e.trial.TrialCampaign.initialize(STATE / "campaign.sqlite3")
    archive = OUT / (NAME + ".zip")
    scope = {**live.SCOPE_PINS, "case": live.CASE, "campaign": campaign.campaign_id,
        "state_root": str(STATE), "archive": str(archive), "prior": prior,
        **{key: old[key] for key in live.STATE_KEYS[:-1]}, "l4c_state": old["state_root"],
        "l4c_binding": str(previous_binding), "snapshot": {"path": str(MEMORY), "files": live.SNAPSHOT_PINS}}
    live.scope_paths(scope)
    prefix = FROZEN.name + "/"
    with zipfile.ZipFile(baseline["archive"]) as source:
        manifest = e.strict_json(source.read(prefix + "manifest.json"))
        old_files = manifest["files"]
        expected_members(source, {prefix + name for name in old_files} | {prefix + "manifest.json"})
        payload["provenance/r1-l5-overlay.json"] = e.encoded({
            "base_archive_sha256": baseline["archive_sha256"], "base_manifest_sha256": baseline["manifest_sha256"],
            "base_binding_sha256": live.L4C_BINDING, "reviewed_sources": REVIEWED,
            "dependencies_changed": False, "notices_changed": False, "installed_runtime_changed": False})
        assert not old_files.keys() & payload.keys()
        files = {**old_files, **{name: sha(data) for name, data in payload.items()}}
        assert manifest.pop("l4c_authorization") == old
        assert manifest.pop("l4c_live_capable") is True
        manifest.update(files=files, launcher_version=NAME, l5_authorization=scope, l5_live_capable=True,
                        live_enabled=False, key_provisioning_enabled=False, production_qualified=False,
                        redistribution_approved=False)
        raw = e.encoded(manifest)
        with zipfile.ZipFile(archive, "x", zipfile.ZIP_DEFLATED, compresslevel=3) as dest:
            for name, digest in files.items():
                data = payload[name] if name in payload else source.read(prefix + name)
                assert sha(data) == digest, name
                dest.writestr(NAME + "/" + name, data)
            dest.writestr(NAME + "/manifest.json", raw)
    extract = CHECKS / "extracted"
    with zipfile.ZipFile(archive) as capsule:
        expected_members(capsule, {NAME + "/" + name for name in files} | {NAME + "/manifest.json"})
        capsule.extractall(extract)
    hashes = {"archive_sha256": e.digest(archive), "manifest_sha256": sha(raw)}
    descriptor = OUT / "binding.json"
    e.write_json(descriptor, {"schema": "maya.r1.l5.package-binding.v1", "archive": str(archive),
                              "scope": scope, **hashes})
    return extract / NAME, descriptor, hashes, len(files), len(old_files)


def qualify(package, descriptor, hashes, files, inherited):
    roots = (package, STATE, MEMORY, OUT)
    before = {p: inventory(p) for p in roots}
    pin = e.digest(descriptor)
    runner = Path(__file__).with_name("check_r1_l5_extracted.py")
    result = subprocess.run([str(package / "python/python.exe"), "-I", "-B", str(runner),
        str(package), str(descriptor), pin, str(STATE), str(CHECKS)], stdin=subprocess.DEVNULL,
        capture_output=True, timeout=1800)
    (CHECKS / "runner.stdout.txt").write_bytes(result.stdout)
    (CHECKS / "runner.stderr.txt").write_bytes(result.stderr)
    print(result.stdout.decode(), end="", flush=True)
    assert result.returncode == 0, result.stderr.decode(errors="replace")
    assert before == {p: inventory(p) for p in roots}
    e.write_json(CHECKS / "verification.json", {**hashes, "binding_sha256": pin,
        "payload_files": files, "unchanged_baseline_files": inherited, "reviewed_sources": REVIEWED,
        "candidate_unchanged_by_checks": True, **read(CHECKS / "launcher-checks.json")})


def main():
    assert __debug__ and Path(sys.executable).resolve() == FROZEN / "python/python.exe"
    assert not any(p.exists() for p in (OUT, STATE, MEMORY, CHECKS))
    source_checks = BASE / "r1-l5-live-source-checks"
    binding = BASE / PREVIOUS / "binding.json"
    assert e.digest(binding) == live.L4C_BINDING
    baseline = read(binding)
    old = baseline["scope"]
    paths = tuple(Path(old[key]) for key in live.STATE_KEYS[:-1]) + (Path(old["state_root"]),)
    roots = (*sorted(BASE.glob("*-state")), *sorted(BASE.glob("r1-l1-live-profile-*")),
             FROZEN, BASE / PREVIOUS, Path(old["snapshot"]["path"]), source_checks,
             BASE / "r1-l5-offline-rehearsal-2", BASE / "maya-r1-l4-live-candidate-1",
             BASE / "maya-r1-l4-live-candidate-2")
    before = {p: inventory(p) for p in roots}
    try:
        _, l1 = e.verified_inputs(FROZEN, Path(baseline["archive"]), baseline["archive_sha256"],
                                  baseline["manifest_sha256"], paths[0])
        prior = live.verify_l4c(paths[-1], binding, live.l4c.verify_prior(paths[:5], l1))
        accepted = read(source_checks / "binding-checks.json")
        turns = read(source_checks / "verification.json")
        assert accepted["prior"] == prior and len(accepted["checks"]) == 61
        assert len(turns["cases"]) == 23 and turns["provider_calls"] == 0
        assert turns["wire_sha256"] == live.offline.WIRE
        assert read(source_checks / "preservation.json")["spent_state_and_runtime_unchanged"]
        payload = {name: (ROOT / "scripts" / Path(name).name).read_bytes() for name in REVIEWED}
        assert all(sha(data) == REVIEWED[name] for name, data in payload.items())
        print("Pinned L4C baseline, L5 sources and six prior debits verified", flush=True)
        qualify(*assemble(baseline, prior, payload, binding))
    finally:
        unchanged = before == {p: inventory(p) for p in roots}
        if CHECKS.is_dir():
            e.write_json(CHECKS / "preservation.json", {"spent_campaigns_and_artifacts_unchanged": unchanged})
        assert unchanged


if __name__ == "__main__":
    main()
