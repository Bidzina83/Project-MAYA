"""Assemble and qualify one inactive L2 package using frozen L1 runtime bytes."""
from contextlib import closing
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import sqlite3
import subprocess
import sys
import zipfile

import check_r1_l2_entry as checks
import r1_l2_entry as entry


BASE = checks.previous.BASE
OUTPUT = BASE / "r1-l2-default-off-1"
STATE = BASE / "r1-l2-default-off-1-state"
MEMORY = BASE / "r1-l2-default-off-1-memory"
EVIDENCE = BASE / "r1-l2-default-off-1-checks"
NAME = "Maya-R1-L2-Default-Off-1"
SOURCE_SHA = "8f2939f9140e767102802f74b0e79749232ae633e8e564d243aedfca5a18c510"
SNAPSHOT = {"business.sqlite3": "69a4091a987778e2feb360572cbcc9115264f3d52da3a83fbda1c642669bb1a6",
            "records.json": "e47adbb9fafbc21af152bece2e88c0f70685db4ee39e2d8e4cd9ad0a61cd4758"}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def expected_members(archive, expected):
    names = archive.namelist()
    assert len({name.casefold() for name in names}) == len(names)
    assert set(names) == expected
    assert all(not PurePosixPath(n).is_absolute() and ".." not in PurePosixPath(n).parts
               and ":" not in n and "\\" not in n for n in names)


def assemble():
    assert not any(x.exists() for x in (OUTPUT, STATE, MEMORY, EVIDENCE))
    source = Path(entry.__file__)
    raw_entry = source.read_bytes()
    accepted = checks.previous.read(checks.OUT / "verification.json")
    assert sha(raw_entry) == accepted["source_sha256"] == SOURCE_SHA
    assert len(accepted["cases"]) == 11 and accepted["provider_calls"] == 0
    _, prior = entry.verified_inputs(checks.PACKAGE, checks.ARCHIVE, checks.ARCHIVE_SHA,
                                    checks.previous.MANIFEST, checks.previous.SPENT[1])
    snapshot = checks.OUT / "approve-memory"
    assert entry.memory_hashes(snapshot) == SNAPSHOT
    MEMORY.mkdir()
    for name in SNAPSHOT:
        shutil.copyfile(snapshot / name, MEMORY / name)
    assert entry.memory_hashes(MEMORY) == SNAPSHOT
    STATE.mkdir()
    campaign = entry.trial.TrialCampaign.initialize(STATE / "campaign.sqlite3")
    OUTPUT.mkdir()
    archive = OUTPUT / (NAME + ".zip")
    scope = {"case": "L2", "campaign": campaign.campaign_id, "state_root": str(STATE),
             "archive": str(archive), "l1_state": str(checks.previous.SPENT[1]), "prior": prior,
             "snapshot": {"path": str(MEMORY), "files": SNAPSHOT}}
    launcher = source.with_name("r1_l2_packaged_launcher.py").read_bytes()
    adds = {"checks/r1_l2_entry.py": raw_entry, "checks/r1_l2_packaged_launcher.py": launcher,
            "Run-R1-L2.cmd": b'@echo off\r\n"%~dp0python\\python.exe" -I -B -c "import sys,runpy; from pathlib import Path; p=Path(sys.executable).resolve().parents[1]/\'checks\'; sys.path.insert(0,str(p)); runpy.run_path(str(p/\'r1_l2_packaged_launcher.py\'),run_name=\'__main__\')" %*\r\n',
            "README-L2.txt": b"Internal L2 verification capsule. Live execution and key provisioning are disabled.\n"
                            b"Keep the archive and campaign in their recorded locations.\n"
                            b"Use the separately recorded binding digest, never an activation-supplied digest.\n"}
    removes = {"Run-R1-L1.cmd", "README-L1.txt", "checks/r1_l1_launcher.py"}
    with zipfile.ZipFile(checks.ARCHIVE) as original:
        prefix = checks.previous.NAME + "/"
        raw = original.read(prefix + "manifest.json")
        assert sha(raw) == checks.previous.MANIFEST
        manifest = json.loads(raw)
        files = manifest["files"]
        expected_members(original, {prefix + n for n in files} | {prefix + "manifest.json"})
        assert removes <= files.keys() and not adds.keys() & files.keys()
        old_files = dict(files)
        for name in removes:
            del files[name]
        files.update({name: sha(data) for name, data in adds.items()})
        del manifest["l1_authorization"]
        manifest.update(live_enabled=False, key_provisioning_enabled=False, l2_authorization=scope)
        raw = entry.encoded(manifest)
        with zipfile.ZipFile(archive, "x", zipfile.ZIP_DEFLATED, compresslevel=3) as dest:
            for name, digest in old_files.items():
                if name not in removes:
                    data = original.read(prefix + name)
                    assert sha(data) == digest
                    dest.writestr(NAME + "/" + name, data)
            for name, data in adds.items():
                dest.writestr(NAME + "/" + name, data)
            dest.writestr(NAME + "/manifest.json", raw)
    EVIDENCE.mkdir()
    extract = EVIDENCE / "extracted"
    with zipfile.ZipFile(archive) as capsule:
        expected_members(capsule, {NAME + "/" + n for n in files} | {NAME + "/manifest.json"})
        capsule.extractall(extract)
    package = extract / NAME
    descriptor = OUTPUT / "binding.json"
    artifact = {"archive_sha256": entry.digest(archive), "manifest_sha256": sha(raw)}
    entry.write_json(descriptor, {"schema": "maya.r1.l2.package-binding.v1", "archive": str(archive),
                                  "scope": scope, **artifact})
    bound = entry.binding(STATE, campaign.campaign_id, artifact, scope["snapshot"], prior)
    entry.write_json(OUTPUT / "approval-template.NOT-AUTHORIZED.json",
                     {**bound, "decision": "NOT APPROVED", "expires_utc": "NOT SET"})
    return archive, package, descriptor, bound


