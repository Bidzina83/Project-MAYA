"""Source-only binding checks; historical evidence is never modified."""
from contextlib import redirect_stderr
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import io
from pathlib import Path
import shutil
from unittest.mock import patch


def qualify(out, live, frozen):
    e, base = live.entry, out.parent
    previous = base / "maya-r1-l5-default-off-1/binding.json"
    old = e.strict_json(previous.read_bytes())
    assert e.digest(previous) == live.L5_BINDING
    paths = tuple(Path(old["scope"][k]) for k in live.STATE_KEYS[:-1]) + (Path(old["scope"]["state_root"]),)
    artifact, l1 = e.verified_inputs(frozen, Path(old["archive"]), old["archive_sha256"],
                                    old["manifest_sha256"], paths[0])
    five = live.l5.l4c.verify_prior(paths[:5], l1)
    six = live.l5.verify_l4c(paths[6], Path(old["scope"]["l4c_binding"]), five)
    prior = live.verify_l5(paths[7], previous, six)
    assert (prior["attempts"], prior["reserved_microusd"]) == (7, 140000)
    state, package, memory = (out / k for k in ("binding-state", "metadata", "binding-memory"))
    for folder in (state, package, memory):
        folder.mkdir()
    for name in e.SNAPSHOT_FILES:
        shutil.copyfile(Path(old["scope"]["snapshot"]["path"]) / name, memory / name)
    assert e.memory_hashes(memory) == live.SNAPSHOT_PINS
    fresh = e.trial.TrialCampaign.initialize(state / "campaign.sqlite3")
    archive, descriptor = out / "not-built.zip", out / "binding-probe.json"
    manifest = package / "manifest.json"
    scope = {**dict(zip(live.STATE_KEYS, map(str, paths))), **live.SCOPE_PINS,
             "case": "L6", "campaign": fresh.campaign_id, "state_root": str(state),
             "archive": str(archive), "prior": prior, "l4c_binding": old["scope"]["l4c_binding"],
             "l5_binding": str(previous), "snapshot": {"path": str(memory), "files": live.SNAPSHOT_PINS}}
    checks = ["seven_pinned_debits"]

    def flags(s=scope, **extra):
        manifest.write_bytes(e.encoded({"live_enabled": False, "key_provisioning_enabled": False,
                                        "l6_live_capable": True, "l6_authorization": s, **extra}))
        descriptor.write_bytes(e.encoded({"schema": "maya.r1.l6.package-binding.v1", "scope": s,
            "archive": str(archive), "archive_sha256": artifact["archive_sha256"],
            "manifest_sha256": e.digest(manifest)}))
        return ["--binding", str(descriptor), "--binding-sha256", e.digest(descriptor), "--campaign", s["state_root"]]

    def refuse(label, args, reasons, action="run", explicit=True):
        with redirect_stderr(io.StringIO()) as err:
            assert live.main([action, *args, *(["--live"] if explicit else [])], package=package) == 2
            assert err.getvalue().strip() in {"l2_refused:" + reason for reason in reasons}, err.getvalue()
        checks.append(label)

    def source_artifact(p, a, archive_sha, manifest_sha, l1_state):
        assert (p, a, archive_sha, manifest_sha, l1_state) == (
            package, archive, artifact["archive_sha256"], e.digest(manifest), paths[0])
        return {"archive_sha256": archive_sha, "manifest_sha256": manifest_sha}, l1

    mismatch = ("l6_binding_mismatch", "l2_binding_mismatch")
    with patch.object(e, "verified_inputs", side_effect=source_artifact), patch.object(
            live.launcher, "campaign_secret", side_effect=AssertionError("credential reached")), patch.object(
            live.launcher, "own_campaign", side_effect=AssertionError("ownership reached")):
        args = flags()
        assert live.main(["verify", *args], package=package) == 0
        checks.append("verified_binding")
        for action in ("run", "provision"):
            refuse("default_off_" + action, args, ("l2_live_disabled",), action, False)
        for field, path in zip(live.STATE_KEYS, paths):
            for index, target in enumerate((path, path / "nested", path.parent)):
                for action in ("run", "cleanup"):
                    refuse(f"{field}_{index}_{action}", flags({**scope, "state_root": str(target)}),
                           mismatch, action, action == "run")
                    refuse(f"{field}_{index}_snapshot_{action}", flags({**scope, "snapshot": {
                        **scope["snapshot"], "path": str(target)}}), mismatch, action, action == "run")
        # Keep the substituted paths mutually disjoint, including the denied L1 sibling.
        substitutes = {key: str(out / "substituted-history" / path.name)
                       for key, path in zip(live.STATE_KEYS, paths)}
        for field, path in zip(live.STATE_KEYS, paths):
            for index, target in enumerate((path, path / "nested", path.parent)):
                for action in ("run", "cleanup"):
                    refuse(f"substituted_{field}_{index}_{action}",
                           flags({**scope, **substitutes, "state_root": str(target)}),
                           ("l6_binding_mismatch",), action, action == "run")
                    refuse(f"substituted_{field}_{index}_snapshot_{action}",
                           flags({**scope, **substitutes, "snapshot": {**scope["snapshot"], "path": str(target)}}),
                           ("l6_binding_mismatch",), action, action == "run")
        altered_binding = out / "altered-l5-binding.json"
        altered_binding.write_bytes(e.encoded({**old, "scope": {**old["scope"], **substitutes}}))
        for key, path in (("missing", out / "missing-l5-binding.json"), ("altered", altered_binding)):
            for action in ("run", "cleanup"):
                refuse(f"{key}_historical_binding_{action}", flags({**scope, "l5_binding": str(path)}),
                       ("l6_binding_mismatch",), action, action == "run")
        for identifier in sorted(live.SPENT_IDS):
            for action in ("run", "cleanup"):
                refuse(identifier + "_" + action, flags({**scope, "campaign": identifier}), mismatch,
                       action, action == "run")
        for case in ("l1", "l2", "l3", "l4", "l4c", "l5"):
            refuse(case + "_authorization", flags(**{case + "_authorization": {}}), mismatch, "verify", False)
        args = flags()
        bound = live.verify_binding(descriptor, e.digest(descriptor), state, package=package)
        retired_path = paths[-1] / "l5-approval.retired.json"
        old_approval = e.strict_json(retired_path.read_bytes())
        then = datetime.strptime(old_approval["expires_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        try:
            e.require_activation(state, bound, retired_path, now=then - timedelta(seconds=1))
        except e.GateError as error:
            assert error.code == "l2_activation_required"
        else:
            raise AssertionError("stale approval accepted")
        checks.append("old_approval_rejected")

    def debit_refused(label):
        try:
            live.verify_l5(paths[-1], previous, six)
        except e.GateError as error:
            assert error.code == "l6_prior_debit_mismatch"
        else:
            raise AssertionError("prior evidence accepted")
        checks.append(label)

    # Inject read faults against the real canonical paths without writing to them.
    read_bytes = Path.read_bytes
    for name in live.L5_PINS:
        target = paths[-1] / name
        raw = target.read_bytes()
        for data in (None, raw + b"\n"):
            def read(path):
                if path != target:
                    return read_bytes(path)
                if data is None:
                    raise FileNotFoundError
                return data
            with patch.object(Path, "read_bytes", read):
                debit_refused(name + ("_missing" if data is None else "_changed"))
    target = paths[-1] / "run/report.json"
    report = e.strict_json(target.read_bytes())
    report["usage"]["total_tokens"] += 1
    data = e.encoded(report)
    with patch.object(Path, "read_bytes", lambda path: data if path == target else read_bytes(path)), patch.dict(
            live.L5_PINS, {"run/report.json": sha256(data).hexdigest()}):
        debit_refused("contradictory_repinned_usage")
    lexists = live.os.path.lexists
    for target in (paths[-1] / "l5-approval.json", *(Path(str(paths[-1] / "campaign.sqlite3") + s)
                                                       for s in e.SQLITE_SIDECARS)):
        with patch.object(live.os.path, "lexists", lambda path: Path(path) == target or lexists(path)):
            debit_refused(target.name)
    args = flags()
    with patch.object(live.launcher, "campaign_secret", side_effect=AssertionError("credential reached")):
        refuse("missing_archive_spends_launch", args, ("l2_artifact_mismatch",))
        assert (state / "l6-launch.json").exists()
        with patch.object(e, "verified_inputs", side_effect=source_artifact) as restored:
            live.launcher.verify_binding(descriptor, e.digest(descriptor), state, package=package,
                case=live.CASE, wire=live.offline.WIRE, verify_inputs=live.verify_inputs, live_capable=True)
            refuse("restored_preflight_cannot_restart", args, ("l6_campaign_consumed",))
            assert restored.call_count == 1
        assert {p.name for p in state.iterdir()} == {"campaign.sqlite3", ".l2-owner", "l6-launch.json"}
    assert not archive.exists()
    e.write_json(out / "binding-checks.json", {"checks": checks, "prior": prior})
    print(f"{len(checks)} binding checks PASS", flush=True)
    return prior
