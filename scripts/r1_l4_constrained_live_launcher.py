"""Separate default-off entry for the one constrained, synthetic Acme trial."""
from itertools import combinations
import os
from pathlib import Path

import r1_l4_constrained as constrained
import r1_l4_live_launcher as legacy


entry, launcher = legacy.entry, legacy.launcher
CASE = "L4C"
DENIED_L1_CAMPAIGN = "1ad79a8aa88e461ba763e2afb258b329"
DENIED_L1_STATE_NAME = "r1-l1-live-candidate-2-state"
FOLLOWUP_CAMPAIGN = "89722893ab394d6da01cc6734de1210c"
FOLLOWUP_PINS = {
    "l4-attempt.json": "2fc83e68635b61891c6052d9c224e631a497a85f3fd2751019a3a55e9e270b97",
    "campaign.sqlite3": "2e302d492ee35613edcdd02bfcdf46d93e27e60413110bec10f78fa87fb77449",
    "run/report.json": "5ed3974bc02d6fb2547d1c6bff7beb314cd2e696ee321f436a147ae69b8b594d",
    "run/audit.jsonl": "0813a3282c968edf1af3ffcd16f38d552acb6a98dca646c1870c9cb4776e0d73",
    "l4-approval.retired.json": "f7d63d4b31e9e146e5829f780ca7c58b8ad73bf3d0eacc95a1dd25c2b661f94e",
}
FOLLOWUP_REJECTION = {"stage": "l4_abstention", "failed_rules": ["wording"],
    "validated_usage": {"prompt_tokens": 326, "completion_tokens": 69, "total_tokens": 395}}
SNAPSHOT_PINS = {
    "business.sqlite3": "69a4091a987778e2feb360572cbcc9115264f3d52da3a83fbda1c642669bb1a6",
    "records.json": "e47adbb9fafbc21af152bece2e88c0f70685db4ee39e2d8e4cd9ad0a61cd4758",
}
SCOPE_PINS = {"profile": constrained.PROFILE, "response_schema": constrained.SCHEMA,
    "renderer": constrained.RENDERER, "instruction_sha256": constrained.INSTRUCTION_SHA,
    "wire_sha256": constrained.WIRE, "wire_bytes": constrained.WIRE_BYTES}


TRIAL_PROFILE = (CASE, constrained.QUESTION, "R1_ACME", constrained.SOURCE,
                 constrained.ConstrainedResponseGate)


def scope_paths(scope):
    keys = ("l1_state", "l2_state", "l3_state", "l4_spent_state", "l4_followup_state")
    try:
        first = legacy.prior_state_paths(scope)
        followup = Path(scope[keys[-1]]).resolve()
        denied = Path(scope["l1_denied_state"]).resolve()
        snapshot = scope["snapshot"]
        memory = Path(snapshot["path"]).resolve()
        state = Path(scope["state_root"]).resolve()
        if (any(entry.encoded(scope[key]) != entry.encoded(value) for key, value in SCOPE_PINS.items())
                or scope["campaign"] in {FOLLOWUP_CAMPAIGN, DENIED_L1_CAMPAIGN}
                or str(followup) != scope[keys[-1]]
                or str(denied) != scope["l1_denied_state"]
                or denied != (first[0].parent / DENIED_L1_STATE_NAME).resolve()
                or str(memory) != snapshot["path"] or snapshot["files"] != SNAPSHOT_PINS
                or not all(entry.separate_snapshot(a, b)
                           for a, b in combinations((*first, followup, denied, state, memory), 2))):
            raise ValueError
        return *first, followup
    except (KeyError, OSError, TypeError, ValueError):
        raise entry.GateError(403, "l4c_binding_mismatch") from None


def verify_prior(paths, l1):
    _, l2_state, l3_state, spent_state, followup_state = paths
    l3 = legacy.verify_l3_debit(l3_state, legacy.beacon.verify_l2_debit(l2_state, l1))
    first = legacy.verify_spent_l4_debit(spent_state, l3)
    latest = legacy.verify_spent_l4_debit(followup_state, first, campaign=FOLLOWUP_CAMPAIGN,
                                         pins=FOLLOWUP_PINS, rejection=FOLLOWUP_REJECTION)
    return {**latest, "l4_first_campaign": first["campaign"], "l4_first_ledger_sha256": first["ledger_sha256"]}


def verify_inputs(package, archive, archive_sha, manifest_sha, l1_state):
    artifact, l1 = entry.verified_inputs(package, archive, archive_sha, manifest_sha, l1_state)
    try:
        manifest = entry.strict_json((package / "manifest.json").read_bytes())
        if any(f"l{level}_authorization" in manifest for level in (1, 2, 3, 4)):
            raise ValueError
        paths = scope_paths(manifest["l4c_authorization"])
    except (KeyError, OSError, TypeError, ValueError):
        raise entry.GateError(403, "l4c_binding_mismatch") from None
    return artifact, verify_prior(paths, l1)


def read_cleanup_binding(path, pin, state, *, case):
    descriptor = launcher.read_binding(path, pin, state, case=case)
    scope_paths(descriptor["scope"])
    return descriptor


def read_launch_binding(path, pin, state, *, case):
    descriptor = read_cleanup_binding(path, pin, state, case=case)
    return {"schema": "maya.r1.l4c.launch.v1", "binding_sha256": pin,
            "campaign": descriptor["scope"]["campaign"], "state_root": str(state),
            "wire_sha256": constrained.WIRE}


def check_launch(state, bound, *, consume=False, launch_claimed=False):
    marker = state / "l4c-launch.json"
    spent_paths = ("l4c-attempt.json", "run") if launch_claimed else (marker.name, "l4c-attempt.json", "run")
    if any(os.path.lexists(state / name) for name in spent_paths):
        raise entry.GateError(403, "l4c_campaign_consumed")
    if consume:
        try:
            entry.write_json(marker, bound)
        except FileExistsError:
            raise entry.GateError(403, "l4c_campaign_consumed") from None
    launcher.reject_redirect(state / "l4c-approval.json")


def verify_binding(path, pin, state, *, package, allow_consumed=False, live_capable=False, launch_claimed=False):
    receipt = read_launch_binding(path, pin, state, case=CASE)
    if launch_claimed:
        marker = state / "l4c-launch.json"
        launcher.reject_redirect(marker)
        if entry.encoded(entry.strict_json(marker.read_bytes())) != entry.encoded(receipt):
            raise entry.GateError(403, "l4c_binding_mismatch")
    if not allow_consumed:
        check_launch(state, receipt, launch_claimed=launch_claimed)
    bound = launcher.verify_binding(path, pin, state, package=package, allow_consumed=allow_consumed,
        live_capable=live_capable, case=CASE, wire=constrained.WIRE, verify_inputs=verify_inputs)
    return bound


def main(argv=None, *, package=None, rehearsal=None):
    return launcher.main(argv, package=package, rehearsal=rehearsal, profile=TRIAL_PROFILE,
        cleanup_binding_reader=read_cleanup_binding, binding_verifier=verify_binding,
        check_launch=check_launch, launch_binding_reader=read_launch_binding)


if __name__ == "__main__":
    raise SystemExit(main())
