"""Assemble and qualify one internal default-off constrained L4 candidate."""
import base64
import csv
import io
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import zipfile

from check_r1_l2_restart import inventory, SPENT
from package_r1_l2_default_off import expected_members, sha
import r1_l4_constrained_live_launcher as live


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".codex-build"
PREVIOUS = "maya-r1-l4-live-candidate-2"
FROZEN = BASE / (PREVIOUS + "-checks/extracted/Maya-R1-L4-Live-Candidate-2")
NAME = "Maya-R1-L4-Constrained-Default-Off-1"
OUT, STATE, MEMORY, CHECKS = (BASE / (NAME.lower() + suffix) for suffix in ("", "-state", "-memory", "-checks"))
REVIEWED = {
    "checks/r1_l2_live_launcher.py": "45d2c6279dba03da026ac5f6ee35ea625e0f472dff81f10f427bc06be3de8684",
    "checks/r1_l4_live_launcher.py": "034db6fefcecfadde79fb1580efa8c9c475a3f0262b7a91c745cec0a6a645798",
    "checks/r1_l4_constrained.py": "aa1680e3543832bbbcac8223dcc6cf15e9cbbd7d117ddaa6cdd76db2736152f8",
    "checks/r1_l4_constrained_live_launcher.py": "c699b184e242993df953b1620a356f93bdd22e31904ba5b2e2abdf9e4d905e18",
    "python/Lib/site-packages/project_maya/pilot_entry.py": "10bc11eeb295d9dbbe8c55b7742b6b6471c1975cbf72822c0ba608c7db020cdb",
    "python/Lib/site-packages/project_maya/pilot_model_gate.py": "f34da6fcde75c06ffd6c34019c2b928de98d0ef013182869f43ba33b366533c8",
    "python/Lib/site-packages/project_maya/r1_offline.py": "03563325f37915d01cec3938cb710bd9c726aa604124640d7a67cae81b88c7d4",
}
BASE_PIN = "0602b60c5f2189d9c4d98ba8b0e654ae4417ea2e5a14dd7cefe928f9e1655bb7"
e = live.entry


def read(path):
    return e.strict_json(path.read_bytes())


def reviewed_payload():
    payload = {}
    for name, digest in REVIEWED.items():
        path = PurePosixPath(name)
        source = ROOT / ("scripts" if path.parts[0] == "checks" else "src/project_maya") / path.name
        payload[name] = source.read_bytes()
        assert sha(payload[name]) == digest, source
    return payload


def update_record(source, prefix, files, payload):
    site = "python/Lib/site-packages/"
    record, = [name for name in files if name.startswith(site + "project_maya-") and name.endswith("/RECORD")]
    replacements = {name.removeprefix(site): data for name, data in payload.items() if name.startswith(site)}
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    for name, digest, size in csv.reader(io.StringIO(source.read(prefix + record).decode("utf-8"), newline="")):
        if name in replacements:
            data = replacements.pop(name)
            digest = "sha256=" + base64.urlsafe_b64encode(bytes.fromhex(sha(data))).decode().rstrip("=")
            size = str(len(data))
        writer.writerow((name, digest, size))
    assert not replacements
    payload[record] = stream.getvalue().encode("utf-8")


