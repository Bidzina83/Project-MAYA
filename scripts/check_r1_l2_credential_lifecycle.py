"""Offline regressions for L2 cleanup and the post-input activation check."""
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
import io
from pathlib import Path
import stat
import sys
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

import check_r1_l2_live_launcher as baseline
import r1_l2_live_launcher as launcher


entry = launcher.entry
OUT = baseline.BASE / "r1-l2-credential-lifecycle-checks"
REF = entry.trial.TRIAL_REF
DUMMY = "maya-offline-test-value-not-a-key"


def expect_error(action, reason):
    try:
        action()
    except entry.GateError as error:
        assert error.code == reason, error.code
    else:
        raise AssertionError(f"expected {reason}")


def check_cleanup(state):
    binding = OUT / "binding.json"
    campaign = uuid4().hex
    entry.write_json(binding, {"schema": "maya.r1.l2.package-binding.v1", "scope": {
        "case": "L2", "campaign": campaign, "state_root": str(state),
        "prior": {"campaign": entry.L1_CAMPAIGN}, "l1_state": str(OUT / "absent-l1"),
        "snapshot": {"path": str(OUT / "absent-memory")}, "archive": str(OUT / "absent.zip")}})
    pin = entry.digest(binding)
    credential = state.joinpath("secrets", *REF.name.split("/")).with_suffix(".secret")
    credential.parent.mkdir(parents=True)
    credential.write_bytes(b"dummy file; no encrypted or real credential")
    claim = state / "l2-attempt.json"
    ledger = state / "campaign.sqlite3"
    claim.write_bytes(b"retained claim")
    ledger.write_bytes(b"intentionally unreadable ledger")
    approval = state / "l2-approval.json"
    approval.write_bytes(b"invalid test fixture, not an activation")
    sibling = credential.with_name("unrelated.secret")
    sibling.write_bytes(b"do not remove")
    preserved = {p: p.read_bytes() for p in (claim, ledger, approval, sibling)}

    def cleanup(*, target=state, binding_pin=pin, reason=None):
        err, out = io.StringIO(), io.StringIO()
        with redirect_stderr(err), redirect_stdout(out):
            code = launcher.main(["cleanup", "--binding", str(binding), "--binding-sha256",
                                  binding_pin, "--campaign", str(target)], package=OUT / "absent-package")
        assert (code, err.getvalue().strip()) == ((2, "l2_refused:" + reason) if reason else (0, ""))
        if reason is None:
            assert "Local credential absent" in out.getvalue()

    cleanup(binding_pin="0"*64, reason="l2_binding_mismatch")
    for spent in baseline.previous.SPENT:
        cleanup(target=spent, reason="l2_binding_mismatch")
    with launcher.own_campaign(state):
        cleanup(reason="l2_campaign_busy")
    for redirected in (state / ".l2-owner", state / "secrets", credential.parent, credential):
        original = Path.lstat
        def lstat(path):
            if path == redirected:
                return SimpleNamespace(st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT)
            return original(path)
        with patch.object(Path, "lstat", lstat):
            cleanup(reason="l2_redirected_path")
    assert credential.exists()
    cleanup()
    cleanup()
    assert not credential.exists()
    assert all(p.read_bytes() == raw for p, raw in preserved.items())


def check_provision(state, case):
    class Store:
        writes = []
        def contains(self, ref):
            assert ref == REF
            return bool(self.writes)
        def write(self, ref, value):
            assert ref == REF and value == DUMMY
            self.writes.append(ref)

    bound = entry.binding(state, uuid4().hex, {}, {}, {})
    approval = state / (case + ".json")
    now = datetime(2026, 12, 14, 12, tzinfo=timezone.utc)
    clock = [now]
    def write_fixture(expiry):
        entry.write_json(approval, {**bound, "decision": "approve-one-L2",
                         "expires_utc": expiry.strftime("%Y-%m-%dT%H:%M:%SZ")})
    write_fixture(now + timedelta(minutes=1))
    def current_activation():
        return entry.require_activation(state, bound, approval, now=clock[0])
    initial = current_activation()
    store = Store()
    def input_dummy(prompt):
        assert prompt == "Dedicated trial key: " and not store.writes
        if case == "expiry":
            clock[0] += timedelta(minutes=1)
        elif case == "withdrawal":
            approval.unlink()
        elif case == "replacement":
            approval.unlink()
            write_fixture(now + timedelta(minutes=2))
        return DUMMY
    with patch.object(launcher.getpass, "getpass", input_dummy):
        action = lambda: launcher.provision(store, current_activation, initial)
        if case == "current":
            action()
            assert store.writes == [REF]
        else:
            expect_error(action, "l2_activation_changed" if case == "replacement" else "l2_activation_required")
            assert not store.writes


def main():
    assert __debug__ and Path(sys.executable).resolve() == baseline.previous.PY
    def no_external_effects(event, _args):
        if event.startswith("socket.") or event in {"subprocess.Popen", "os.startfile", "os.system"}:
            raise RuntimeError("credential lifecycle check forbids network and child launches")
    sys.addaudithook(no_external_effects)
    before = baseline.preservation()
    OUT.mkdir()
    try:
        check_cleanup(OUT / "cleanup")
        print("cleanup with unavailable run inputs, lock, path checks and idempotence PASS")
        state = OUT / "provision-fixtures"
        state.mkdir()
        for case in ("current", "expiry", "withdrawal", "replacement"):
            check_provision(state, case)
            print(case, "PASS")
    finally:
        unchanged = baseline.preservation() == before
        entry.write_json(OUT / "preservation.json", {"spent_l1_and_default_off_unchanged": unchanged})
        assert unchanged
    entry.write_json(OUT / "verification.json", {"cleanup": "passed",
        "provisioning": ["current", "expiry", "withdrawal", "replacement"],
        "requests": 0, "real_keys": 0, "active_campaigns": 0, "package_built": False})


if __name__ == "__main__":
    main()