def verify(archive, package, descriptor, bound):
    state_before = checks.previous.inventory(STATE)
    memory_before = checks.previous.inventory(MEMORY)
    package_before = checks.previous.inventory(package)
    digest = entry.digest(descriptor)
    py = package / "python/python.exe"
    launcher = package / "checks/r1_l2_packaged_launcher.py"
    guard = """import runpy,sys
from pathlib import Path
def guard(event,args):
    if event.startswith('socket.') or event in {'subprocess.Popen','os.system','os.startfile'}:
        raise RuntimeError('offline verification forbids network and children')
sys.addaudithook(guard)
sys.argv=sys.argv[1:]
sys.path.insert(0,str(Path(sys.argv[0]).parent))
runpy.run_path(sys.argv[0],run_name='__main__')
"""
    results = {}
    def probe(label, action, *, path=descriptor, pin=digest, state=STATE, reason=None):
        cmd = [str(py), "-I", "-B", "-c", guard, str(launcher), action, "--binding", str(path),
               "--binding-sha256", pin, "--campaign", str(state)]
        result = subprocess.run(cmd, capture_output=True, stdin=subprocess.DEVNULL, timeout=120)
        (EVIDENCE / (label + ".stdout.txt")).write_bytes(result.stdout)
        (EVIDENCE / (label + ".stderr.txt")).write_bytes(result.stderr)
        if reason is None:
            assert result.returncode == 0, result.stderr
            assert json.loads(result.stdout) == {"binding_verified": True, "live_enabled": False, "bound": bound}
        else:
            assert result.returncode == 2 and result.stderr.decode().strip() == "l2_refused:" + reason, result.stderr
        results[label] = reason or "verified"
        print(label, "PASS", flush=True)

    probe("exact-binding", "verify")
    probe("wrong-pin", "verify", pin="0" * 64, reason="l2_binding_mismatch")
    for number, spent in enumerate(checks.previous.SPENT, 2):
        probe(f"spent-l1-candidate-{number}", "verify", state=spent, reason="l2_binding_mismatch")
    probe("no-activation-run", "run", reason="l2_activation_required")
    probe("no-activation-provision", "provision", reason="l2_activation_required")
    changed = EVIDENCE / "wrong-archive-binding.json"
    spec = checks.previous.read(descriptor)
    entry.write_json(changed, {**spec, "archive_sha256": "0" * 64})
    probe("wrong-archive", "verify", path=changed, pin=entry.digest(changed), reason="l2_artifact_mismatch")
    assert not (STATE / "l2-approval.json").exists()
    assert checks.previous.inventory(STATE) == state_before
    assert checks.previous.inventory(MEMORY) == memory_before
    assert checks.previous.inventory(package) == package_before
    with closing(sqlite3.connect((STATE / "campaign.sqlite3").as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        assert db.execute("SELECT count(*) FROM reservations").fetchone() == (0,)
    assert entry.digest(archive) == bound["artifact"]["archive_sha256"]
    return {"checks": results, "archive": str(archive), "binding_path": str(descriptor),
            "binding_sha256": digest, **bound["artifact"], "campaign": bound["campaign"],
            "payload_files": len(package_before) - sum(v is None for v in package_before.values()) - 1,
            "reservations": 0, "live_enabled": False, "activation_installed": False,
            "keys": 0, "provider_calls": 0}


def main():
    assert __debug__ and Path(sys.executable).resolve() == checks.previous.PY
    original = checks.frozen()
    try:
        result = verify(*assemble())
    finally:
        unchanged = checks.frozen() == original
        if EVIDENCE.exists():
            entry.write_json(EVIDENCE / "preservation.json", {"l1_and_runtime_unchanged": unchanged})
        assert unchanged
    entry.write_json(EVIDENCE / "verification.json", result)


if __name__ == "__main__":
    main()
