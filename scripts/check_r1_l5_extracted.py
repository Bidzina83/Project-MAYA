"""Exact extracted L5 checks, including a disposable actual-archive restart probe."""
from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
import shutil
import sys
from unittest.mock import patch


def main(package, descriptor, pin, state, out):
    python = package / "python/python.exe"
    assert __debug__ and Path(sys.executable).resolve() == python
    sys.path[:0] = [str(package / "checks"), str(Path(__file__).resolve().parent)]
    import r1_l5_live_launcher as live
    from check_r1_l2_restart import install_guard, inventory, ledger
    from check_r1_l5_offline import suite

    e, host = live.entry, live.launcher
    assert all(Path(m.__file__).parent == package / "checks" for m in
               (live, live.offline, e, host, live.l4c, live.l4c.legacy, live.l4c.legacy.beacon))
    install_guard(package / "checks/accept_maya_r1_offline.py", python=python)
    document = e.strict_json(descriptor.read_bytes())
    scope, archive = document["scope"], Path(document["archive"])
    checks = {}

    def invoke(label, action, binding, digest, root, reason=None, explicit=False):
        args = [action, "--binding", str(binding), "--binding-sha256", digest, "--campaign", str(root)]
        if explicit:
            args.append("--live")
        with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr:
            status = live.main(args, package=package)
            if reason:
                assert status == 2 and stderr.getvalue().strip() == "l2_refused:" + reason, stderr.getvalue()
            else:
                assert status == 0 and e.strict_json(stdout.getvalue().encode()) == {
                    "binding_verified": True, "live_enabled": False}
        checks[label] = reason or "verified"

    def probe(label, **overrides):
        path = out / (label + ".json")
        e.write_json(path, {**document, "scope": {**scope, **overrides}})
        return path, e.digest(path)

    assert {p.name for p in state.iterdir()} == {"campaign.sqlite3"} and not ledger(state / "campaign.sqlite3")
    with patch.object(host, "campaign_secret", side_effect=AssertionError("credential reached")), patch.object(
            host, "provision", side_effect=AssertionError("provision reached")), patch.object(
            e, "run", side_effect=AssertionError("turn reached")):
        with patch.object(host, "own_campaign", side_effect=AssertionError("ownership reached")):
            invoke("exact_binding", "verify", descriptor, pin, state)
            invoke("wrong_pin", "run", descriptor, "0" * 64, state, "l2_binding_mismatch", True)
            for action in ("run", "provision"):
                invoke("default_off_" + action, action, descriptor, pin, state, "l2_live_disabled")
            for field in live.STATE_KEYS:
                root = Path(scope[field])
                for kind, target in (("same", root), ("nested", root / "uncreated-probe")):
                    path, digest = probe(field + "_" + kind, state_root=str(target))
                    for action in ("run", "cleanup"):
                        invoke(field + "_" + kind + "_" + action, action, path, digest, target,
                               "l5_binding_mismatch", action == "run")
            for identifier in sorted(live.SPENT_IDS):
                path, digest = probe("spent-" + identifier, campaign=identifier)
                reason = ("l2_binding_mismatch" if identifier in {e.L1_CAMPAIGN, live.L4C_CAMPAIGN}
                          else "l5_binding_mismatch")
                for action in ("run", "cleanup"):
                    invoke(identifier + "_" + action, action, path, digest, state, reason, action == "run")
        bound = live.verify_binding(descriptor, pin, state, package=package, live_capable=True)
        assert (bound["prior"]["attempts"], bound["prior"]["reserved_microusd"]) == (6, 120000)
        before = inventory(state)
        pristine, consumed = out / "untouched-state", out / "consumed-restart-probe"
        held = out / archive.name
        assert not any(p.exists() for p in (pristine, consumed, held))
        state.rename(pristine)
        try:
            shutil.copytree(pristine, state)
            archive.rename(held)
            try:
                assert not archive.exists()
                invoke("actual_archive_missing_consumes_launch", "run", descriptor, pin, state,
                       "l2_artifact_mismatch", True)
            finally:
                held.rename(archive)
            assert e.digest(archive) == document["archive_sha256"]
            assert {p.name for p in state.iterdir()} == {"campaign.sqlite3", ".l2-owner", "l5-launch.json"}
            assert e.digest(state / "campaign.sqlite3") == before["campaign.sqlite3"]
            assert not ledger(state / "campaign.sqlite3")
            assert e.strict_json((state / "l5-launch.json").read_bytes()) == live.read_launch_binding(
                descriptor, pin, state, case=live.CASE)
            assert host.verify_binding(descriptor, pin, state, package=package, live_capable=True, case=live.CASE,
                wire=live.offline.WIRE, verify_inputs=live.verify_inputs) == bound
            with patch.object(host, "verify_binding", side_effect=AssertionError("restart reached artifact I/O")):
                invoke("actual_archive_restored_restart_refused", "run", descriptor, pin, state,
                       "l5_campaign_consumed", True)
        finally:
            if state.exists():
                state.rename(consumed)
            pristine.rename(state)
        assert inventory(state) == before
        invoke("pristine_binding_after_probe", "verify", descriptor, pin, state)
    e.write_json(out / "binding-checks.json", {"checks": checks, "prior": bound["prior"],
        "actual_archive_restored": True, "bound_campaign_reservations": 0})
    print(f"{len(checks)} exact extracted binding checks PASS", flush=True)
    turns = out / "loopback"
    turns.mkdir()
    suite(package, turns, live_check=True, extracted_bound=bound)
    e.write_json(out / "launcher-checks.json", {"checks": checks, "campaign": bound["campaign"],
        "prior": bound["prior"], "actual_archive_restored": True, "restart_probe_retained": True,
        "bound_campaign_reservations": 0, "activation_written": False, "keys_created": 0, "provider_calls": 0,
        "loopback": e.strict_json((turns / "verification.json").read_bytes())})


if __name__ == "__main__":
    package, descriptor, pin, state, out = sys.argv[1:]
    main(Path(package), Path(descriptor), pin, Path(state), Path(out))
