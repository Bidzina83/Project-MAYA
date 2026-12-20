"""Verify the four-debit binding with offline, disposable fixtures only."""
from contextlib import redirect_stderr
import io
from pathlib import Path
import shutil
import sys
from unittest.mock import patch

import r1_l4_live_launcher as l4
import check_r1_l4_live as checks


def main():
    probe = checks.probe
    e, evidence = l4.entry, probe.evidence
    assert __debug__ and Path(sys.executable).resolve() == probe.PYTHON
    assert Path(l4.launcher.__file__).resolve() == Path(__file__).resolve().with_name("r1_l2_live_launcher.py")
    evidence.install_guard(python=probe.PYTHON)
    base = probe.BASE
    stem = "maya-r1-l4-live-candidate-1"
    original = base / (stem + "-state")
    original_binding = evidence.read(base / stem / "binding.json")
    old = original_binding["scope"]
    l1_state, l2_state, l3_state = (Path(old[key]) for key in ("l1_state", "l2_state", "l3_state"))
    roots = (*evidence.SPENT, l2_state, l3_state, original, base / stem)
    before = {p: evidence.inventory(p) for p in roots}
    out = base / "r1-l4-followup-source-checks-3"
    out.mkdir()
    try:
        archive_path = Path(original_binding["archive"])
        installed = base / (stem + "-checks") / "extracted/Maya-R1-L4-Live-Candidate-1"
        artifact, l1 = e.verified_inputs(installed, archive_path, original_binding["archive_sha256"],
                                         original_binding["manifest_sha256"], l1_state)
        l3 = l4.verify_l3_debit(l3_state, l4.beacon.verify_l2_debit(l2_state, l1))
        prior = l4.verify_spent_l4_debit(original, l3)
        assert prior["attempts"] == 4 and prior["reserved_microusd"] == 80000
        assert prior["campaign"] == old["campaign"]
        assert len({prior[k] for k in ("campaign", "l1_campaign", "l2_campaign", "l3_campaign")}) == 4
        wordings = checks.check_wording(l4)
        passed = qualify(out, l4, probe, artifact, l1, prior, old, original)
        evidence.write(out / "verification.json", {"prior": prior, "wording": wordings, "checks": passed,
            "build_created": False, "activation_written": False, "keys_created": 0, "provider_calls": 0})
    finally:
        unchanged = {p: evidence.inventory(p) for p in roots} == before
        evidence.write(out / "preservation.json", {"spent_campaigns_and_candidate_unchanged": unchanged})
        assert unchanged


def qualify(out, l4, probe, artifact, l1, prior, old, original):
    e, evidence = l4.entry, probe.evidence
    copy, package, state, memory = (out / name for name in ("spent-copy", "metadata", "campaign", "memory"))
    for folder in (copy, package, state):
        folder.mkdir()
    for name in l4.L4_SPENT_EVIDENCE:
        dest = copy / name
        dest.parent.mkdir(exist_ok=True)
        shutil.copyfile(original / name, dest)
    shutil.copytree(Path(old["snapshot"]["path"]), memory)
    fresh = e.trial.TrialCampaign.initialize(state / "campaign.sqlite3")
    archive = out / "not-built.zip"
    scope = {"case": "L4", "campaign": fresh.campaign_id, "state_root": str(state),
             "prior": prior, "archive": str(archive), **{k: old[k] for k in ("l1_state", "l2_state", "l3_state")},
             "l4_spent_state": str(copy), "snapshot": {"path": str(memory), "files": e.memory_hashes(memory)}}
    manifest, binding = package / "manifest.json", out / "binding.json"
    passed = []

    def flags(values=scope):
        manifest.write_bytes(e.encoded({"live_enabled": False, "key_provisioning_enabled": False,
                                       "l4_live_capable": True, "l4_authorization": values}))
        binding.write_bytes(e.encoded({"schema": "maya.r1.l4.package-binding.v1", "scope": values,
                                       "archive": str(archive), "archive_sha256": artifact["archive_sha256"],
                                       "manifest_sha256": e.digest(manifest)}))
        return ["--binding", str(binding), "--binding-sha256", e.digest(binding),
                "--campaign", values["state_root"]]

    def refuse(label, reason, args, *, actions=("run", "provision"), live=True):
        for action in actions:
            with io.StringIO() as err, redirect_stderr(err):
                assert l4.main([action, *args, *(["--live"] if live else [])], package=package) == 2
                assert err.getvalue().strip() == "l2_refused:" + reason, err.getvalue()
        passed.append(label)

    # Only the absent new archive is substituted. All four debit checks are real.
    with patch.object(e, "verified_inputs", return_value=(artifact, l1)), patch.object(
            l4.launcher, "own_campaign", side_effect=AssertionError("reached campaign lock")):
        args = flags()
        assert l4.main(["verify", *args], package=package) == 0
        passed.append("four-pinned-debits")
        refuse("default-off", "l2_live_disabled", args, live=False)
        for name in l4.L4_SPENT_EVIDENCE:
            path = copy / name
            raw = path.read_bytes()
            path.unlink()
            refuse(name + ":missing", "l4_spent_debit_mismatch", args)
            path.write_bytes(raw + b"\n")
            refuse(name + ":hash-mismatch", "l4_spent_debit_mismatch", args)
            path.write_bytes(raw)
        for name in ("l4-approval.json", *("campaign.sqlite3" + s for s in e.SQLITE_SIDECARS)):
            path = copy / name
            path.touch(exist_ok=False)
            refuse(name + ":present", "l4_spent_debit_mismatch", args)
            path.unlink()
        # A matching digest alone must not bypass the semantic audit join.
        path = copy / "run/audit.jsonl"
        raw = path.read_bytes()
        changed = raw.replace(b'"terminal_reason": "response_invalid"', b'"terminal_reason": "completed"')
        assert changed != raw
        path.write_bytes(changed)
        with patch.dict(l4.L4_SPENT_EVIDENCE, {"run/audit.jsonl": e.digest(path)}):
            refuse("re-pinned-contradictory-audit", "l4_spent_debit_mismatch", args)
        path.write_bytes(raw)
        wrong = {**scope, "prior": {**prior, "attempts": 3, "reserved_microusd": 60000}}
        refuse("understated-budget", "l2_prior_debit_mismatch", flags(wrong))
        missing = {k: v for k, v in scope.items() if k != "l4_spent_state"}
        refuse("old-three-debit-binding", "l4_binding_mismatch", flags(missing))
        refuse("spent-campaign-id", "l2_binding_mismatch", flags({**scope, "campaign": prior["campaign"]}))
        reuse = flags({**scope, "campaign": prior["l2_campaign"]})
        refuse("older-campaign-id", "l4_binding_mismatch", reuse)
        refuse("older-campaign-cleanup", "l4_binding_mismatch", reuse, actions=("cleanup",), live=False)
        for name, candidate in (("same-as-spent", copy), ("below-spent", copy / "nested"),
                                ("above-spent", copy.parent)):
            nested = flags({**scope, "state_root": str(candidate)})
            refuse(name, "l4_binding_mismatch", nested)
            refuse(name + ":cleanup", "l4_binding_mismatch", nested, actions=("cleanup",), live=False)
        assert l4.main(["verify", *flags()], package=package) == 0
    assert {p.name for p in state.iterdir()} == {"campaign.sqlite3"}
    assert not evidence.ledger(fresh.path) and not archive.exists()
    print(f"{len(passed)} binding checks and 16 unchanged wording combinations PASS", flush=True)
    return passed


if __name__ == "__main__":
    main()
