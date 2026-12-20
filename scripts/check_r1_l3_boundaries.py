"""Offline L3 activation and cumulative debit boundary checks."""
from datetime import datetime, timedelta, timezone
import io
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import check_r1_l3_offline as checks


def main():
    assert __debug__ and Path(sys.executable).resolve() == checks.PYTHON
    e, launcher = checks.entry, checks.launcher
    checks.evidence.install_guard(python=checks.PYTHON)
    l2 = checks.BASE / (checks.STEM + "-state")
    l1 = {"campaign": e.L1_CAMPAIGN, "ledger_sha256": e.L1_EVIDENCE["ledger"]}
    prior = launcher.verify_l2_debit(l2, l1)
    assert prior["attempts"] == 2 and prior["reserved_microusd"] == 40000
    with TemporaryDirectory(prefix="l3-binding-", dir=checks.BASE) as workspace:
        root = Path(workspace).resolve()
        identity = e.binding(root, "e" * 32, {}, {}, prior, case="L3", wire=checks.WIRE)
        argv = ["run", "--binding", str(root / "binding.json"),
                "--binding-sha256", "0" * 64, "--campaign", str(root)]
        assert launcher.main(argv) == 2 and not list(root.iterdir())
        path = root / "virtual-approval.json"
        now = datetime.now(timezone.utc)
        expires = (now + timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
        valid = {**identity, "decision": "approve-one-L3", "expires_utc": expires}
        retired = e.strict_json((l2 / "l2-approval.retired.json").read_bytes())
        for label, body, clock in (
            ("current", valid, now),
            ("retired-l2", retired, now),
            ("acme-wire", {**valid, "wire_sha256": e.WIRE}, now),
            ("wrong-debit", {**valid, "prior": l1}, now),
            ("expired", valid, now + timedelta(minutes=6)),
        ):
            with patch.object(Path, "open", return_value=io.BytesIO(e.encoded(body))):
                try:
                    e.require_activation(root, identity, path, now=clock)
                except e.GateError as error:
                    assert label != "current" and error.code == "l2_activation_required"
                else:
                    assert label == "current"
            print(label, "PASS")
        shared = launcher.launcher
        dummy = "sk-" + "x" * 48
        for label in ("current", "expiry", "withdrawal", "replacement"):
            clock, document, writes = [now], [valid], []

            def virtual_open(*_args, **_kwargs):
                if document[0] is None:
                    raise FileNotFoundError
                return io.BytesIO(e.encoded(document[0]))

            def current():
                return e.require_activation(root, identity, path, now=clock[0])

            def input_dummy(_prompt):
                if label == "expiry":
                    clock[0] += timedelta(minutes=6)
                elif label == "withdrawal":
                    document[0] = None
                elif label == "replacement":
                    document[0] = {**valid, "expires_utc":
                                   (now + timedelta(minutes=4)).strftime("%Y-%m-%dT%H:%M:%SZ")}
                return dummy

            def store_dummy(ref, value):
                assert ref == e.trial.TRIAL_REF and value == dummy
                writes.append(ref)

            secret = SimpleNamespace(contains=lambda ref: False, write=store_dummy)
            with patch.object(Path, "open", virtual_open), patch.object(shared.getpass, "getpass", input_dummy):
                initial = current()
                try:
                    shared.provision(secret, current, initial)
                except e.GateError as error:
                    assert label != "current" and not writes
                    assert error.code == ("l2_activation_changed" if label == "replacement"
                                          else "l2_activation_required")
                else:
                    assert label == "current" and writes == [e.trial.TRIAL_REF]
            assert not list(root.iterdir())
            print("dummy credential", label, "PASS")
    print("Default-off refusal and reconciled two-attempt debit PASS")

    state = checks.OUT / "approve"
    claim = state / "l3-attempt.json"
    ledger = state / "campaign.sqlite3"
    report = checks.evidence.read(state / "run/report.json")
    bound = checks.evidence.read(claim)
    assert report["host_pid"] != os.getpid() and report["http_attempts"] == 1
    assert report["campaign"] == bound["campaign"] and bound["case"] == "L3"
    before = e.digest(claim), e.digest(ledger)

    def verify(_path, _pin, target, *, package, allow_consumed, live_capable):
        assert target == state and not live_capable and not allow_consumed
        checks.verify_campaign(target, bound["campaign"], allow_consumed=False, case="L3")
        raise AssertionError("spent campaign was not refused during verification")

    assert launcher.main(["run", "--binding", str(claim), "--binding-sha256", before[0],
                          "--campaign", str(state)], rehearsal=SimpleNamespace(verify=verify)) == 2
    assert before == (e.digest(claim), e.digest(ledger))
    print("Independent launcher process refused spent L3 campaign PASS")


if __name__ == "__main__":
    main()