def assemble(baseline, prior, payload):
    old = baseline["scope"]
    for folder in (OUT, STATE, MEMORY, CHECKS):
        folder.mkdir()
    for name in e.SNAPSHOT_FILES:
        shutil.copyfile(Path(old["snapshot"]["path"]) / name, MEMORY / name)
    assert e.memory_hashes(MEMORY) == live.SNAPSHOT_PINS
    campaign = e.trial.TrialCampaign.initialize(STATE / "campaign.sqlite3")
    archive = OUT / (NAME + ".zip")
    scope = {**live.SCOPE_PINS, "case": live.CASE, "campaign": campaign.campaign_id,
        "state_root": str(STATE), "archive": str(archive), "prior": prior,
        **{key: old[key] for key in ("l1_state", "l2_state", "l3_state", "l4_spent_state")},
        "l1_denied_state": str(SPENT[0]), "l4_followup_state": old["state_root"],
        "snapshot": {"path": str(MEMORY), "files": live.SNAPSHOT_PINS}}
    live.scope_paths(scope)
    prefix = FROZEN.name + "/"
    with zipfile.ZipFile(baseline["archive"]) as source:
        manifest = e.strict_json(source.read(prefix + "manifest.json"))
        old_files = manifest["files"]
        expected_members(source, {prefix + name for name in old_files} | {prefix + "manifest.json"})
        update_record(source, prefix, old_files, payload)
        payload["provenance/r1-l4c-overlay.json"] = e.encoded({
            "base_archive_sha256": baseline["archive_sha256"], "base_manifest_sha256": baseline["manifest_sha256"],
            "reviewed_sources": REVIEWED, "overlay_sha256": {name: sha(data) for name, data in payload.items()},
            "dependencies_changed": False, "notices_changed": False})
        inherited = {name: pin for name, pin in old_files.items() if name not in payload}
        files = {**inherited, **{name: sha(data) for name, data in payload.items()}}
        assert manifest.pop("l4_authorization") == old
        assert manifest.pop("l4_live_capable") is True
        manifest.update(files=files, launcher_version=NAME, l4c_authorization=scope, l4c_live_capable=True,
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
    e.write_json(descriptor, {"schema": "maya.r1.l4c.package-binding.v1", "archive": str(archive),
                              "scope": scope, **hashes})
    return extract / NAME, descriptor, hashes, len(files), len(inherited)


def qualify(package, descriptor, hashes, files, inherited):
    roots = (package, STATE, MEMORY, OUT)
    before = {p: inventory(p) for p in roots}
    pin = e.digest(descriptor)
    command = [str(package / "python/python.exe"), "-I", "-B",
               str(Path(__file__).with_name("check_r1_l4_constrained_extracted.py")),
               str(package), str(descriptor), pin, str(STATE), str(CHECKS)]
    result = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, timeout=900)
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
    assert not any(path.exists() for path in (OUT, STATE, MEMORY, CHECKS))
    evidence = BASE / "r1-l4-constrained-launch-correction"
    binding = BASE / PREVIOUS / "binding.json"
    assert e.digest(binding) == BASE_PIN
    baseline = read(binding)
    old = baseline["scope"]
    paths = tuple(Path(old[key]) for key in ("l1_state", "l2_state", "l3_state", "l4_spent_state", "state_root"))
    profiles = tuple(Path(read(state / "l1-attempt.json")["profile_root"]) for state in SPENT)
    roots = (*paths, *SPENT, *profiles, FROZEN, Path(old["snapshot"]["path"]), evidence,
             *(BASE / name for name in (PREVIOUS, "maya-r1-l4-live-candidate-1",
                                        "maya-r1-l4-live-candidate-1-checks")))
    before = {path: inventory(path) for path in roots}
    try:
        _, l1 = e.verified_inputs(FROZEN, Path(baseline["archive"]), baseline["archive_sha256"],
                                  baseline["manifest_sha256"], paths[0])
        prior = live.verify_prior(paths, l1)
        source_checks = read(evidence / "binding-checks.json")
        source_turns = read(evidence / "verification.json")
        assert source_checks["prior"] == prior and len(source_checks["checks"]) == 72
        assert len(source_turns["cases"]) == 8 and source_turns["provider_calls"] == 0
        assert source_turns["wire_sha256"] == live.constrained.WIRE
        assert read(evidence / "preservation.json")["spent_campaigns_and_artifacts_unchanged"]
        print("Pinned base, reviewed sources, and five reconciled debits verified", flush=True)
        qualify(*assemble(baseline, prior, reviewed_payload()))
    finally:
        unchanged = before == {path: inventory(path) for path in roots}
        if CHECKS.is_dir():
            e.write_json(CHECKS / "preservation.json", {"spent_campaigns_and_artifacts_unchanged": unchanged})
        assert unchanged


if __name__ == "__main__":
    main()
