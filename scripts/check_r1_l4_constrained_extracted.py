"""Qualify the exact L4C extraction with its actual ZIP and no live authority."""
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
    import r1_l4_constrained_live_launcher as live
    from check_r1_l2_restart import install_guard, inventory
    from check_r1_l4_constrained import suite

    e, host = live.entry, live.launcher
    assert all(Path(m.__file__).parent == package / "checks" for m in
               (live, e, host, live.legacy, live.legacy.beacon, live.constrained))
    install_guard(package / "checks/accept_maya_r1_offline.py", python=python)
    document = e.strict_json(descriptor.read_bytes())
    scope = document["scope"]
    archive = Path(document["archive"])
    evidence = {}

    def invoke(label, action, binding, sha, root, reason=None, *, explicit=False):
        args = [action, "--binding", str(binding), "--binding-sha256", sha, "--campaign", str(root)]
        if explicit:
            args.append("--live")
        with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr:
            code = live.main(args, package=package)
            if reason:
                assert code == 2 and stderr.getvalue().strip() == "l2_refused:" + reason, stderr.getvalue()
            else:
                assert code == 0 and e.strict_json(stdout.getvalue().encode()) == {
                    "binding_verified": True, "live_enabled": False}
        evidence[label] = reason or "verified"

    def probe_binding(label, **overrides):
        path = out / (label + ".json")
        e.write_json(path, {**document, "scope": {**scope, **overrides}})
        return path, e.digest(path)

    assert {p.name for p in state.iterdir()} == {"campaign.sqlite3"}
    with patch.object(host, "campaign_secret", side_effect=AssertionError("credential store reached")), patch.object(
            host, "provision", side_effect=AssertionError("provision reached")), patch.object(
            e, "run", side_effect=AssertionError("turn reached")):
        with patch.object(host, "own_campaign", side_effect=AssertionError("campaign ownership reached")):
            invoke("exact_binding", "verify", descriptor, pin, state)
            invoke("wrong_pin", "run", descriptor, "0" * 64, state, "l2_binding_mismatch", explicit=True)
            for action in ("run", "provision"):
                invoke("default_off_" + action, action, descriptor, pin, state, "l2_live_disabled")
            roots = ("l1_state", "l2_state", "l3_state", "l4_spent_state", "l4_followup_state", "l1_denied_state")
            ids = ("l1_campaign", "l2_campaign", "l3_campaign", "l4_first_campaign", "campaign", None)
            for index, (field, key) in enumerate(zip(roots, ids, strict=True)):
                root = Path(scope[field])
                identifier = scope["prior"][key] if key else live.DENIED_L1_CAMPAIGN
                reason = "l4_binding_mismatch" if index < 4 else "l4c_binding_mismatch"
                for kind, target in (("same", root), ("nested", root / "uncreated-probe")):
                    binding, digest = probe_binding(field + "_" + kind, state_root=str(target))
                    for action in ("run", "cleanup"):
                        invoke(f"{field}_{kind}_{action}", action, binding, digest, target, reason,
                               explicit=action == "run")
                binding, digest = probe_binding(field + "_id", campaign=identifier)
                reason = ("l2_binding_mismatch" if index in (0, 4) else
                          "l4c_binding_mismatch" if index == 5 else "l4_binding_mismatch")
                for action in ("run", "cleanup"):
                    invoke(f"{field}_id_{action}", action, binding, digest, state, reason, explicit=action == "run")
        bound = live.verify_binding(descriptor, pin, state, package=package, live_capable=True)
        assert (bound["prior"]["attempts"], bound["prior"]["reserved_microusd"]) == (5, 100000)
        untouched = inventory(state)
        pristine, consumed = out / "untouched-state", out / "consumed-restart-probe"
        held = out / archive.name
        assert not any(path.exists() for path in (pristine, consumed, held))
        state.rename(pristine)
        try:
            shutil.copytree(pristine, state)
            archive.rename(held)
            try:
                assert not archive.exists()
                invoke("missing_actual_archive_spends_launch", "run", descriptor, pin, state,
                       "l2_artifact_mismatch", explicit=True)
            finally:
                held.rename(archive)
            assert e.digest(archive) == document["archive_sha256"]
            assert {p.name for p in state.iterdir()} == {"campaign.sqlite3", "l4c-launch.json", ".l2-owner"}
            assert e.digest(state / "campaign.sqlite3") == untouched["campaign.sqlite3"]
            assert e.strict_json((state / "l4c-launch.json").read_bytes()) == live.read_launch_binding(
                descriptor, pin, state, case=live.CASE)
            # Use the unmodified shared verifier to confirm the restored real archive is valid.
            assert host.verify_binding(descriptor, pin, state, package=package, live_capable=True,
                case=live.CASE, wire=live.constrained.WIRE, verify_inputs=live.verify_inputs) == bound
            with patch.object(host, "verify_binding", side_effect=AssertionError("restart reached artifact I/O")):
                invoke("restart_after_actual_archive_restored", "run", descriptor, pin, state,
                       "l4c_campaign_consumed", explicit=True)
        finally:
            if state.exists():
                state.rename(consumed)
            pristine.rename(state)
        assert inventory(state) == untouched
        invoke("binding_still_default_off_after_probe", "verify", descriptor, pin, state)

    turns = out / "loopback"
    turns.mkdir()
    # This runner installs its own loopback guard; it never receives live authority.
    suite(package, turns, launcher_check=True, extracted_bound=bound)
    e.write_json(out / "launcher-checks.json", {"checks": evidence, "campaign": bound["campaign"],
        "prior": bound["prior"], "actual_archive_restored": True, "isolated_restart_probe_retained": True,
        "bound_campaign_reservations": 0, "activation_written": False, "keys_created": 0, "provider_calls": 0,
        "loopback": e.strict_json((turns / "verification.json").read_bytes())})
    print(f"{len(evidence)} exact extracted launcher checks PASS", flush=True)


if __name__ == "__main__":
    package, descriptor, pin, state, out = sys.argv[1:]
    main(Path(package), Path(descriptor), pin, Path(state), Path(out))
