"""Default-off L6 paraphrase launcher with seven retained debits."""
from contextlib import closing
from hashlib import sha256
from itertools import combinations
import os
from pathlib import Path
import sqlite3

import r1_l6_offline as offline

l5 = offline.l5
entry, launcher = l5.entry, l5.launcher
CASE = "L6"
PROFILE = "maya.r1.l6.paraphrase.v1"
L5_CAMPAIGN = "b5dd09fd5d184e2290b912393b0aa438"
L5_BINDING = "41db35738d912d8516931dc63d5df41cee5d004c85dc8439e587c2bb5bee3497"
L5_PINS = {
    "l5-launch.json": "4bedade2cd69843c3abfff1de5249bf2bcad1eee386360bf983d0a097b57322a",
    "l5-attempt.json": "6d178d3b4877e1fecab39456010c634668ee2fe02d994dee5dc8281747e3ffb0",
    "campaign.sqlite3": "08d7dfa644e8cfd321053a01cbc35ed59b458e06cfc52dc49bca738085cddaf3",
    "run/report.json": "1f52a52f3e5d1cd1c64a85b0daa884159b5037799e821af498920cdb1bf35958",
    "run/audit.jsonl": "d1a1d2691c8f77934aebc6c632f45c9667465c3719f4887ec081bb1987fb3209",
    "l5-approval.retired.json": "9b3c778d87abb6badc4e8cded8f89f03119bb49400e17fb14eeb895fc98d6e01",
}
SNAPSHOT_PINS = l5.SNAPSHOT_PINS
STATE_KEYS = (*l5.STATE_KEYS, "l5_state")
SPENT_IDS = l5.SPENT_IDS | {L5_CAMPAIGN}
SCOPE_PINS = {"profile": PROFILE, "wire_sha256": offline.WIRE, "wire_bytes": offline.WIRE_BYTES,
              "instruction_sha256": l5.INSTRUCTION_SHA}
TRIAL_PROFILE = (CASE, offline.QUESTION, "R1_ACME", offline.SOURCE, offline.ParaphraseResponseGate)


def scope_paths(scope):
    try:
        # The accepted L5 descriptor, not the prospective L6 descriptor,
        # establishes the historical roots even for cleanup-only operations.
        historical = Path(scope["l5_binding"]).read_bytes()
        if sha256(historical).hexdigest() != L5_BINDING:
            raise ValueError
        old = entry.strict_json(historical)["scope"]
        historical_paths = tuple(Path(old[k]) for k in STATE_KEYS[:-1]) + (Path(old["state_root"]),)
        paths = tuple(Path(scope[k]).resolve() for k in STATE_KEYS)
        state, memory = Path(scope["state_root"]).resolve(), Path(scope["snapshot"]["path"]).resolve()
        if (scope["campaign"] in SPENT_IDS or any(str(p) != scope[k] for k, p in zip(STATE_KEYS, paths))
                or paths != historical_paths or any(p.resolve() != p for p in historical_paths)
                or paths[5] != (paths[0].parent / l5.l4c.DENIED_L1_STATE_NAME).resolve()
                or any(entry.encoded(scope[k]) != entry.encoded(v) for k, v in SCOPE_PINS.items())
                or str(memory) != scope["snapshot"]["path"] or scope["snapshot"]["files"] != SNAPSHOT_PINS
                or not all(entry.separate_snapshot(a, b) for a, b in combinations((*paths, state, memory), 2))):
            raise ValueError
        return paths
    except (KeyError, OSError, TypeError, ValueError):
        raise entry.GateError(403, "l6_binding_mismatch") from None


