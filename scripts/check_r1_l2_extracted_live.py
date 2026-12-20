"""Exercise the exact extracted launcher with no network, key or activation file."""
from contextlib import nullcontext, redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
import hashlib
import io
import json
from pathlib import Path
import sys
from unittest.mock import patch
from uuid import uuid4


def main(package, descriptor, pin, state, out):
    assert Path(sys.executable).resolve() == package / "python/python.exe"
    def guard(event, _args):
        if event.startswith("socket.") or event in {"subprocess.Popen", "os.startfile", "os.system"}:
            raise RuntimeError("extracted launcher probe forbids network and children")
    sys.addaudithook(guard)
    sys.path.insert(0, str(package / "checks"))
    import r1_l2_live_launcher as launcher
    entry = launcher.entry
    assert Path(launcher.__file__) == package / "checks/r1_l2_live_launcher.py"
    assert Path(entry.__file__) == package / "checks/r1_l2_entry.py"
    assert Path(entry.trial.__file__).is_relative_to(package / "python")
    results = {}

    def invoke(label, action, *, binding=descriptor, digest=pin, campaign=state, live=False,
               reason=None):
        args = [action, "--binding", str(binding), "--binding-sha256", digest,
                "--campaign", str(campaign)]
        if live:
            args.append("--live")
        err, stdout = io.StringIO(), io.StringIO()
        with redirect_stderr(err), redirect_stdout(stdout):
            status = launcher.main(args)
        assert (status, err.getvalue().strip()) == ((2, "l2_refused:" + reason) if reason else (0, ""))
        results[label] = reason or "passed"
        return stdout.getvalue()

    result = json.loads(invoke("exact_binding", "verify"))
    assert result == {"binding_verified": True, "live_enabled": False}
    invoke("wrong_pin", "verify", digest="0"*64, reason="l2_binding_mismatch")
    invoke("default_run", "run", reason="l2_live_disabled")
    invoke("default_provision", "provision", reason="l2_live_disabled")
    # Probe the full binding and activation checks without creating a lock
    # file in the bound campaign. Cleanup below exercises the real lock.
    with patch.object(launcher, "own_campaign", return_value=nullcontext()):
        invoke("no_activation_run", "run", live=True, reason="l2_activation_required")
        invoke("no_activation_provision", "provision", live=True, reason="l2_activation_required")
    assert not (state / "l2-approval.json").exists()

    fixtures = out / "credential-fixtures"
    fixtures.mkdir()
    cleanup = fixtures / "cleanup"
    cleanup.mkdir()
    binding = fixtures / "cleanup-binding.json"
    entry.write_json(binding, {"schema": "maya.r1.l2.package-binding.v1", "scope": {
        "case": "L2", "campaign": uuid4().hex, "state_root": str(cleanup),
        "prior": {"campaign": entry.L1_CAMPAIGN}, "archive": str(fixtures / "missing.zip"),
        "l1_state": str(fixtures / "missing-l1"), "snapshot": {"path": str(fixtures / "missing-memory")}}})
    cleanup_pin = entry.digest(binding)
    credential = cleanup.joinpath("secrets", *entry.trial.TRIAL_REF.name.split("/")).with_suffix(".secret")
    credential.parent.mkdir(parents=True)
    credential.write_bytes(b"dummy file, not a credential")
    retained = {cleanup / "campaign.sqlite3": b"unreadable test ledger",
                cleanup / "l2-attempt.json": b"spent test claim",
                credential.with_name("unrelated.secret"): b"unrelated file"}
    for path, raw in retained.items():
        path.write_bytes(raw)
    opts = {"binding": binding, "digest": cleanup_pin, "campaign": cleanup}
    with launcher.own_campaign(cleanup):
        invoke("cleanup_busy", "cleanup", reason="l2_campaign_busy", **opts)
    assert credential.is_file()
    invoke("cleanup_missing_inputs", "cleanup", **opts)
    invoke("cleanup_idempotent", "cleanup", **opts)
    assert not credential.exists() and all(p.read_bytes() == raw for p, raw in retained.items())

    # Fake only the operator input and local store. Activation fixtures stay
    # in memory, outside the bound campaign, and cannot authorize a turn.
    bound = entry.binding(cleanup, uuid4().hex, {}, {}, {})
    now = datetime(2026, 12, 14, 12, tzinfo=timezone.utc)
    dummy = "maya-offline-test-value-not-a-key"
    ref = entry.trial.TRIAL_REF
    approval = fixtures / "virtual-approval.json"

    class Store:
        def __init__(self):
            self.writes = []
        def contains(self, key):
            assert key == ref
            return bool(self.writes)
        def write(self, key, value):
            assert key == ref and value == dummy
            self.writes.append(key)

    def activation(expires):
        return entry.encoded({**bound, "decision": "approve-one-L2",
                              "expires_utc": expires.strftime("%Y-%m-%dT%H:%M:%SZ")})
    original_open = Path.open
    for case in ("current", "expiry", "withdrawal", "replacement"):
        expires = now + timedelta(minutes=1)
        raw, clock = activation(expires), now
        store = Store()
        def open_fixture(path, *args, **kwargs):
            if path == approval:
                if raw is None:
                    raise FileNotFoundError
                return io.BytesIO(raw)
            return original_open(path, *args, **kwargs)
        def check():
            return entry.require_activation(cleanup, bound, approval, now=clock)
        def input_dummy(prompt):
            nonlocal raw, clock
            assert prompt == "Dedicated trial key: " and not store.writes
            if case == "expiry":
                clock = expires
            elif case == "withdrawal":
                raw = None
            elif case == "replacement":
                raw = activation(expires + timedelta(minutes=1))
            return dummy
        with patch.object(Path, "open", open_fixture), patch.object(launcher.getpass, "getpass", input_dummy):
            initial = check()
            try:
                launcher.provision(store, check, initial)
            except entry.GateError as error:
                assert case != "current" and error.code == (
                    "l2_activation_changed" if case == "replacement" else "l2_activation_required")
                assert not store.writes
            else:
                assert case == "current" and store.writes == [ref]
        results["provision_" + case] = "passed"
    assert not approval.exists()
    entry.write_json(out / "launcher-checks.json", {"checks": results,
        "launcher_sha256": hashlib.sha256(Path(launcher.__file__).read_bytes()).hexdigest(),
        "activation_installed": False, "reservations": 0, "real_keys": 0, "provider_calls": 0})
    for check in results:
        print(check, "PASS")


if __name__ == "__main__":
    package, descriptor, pin, state, out = sys.argv[1:]
    main(Path(package), Path(descriptor), pin, Path(state), Path(out))
