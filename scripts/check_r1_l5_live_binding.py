"""Source-only checks of L5's six-debit and one-launch contract."""
from contextlib import redirect_stderr
from datetime import datetime, timedelta, timezone
import io
from pathlib import Path
import shutil
from unittest.mock import patch


def qualify(out, live):
    e, base = live.entry, out.parent
    stem = "maya-r1-l4-constrained-default-off-1"
    previous = base / stem / "binding.json"
    old = e.strict_json(previous.read_bytes())
    assert e.digest(previous) == live.L4C_BINDING
    paths = tuple(Path(old["scope"][k]) for k in live.STATE_KEYS[:-1]) + (Path(old["scope"]["state_root"]),)
    frozen = base / (stem + "-checks/extracted/Maya-R1-L4-Constrained-Default-Off-1")
    artifact, l1 = e.verified_inputs(frozen, Path(old["archive"]), old["archive_sha256"],
                                    old["manifest_sha256"], paths[0])
    five = live.l4c.verify_prior(paths[:5], l1)
    prior = live.verify_l4c(paths[-1], previous, five)
    assert (prior["attempts"], prior["reserved_microusd"]) == (6, 120000)
    copied, state, package, memory = (out / k for k in ("l4c-copy", "binding-state", "metadata", "binding-memory"))
    for folder in (copied, state, package):
        folder.mkdir()
    for name in live.L4C_PINS:
        target = copied / name
        target.parent.mkdir(exist_ok=True)
        shutil.copyfile(paths[-1] / name, target)
    seed = base / "r1-l5-offline-rehearsal-2/seed"
    memory.mkdir()
    for name in e.SNAPSHOT_FILES:
        shutil.copyfile(seed / name, memory / name)
    assert e.memory_hashes(memory) == live.SNAPSHOT_PINS
    fresh = e.trial.TrialCampaign.initialize(state / "campaign.sqlite3")
    archive, descriptor = out / "not-built.zip", out / "binding-probe.json"
    manifest = package / "manifest.json"
    scope = {**dict(zip(live.STATE_KEYS, map(str, paths))), **live.SCOPE_PINS,
             "case": "L5", "campaign": fresh.campaign_id, "state_root": str(state),
             "archive": str(archive), "prior": prior, "l4c_binding": str(previous),
             "snapshot": {"path": str(memory), "files": live.SNAPSHOT_PINS}}
    checks = ["six_pinned_debits"]

    def flags(s=scope):
        manifest.write_bytes(e.encoded({"live_enabled": False, "key_provisioning_enabled": False,
                                        "l5_live_capable": True, "l5_authorization": s}))
        descriptor.write_bytes(e.encoded({"schema": "maya.r1.l5.package-binding.v1", "scope": s,
            "archive": str(archive), "archive_sha256": artifact["archive_sha256"],
            "manifest_sha256": e.digest(manifest)}))
        return ["--binding", str(descriptor), "--binding-sha256", e.digest(descriptor), "--campaign", s["state_root"]]

    def refuse(label, args, reason, action="run", explicit=True):
        with redirect_stderr(io.StringIO()) as err:
            assert live.main([action, *args, *(["--live"] if explicit else [])], package=package) == 2
            assert err.getvalue().strip() == "l2_refused:" + reason, err.getvalue()
        checks.append(label)

    def source_artifact(p, a, archive_sha, manifest_sha, l1_state):
        assert (p, a, archive_sha, manifest_sha, l1_state) == (
            package, archive, artifact["archive_sha256"], e.digest(manifest), paths[0])
        return {"archive_sha256": archive_sha, "manifest_sha256": manifest_sha}, l1

    with patch.object(e, "verified_inputs", side_effect=source_artifact), patch.object(
            live.launcher, "campaign_secret", side_effect=AssertionError("credential reached")), patch.object(
            live.launcher, "own_campaign", side_effect=AssertionError("ownership reached")):
        args = flags()
        assert live.main(["verify", *args], package=package) == 0
        checks.append("verified_binding")
        for action in ("run", "provision"):
            refuse("default_off_" + action, args, "l2_live_disabled", action, False)
        for field, path in zip(live.STATE_KEYS, paths):
            for target in (path, path / "nested"):
                for action in ("run", "cleanup"):
                    refuse(field + "_" + target.name + "_" + action, flags({**scope, "state_root": str(target)}),
                           "l5_binding_mismatch", action, action == "run")
        for identifier in sorted(live.SPENT_IDS):
            for action in ("run", "cleanup"):
                reason = "l2_binding_mismatch" if identifier in {e.L1_CAMPAIGN, live.L4C_CAMPAIGN} else "l5_binding_mismatch"
                refuse(identifier + "_" + action, flags({**scope, "campaign": identifier}), reason,
                       action, action == "run")
        args = flags()
        bound = live.verify_binding(descriptor, e.digest(descriptor), state, package=package)
        retired_path = paths[-1] / "l4c-approval.retired.json"
        old_approval = e.strict_json(retired_path.read_bytes())
        then = datetime.strptime(old_approval["expires_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        try:
            e.require_activation(state, bound, retired_path, now=then - timedelta(seconds=1))
        except e.GateError as error:
            assert error.code == "l2_activation_required"
        else:
            raise AssertionError("stale approval accepted")
        checks.append("old_approval_rejected")
    # Mutations only touch a disposable copy; the real binding is checked on the positive path above.
    for name in live.L4C_PINS:
        target = copied / name
        raw = target.read_bytes()
        for data in (None, raw + b"\n"):
            target.unlink()
            if data is not None:
                target.write_bytes(data)
            try:
                live.verify_l4c(copied, previous, five)
            except e.GateError as error:
                assert error.code == "l5_prior_debit_mismatch"
            else:
                raise AssertionError("prior evidence accepted")
            if target.exists():
                target.unlink()
            target.write_bytes(raw)
            checks.append(name + ("_missing" if data is None else "_changed"))
    args = flags()
    with patch.object(live.launcher, "campaign_secret", side_effect=AssertionError("credential reached")):
        refuse("missing_archive_spends_launch", args, "l2_artifact_mismatch")
        assert (state / "l5-launch.json").exists()
        with patch.object(e, "verified_inputs", side_effect=source_artifact) as restored:
            live.launcher.verify_binding(descriptor, e.digest(descriptor), state, package=package,
                case=live.CASE, wire=live.offline.WIRE, verify_inputs=live.verify_inputs, live_capable=True)
            refuse("restored_preflight_cannot_restart", args, "l5_campaign_consumed")
            assert restored.call_count == 1
        assert {p.name for p in state.iterdir()} == {"campaign.sqlite3", ".l2-owner", "l5-launch.json"}
    assert not archive.exists()
    e.write_json(out / "binding-checks.json", {"checks": checks, "prior": prior})
    print(f"{len(checks)} binding checks PASS", flush=True)
    return prior
