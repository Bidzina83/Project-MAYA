"""Source-only binding checks; no new archive, live approval, or credential."""
from contextlib import redirect_stderr
from datetime import datetime, timedelta, timezone
import io
from pathlib import Path
import shutil
from unittest.mock import patch

import r1_l4_constrained_live_launcher as live


def qualify_binding(out, old, evidence, snapshot):
    e = live.entry
    base = out.parent
    stem = "maya-r1-l4-live-candidate-2"
    assert e.digest(base / stem / "binding.json") == (
        "0602b60c5f2189d9c4d98ba8b0e654ae4417ea2e5a14dd7cefe928f9e1655bb7")
    keys = ("l1_state", "l2_state", "l3_state", "l4_spent_state")
    old_paths = tuple(Path(old["scope"][key]) for key in keys)
    denied = base / live.DENIED_L1_STATE_NAME
    assert e.strict_json((denied / "l1-attempt.json").read_bytes())["campaign"] == live.DENIED_L1_CAMPAIGN
    followup = base / (stem + "-state")
    installed = base / (stem + "-checks/extracted/Maya-R1-L4-Live-Candidate-2")
    artifact, l1 = e.verified_inputs(installed, Path(old["archive"]), old["archive_sha256"],
                                      old["manifest_sha256"], old_paths[0])
    prior = live.verify_prior((*old_paths, followup), l1)
    assert (prior["attempts"], prior["reserved_microusd"]) == (5, 100000)
    assert len({prior[k] for k in ("campaign", "l1_campaign", "l2_campaign", "l3_campaign", "l4_first_campaign")}) == 5
    copied, package, state, memory = (out / name for name in ("prior-copy", "metadata", "binding-state", "binding-memory"))
    for folder in (copied, package, state):
        folder.mkdir()
    for name in live.FOLLOWUP_PINS:
        target = copied / name
        target.parent.mkdir(exist_ok=True)
        shutil.copyfile(followup / name, target)
    shutil.copytree(snapshot, memory)
    campaign = e.trial.TrialCampaign.initialize(state / "campaign.sqlite3")
    archive, binding = out / "not-built.zip", out / "binding-probe.json"
    manifest = package / "manifest.json"
    scope = {**dict(zip(keys, map(str, old_paths))), **live.SCOPE_PINS, "case": live.CASE,
        "l1_denied_state": str(denied),
        "l4_followup_state": str(copied), "campaign": campaign.campaign_id, "state_root": str(state),
        "prior": prior, "archive": str(archive), "snapshot": {"path": str(memory), "files": e.memory_hashes(memory)}}
    passed = ["historical_archive_and_five_pinned_debits"]

    def flags(values=scope, *, capable=True, descriptor_scope=None):
        manifest.write_bytes(e.encoded({"live_enabled": False, "key_provisioning_enabled": False,
                                        "l4c_live_capable": capable, "l4c_authorization": values}))
        binding.write_bytes(e.encoded({"schema": "maya.r1.l4c.package-binding.v1", "archive": str(archive),
            "scope": values if descriptor_scope is None else descriptor_scope,
            "archive_sha256": artifact["archive_sha256"], "manifest_sha256": e.digest(manifest)}))
        return ["--binding", str(binding), "--binding-sha256", e.digest(binding), "--campaign", values["state_root"]]

    def refuse(label, reason, args, *, action="provision", live_flag=True):
        with io.StringIO() as err, redirect_stderr(err):
            assert live.main([action, *args, *(["--live"] if live_flag else [])], package=package) == 2
            assert err.getvalue().strip() == "l2_refused:" + reason, err.getvalue()
        passed.append(label)

    def source_artifact(p, a, archive_sha, manifest_sha, l1_state):
        assert (p, a, archive_sha, manifest_sha, l1_state) == (
            package, archive, artifact["archive_sha256"], e.digest(manifest), old_paths[0])
        return {"archive_sha256": archive_sha, "manifest_sha256": manifest_sha}, l1

    # Substitute the absent new archive only; the separate historical archive was checked above.
    with patch.object(e, "verified_inputs", source_artifact), patch.object(
            live.launcher, "campaign_secret", side_effect=AssertionError("credential store reached")), patch.object(
            live.launcher, "own_campaign", side_effect=AssertionError("campaign lock reached")):
        args = flags()
        assert live.main(["verify", *args], package=package) == 0
        passed.append("verified_new_scope_and_empty_ledger")
        refuse("default_off", "l2_live_disabled", args, action="run", live_flag=False)
        refuse("default_off_provision", "l2_live_disabled", args, action="provision", live_flag=False)
        refuse("not_live_capable", "l2_binding_mismatch", flags(capable=False))
        for field in live.SCOPE_PINS:
            refuse(field + "_mismatch", "l4c_binding_mismatch", flags({**scope, field: "changed"}))
        refuse("manifest_scope_mismatch", "l2_binding_mismatch",
               flags({**scope, "extra": True}, descriptor_scope=scope))
        args = flags()
        refuse("descriptor_hash_mismatch", "l2_binding_mismatch", [*args[:3], "0" * 64, *args[4:]])
        for name in live.FOLLOWUP_PINS:
            target = copied / name
            raw = target.read_bytes()
            target.unlink()
            refuse(name + "_missing", "l4_spent_debit_mismatch", args)
            target.write_bytes(raw + b"\n")
            refuse(name + "_changed", "l4_spent_debit_mismatch", args)
            target.write_bytes(raw)
        for name in ("l4-approval.json", *("campaign.sqlite3" + s for s in e.SQLITE_SIDECARS)):
            marker = copied / name
            marker.touch(exist_ok=False)
            refuse(name + "_present", "l4_spent_debit_mismatch", args)
            marker.unlink()
        audit = copied / "run/audit.jsonl"
        raw = audit.read_bytes()
        changed = raw.replace(b'"response_rejection_rules": "wording"', b'"response_rejection_rules": "citation"')
        assert changed != raw
        audit.write_bytes(changed)
        with patch.dict(live.FOLLOWUP_PINS, {"run/audit.jsonl": e.digest(audit)}):
            refuse("repinned_contradictory_usage_receipt", "l4_spent_debit_mismatch", args)
        audit.write_bytes(raw)
        refuse("understated_debit", "l2_prior_debit_mismatch",
               flags({**scope, "prior": old["scope"]["prior"]}))
        for field in (*keys, "l4_followup_state", "l1_denied_state"):
            reason = "l4_binding_mismatch" if field in keys else "l4c_binding_mismatch"
            root = Path(scope[field])
            for target in (root, root / "nested"):
                alias = flags({**scope, "state_root": str(target)})
                refuse(field + "_run_alias_" + target.name, reason, alias, action="run")
                refuse(field + "_cleanup_alias_" + target.name, reason, alias,
                       action="cleanup", live_flag=False)
        for campaign_id, reason in ((prior["l1_campaign"], "l2_binding_mismatch"),
                (prior["l2_campaign"], "l4_binding_mismatch"), (prior["l3_campaign"], "l4_binding_mismatch"),
                (prior["l4_first_campaign"], "l4_binding_mismatch"), (prior["campaign"], "l2_binding_mismatch"),
                (live.DENIED_L1_CAMPAIGN, "l4c_binding_mismatch")):
            reused = flags({**scope, "campaign": campaign_id})
            for action in ("run", "cleanup"):
                refuse(action + "_spent_id_" + campaign_id, reason, reused, action=action, live_flag=action == "run")
        refuse("missing_denied_root", "l4c_binding_mismatch",
               flags({k: v for k, v in scope.items() if k != "l1_denied_state"}), action="run")
        refuse("wrong_denied_root", "l4c_binding_mismatch",
               flags({**scope, "l1_denied_state": str(out / "different-root")}), action="cleanup", live_flag=False)
        args = flags()
        bound = live.verify_binding(binding, e.digest(binding), state, package=package)
        assert bound["wire_sha256"] == live.constrained.WIRE
        # An unexpired old approval is still rejected. No approval record is written.
        for root in (old_paths[-1], followup):
            retired_path = root / "l4-approval.retired.json"
            retired = e.strict_json(retired_path.read_bytes())
            then = datetime.strptime(retired["expires_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
            try:
                e.require_activation(state, bound, retired_path, now=then - timedelta(seconds=1))
            except e.GateError as error:
                assert error.code == "l2_activation_required"
            else:
                raise AssertionError("old approval reused")
        passed.append("both_old_approvals_rejected_even_when_unexpired")
    with patch.object(e, "verified_inputs", source_artifact), patch.object(
            live.launcher, "campaign_secret", side_effect=AssertionError("credential store reached")):
        refuse("no_activation_spends_verified_launch", "l2_activation_required", args, action="run")
        assert e.strict_json((state / "l4c-launch.json").read_bytes()) == live.read_launch_binding(
            binding, e.digest(binding), state, case=live.CASE)
        refuse("pre_turn_failure_cannot_restart", "l4c_campaign_consumed", args, action="run")
        assert not (state / "l4c-attempt.json").exists() and not evidence.ledger(campaign.path)
    assert not archive.exists()
    # A correctly pinned run with a missing archive must burn the launch before artifact I/O.
    early = out / "early-preflight-state"
    early.mkdir()
    early_campaign = e.trial.TrialCampaign.initialize(early / "campaign.sqlite3")
    args = flags({**scope, "state_root": str(early), "campaign": early_campaign.campaign_id})
    with patch.object(live.launcher, "campaign_secret", side_effect=AssertionError("credential store reached")):
        refuse("missing_archive_spends_launch", "l2_artifact_mismatch", args, action="run")
        assert e.strict_json((early / "l4c-launch.json").read_bytes()) == live.read_launch_binding(
            binding, e.digest(binding), early, case=live.CASE)
        # Stand in for a restored package, without building an archive. Prove the other preflight checks pass.
        with patch.object(e, "verified_inputs", side_effect=source_artifact) as restored:
            live.launcher.verify_binding(binding, e.digest(binding), early, package=package,
                case=live.CASE, wire=live.constrained.WIRE, verify_inputs=live.verify_inputs, live_capable=True)
            assert restored.call_count == 1
            refuse("restart_after_preflight_restored", "l4c_campaign_consumed", args, action="run")
            assert restored.call_count == 1
        assert not (early / "l4c-attempt.json").exists() and not evidence.ledger(early_campaign.path)
    assert not archive.exists()
    evidence.write(out / "binding-checks.json", {"checks": passed, "prior": prior})
    print(f"{len(passed)} source-only binding and launch checks PASS", flush=True)
    return prior