def verify_l5(state, descriptor_path, prior):
    try:
        ledger = state / "campaign.sqlite3"
        if (os.path.lexists(state / "l5-approval.json")
                or any(os.path.lexists(str(ledger) + s) for s in entry.SQLITE_SIDECARS)
                or any(entry.digest(state / name) != pin for name, pin in L5_PINS.items())):
            raise ValueError
        desc = l5.read_cleanup_binding(descriptor_path, L5_BINDING, state, case="L5")
        scope = desc["scope"]
        read = lambda name: entry.strict_json((state / name).read_bytes())
        claim, retired, launch, report = map(read, ("l5-attempt.json", "l5-approval.retired.json",
                                                   "l5-launch.json", "run/report.json"))
        expected = entry.binding(state, L5_CAMPAIGN, {k: desc[k] for k in ("archive_sha256", "manifest_sha256")},
                                 scope["snapshot"], prior, case="L5", wire=l5.offline.WIRE)
        if (retired.pop("decision") != "approve-one-L5" or scope["prior"] != prior
                or retired.pop("expires_utc", None) is None or retired != claim or claim != expected
                or launch != l5.read_launch_binding(descriptor_path, L5_BINDING, state, case="L5")):
            raise ValueError
        audit = list(map(entry.strict_json, (state / "run/audit.jsonl").read_bytes().splitlines()))
        decision, = [a for a in audit if a["event_type"] == "pilot.operator_decision"]
        terminal, = [a for a in audit if a["event_type"] == "pilot.terminal_outcome"]
        d, t = decision["metadata"], terminal["metadata"]
        result = report["result"]
        usage = {"prompt_tokens": 330, "completion_tokens": 115, "total_tokens": 445}
        if (decision["decision"] != "allow" or terminal["decision"] != "completed" or d["turn"] != t["turn"]
                or any(x["campaign"] != L5_CAMPAIGN for x in (d, t, report))
                or any(x != l5.offline.WIRE for x in (d["body_sha256"], t["body_sha256"], report["wire_sha256"]))
                or report["case"] != "L5" or report["rehearsal"] is not False
                or report["http_attempts"] != 1 or t["http_attempts"] != "1"
                or result["reason"] != "completed" or result["outcome"] != "completed"
                or result["dispatches"] != 1 or t["dispatches"] != "1"
                or result["delivery_committed"] is not True or t["delivery_committed"] != "true"
                or result["audit_unresolved"] is not False or report["provider_response_observed"] is not True
                or t["provider_response_observed"] != "true" or t["terminal_reason"] != "completed"
                or any(not report[k] or report[k] != t[k] for k in ("provider_request_id", "provider_response_id"))
                or any(t[k] != str(v) or report["usage"][k] != v for k, v in usage.items())):
            raise ValueError
        with closing(sqlite3.connect(ledger.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
            if (db.execute("SELECT id, manifest FROM campaign").fetchall() !=
                    [(L5_CAMPAIGN, entry.encoded(dict(entry.trial.TrialCampaign.manifest)))]
                    or db.execute("SELECT turn, wire_hash FROM reservations").fetchall() !=
                    [(t["turn"], l5.offline.WIRE)]):
                raise ValueError
    except (KeyError, OSError, TypeError, ValueError, sqlite3.Error):
        raise entry.GateError(403, "l6_prior_debit_mismatch") from None
    return {**prior, "campaign": L5_CAMPAIGN, "l4c_campaign": prior["campaign"],
            "l4c_ledger_sha256": prior["ledger_sha256"], "ledger_sha256": L5_PINS["campaign.sqlite3"],
            "attempts": 7, "reserved_microusd": 140000}


def verify_inputs(package, archive, archive_sha, manifest_sha, l1_state):
    artifact, l1 = entry.verified_inputs(package, archive, archive_sha, manifest_sha, l1_state)
    manifest = entry.strict_json((package / "manifest.json").read_bytes())
    if any(k.endswith("_authorization") and k != "l6_authorization" for k in manifest):
        raise entry.GateError(403, "l6_binding_mismatch")
    scope = manifest["l6_authorization"]
    paths = scope_paths(scope)
    six = l5.verify_l4c(paths[6], Path(scope["l4c_binding"]), l5.l4c.verify_prior(paths[:5], l1))
    return artifact, verify_l5(paths[7], Path(scope["l5_binding"]), six)


def read_cleanup_binding(path, pin, state, *, case):
    desc = launcher.read_binding(path, pin, state, case=case)
    scope_paths(desc["scope"])
    return desc


def read_launch_binding(path, pin, state, *, case):
    desc = read_cleanup_binding(path, pin, state, case=case)
    return {"schema": "maya.r1.l6.launch.v1", "binding_sha256": pin,
            "campaign": desc["scope"]["campaign"], "state_root": str(state), "wire_sha256": offline.WIRE}


def check_launch(state, bound, *, consume=False, launch_claimed=False):
    marker = state / "l6-launch.json"
    paths = ("l6-attempt.json", "run") if launch_claimed else (marker.name, "l6-attempt.json", "run")
    if any(os.path.lexists(state / name) for name in paths):
        raise entry.GateError(403, "l6_campaign_consumed")
    if consume:
        try:
            entry.write_json(marker, bound)
        except FileExistsError:
            raise entry.GateError(403, "l6_campaign_consumed") from None
    launcher.reject_redirect(state / "l6-approval.json")


def verify_binding(path, pin, state, *, package, allow_consumed=False, live_capable=False, launch_claimed=False):
    receipt = read_launch_binding(path, pin, state, case=CASE)
    if launch_claimed:
        marker = state / "l6-launch.json"
        launcher.reject_redirect(marker)
        if entry.encoded(entry.strict_json(marker.read_bytes())) != entry.encoded(receipt):
            raise entry.GateError(403, "l6_binding_mismatch")
    if not allow_consumed:
        check_launch(state, receipt, launch_claimed=launch_claimed)
    return launcher.verify_binding(path, pin, state, package=package, allow_consumed=allow_consumed,
        live_capable=live_capable, case=CASE, wire=offline.WIRE, verify_inputs=verify_inputs)


def main(argv=None, *, package=None, rehearsal=None):
    return launcher.main(argv, package=package, rehearsal=rehearsal, profile=TRIAL_PROFILE,
        cleanup_binding_reader=read_cleanup_binding, binding_verifier=verify_binding,
        launch_binding_reader=read_launch_binding, check_launch=check_launch)


if __name__ == "__main__":
    raise SystemExit(main())
