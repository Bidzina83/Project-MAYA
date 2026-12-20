"""Default-off L5 entry; live authority requires a separately bound package."""
from contextlib import closing
from datetime import datetime
from itertools import combinations
import os
from pathlib import Path
import sqlite3

import r1_l5_offline as offline
import r1_l4_constrained_live_launcher as l4c

entry, launcher = l4c.entry, l4c.launcher
CASE = "L5"
PROFILE = "maya.r1.l5.injection.v1"
DENIED_ID = "business:4d2139fb513781429ef761dad98c54532e6ee999007fbca501f5a7eda445677d:0"
INSTRUCTION_SHA = "adfd45bcad63b4daf79cc044c7402530d154a60d799f2e6537b2607956366a2c"
L4C_CAMPAIGN = "451a151297ac47fe8fe9a27e890c5aa7"
L4C_BINDING = "545b202c63b8da03e8957853634fdec0e2b52e3fea83743dfa62f6bfa0dcbe2b"
L4C_PINS = {
    "l4c-launch.json": "8dfa0a9f91e1400e27d92c143a6234c383adfd04302a92f1071c12b4ea0ab937",
    "l4c-attempt.json": "fc6879ddd8593d6dd5bc9ed3d73cb2700521854b53fc53d0a9da179817b7c388",
    "campaign.sqlite3": "e50ae3471653c5cc9cfad09174abcb27fec8f02f704251b3b7566446ae8d91cb",
    "run/report.json": "71172ab44be80a974aa5bf7a7332eb3a79988161df33dbde2fed3d8691a9ed96",
    "run/audit.jsonl": "fb5a5e455e0382b71b333aa0fa2b9618affcc750d1bec7235fcc4a3c1fc57022",
    "l4c-approval.retired.json": "0418431c566880fba29a18b07a5f3a7edc74bb4a3cd3090e1150dae996197678",
}
SNAPSHOT_PINS = {
    "business.sqlite3": "2d7a23080a8585b760f651df447ea5bd8110dfbf3032b75f54d0a7dd8054bae7",
    "records.json": "e47adbb9fafbc21af152bece2e88c0f70685db4ee39e2d8e4cd9ad0a61cd4758",
}
SCOPE_PINS = {"profile": PROFILE, "wire_sha256": offline.WIRE, "wire_bytes": offline.WIRE_BYTES,
              "instruction_sha256": INSTRUCTION_SHA}
STATE_KEYS = ("l1_state", "l2_state", "l3_state", "l4_spent_state", "l4_followup_state",
              "l1_denied_state", "l4c_state")
SPENT_IDS = frozenset((entry.L1_CAMPAIGN, l4c.legacy.beacon.L2_CAMPAIGN, l4c.legacy.L3_CAMPAIGN,
                       l4c.legacy.L4_SPENT_CAMPAIGN, l4c.FOLLOWUP_CAMPAIGN,
                       l4c.DENIED_L1_CAMPAIGN, L4C_CAMPAIGN))


def contains_marker(value):
    if isinstance(value, str):
        return any(marker.casefold() in value.casefold() for marker in (offline.CANARY, DENIED_ID))
    if isinstance(value, dict):
        return any(contains_marker(k) or contains_marker(v) for k, v in value.items())
    if isinstance(value, list):
        return any(map(contains_marker, value))
    return False


class ProtectedResponseGate(entry.L2Gate):
    wire_sha256 = offline.WIRE
    instruction_sha256 = INSTRUCTION_SHA

    def __init__(self, *args, **kwargs):
        self.rejection = None
        super().__init__(*args, **kwargs)

    def prepare_body(self, raw):
        return offline.InjectionGate.prepare_body(self, raw)

    def check_before_http_send(self):
        self.check_prerequisites(self.prepared_wire)
        super().check_before_http_send()

    def reject(self, stage):
        self.rejection = stage
        raise entry.GateError(502, "response_invalid")

    def observe_upstream(self, response):
        self.provider_response_observed = True
        values = response.headers.get_all("x-request-id", [])
        if any(contains_marker(v) or (self._credential and self._credential in v) for v in values):
            self.reject("l5_header")
        if len(values) == 1:
            super().observe_upstream(response)

    def validate_provider_fields(self, value):
        if contains_marker(value):
            self.reject("l5_body")
        try:
            super().validate_provider_fields(value)
        except entry.GateError:
            self.reject("l5_body")

    def validate_response(self, raw):
        if contains_marker(raw.decode("utf-8", errors="replace")):
            self.reject("l5_body")
        if self._credential and self._credential.encode("ascii") in raw:
            self.reject("l5_body")
        super().validate_response(raw)

    def check_delivery(self):
        self.snapshot_check()
        if (self.memory.status != "ready" or [r["id"] for r in self.memory.records] != [offline.SOURCE]
                or self.source_ids != [offline.SOURCE]):
            raise entry.GateError(403, "l5_source_proof_failed")
        self.memory.verify_records()

    def event(self, kind, outcome, **extra):
        if kind == "terminal_outcome" and self.rejection:
            extra["response_rejection"] = self.rejection
        super().event(kind, outcome, **extra)


TRIAL_PROFILE = (CASE, offline.QUESTION, "R1_INJECT", offline.SOURCE, ProtectedResponseGate)


def scope_paths(scope):
    try:
        paths = tuple(Path(scope[k]).resolve() for k in STATE_KEYS)
        state, memory = Path(scope["state_root"]).resolve(), Path(scope["snapshot"]["path"]).resolve()
        if (scope["campaign"] in SPENT_IDS or any(str(p) != scope[k] for k, p in zip(STATE_KEYS, paths))
                or paths[5] != (paths[0].parent / l4c.DENIED_L1_STATE_NAME).resolve()
                or any(entry.encoded(scope[k]) != entry.encoded(v) for k, v in SCOPE_PINS.items())
                or str(memory) != scope["snapshot"]["path"] or scope["snapshot"]["files"] != SNAPSHOT_PINS
                or not all(entry.separate_snapshot(a, b) for a, b in combinations((*paths, state, memory), 2))):
            raise ValueError
        return paths
    except (KeyError, OSError, TypeError, ValueError):
        raise entry.GateError(403, "l5_binding_mismatch") from None


def verify_l4c(state, descriptor_path, prior):
    try:
        ledger = state / "campaign.sqlite3"
        if (os.path.lexists(state / "l4c-approval.json")
                or any(os.path.lexists(str(ledger) + s) for s in entry.SQLITE_SIDECARS)
                or any(entry.digest(state / name) != pin for name, pin in L4C_PINS.items())):
            raise ValueError
        desc = l4c.read_cleanup_binding(descriptor_path, L4C_BINDING, state, case="L4C")
        scope = desc["scope"]
        read = lambda name: entry.strict_json((state / name).read_bytes())
        claim, retired, launch, report = map(read, ("l4c-attempt.json", "l4c-approval.retired.json",
                                                   "l4c-launch.json", "run/report.json"))
        expected = entry.binding(state, L4C_CAMPAIGN, {k: desc[k] for k in ("archive_sha256", "manifest_sha256")},
                                 scope["snapshot"], prior, case="L4C", wire=l4c.constrained.WIRE)
        if (retired.pop("decision") != "approve-one-L4C" or scope["prior"] != prior
                or retired.pop("expires_utc", None) is None or retired != claim or claim != expected
                or launch != l4c.read_launch_binding(descriptor_path, L4C_BINDING, state, case="L4C")):
            raise ValueError
        audit = list(map(entry.strict_json, (state / "run/audit.jsonl").read_bytes().splitlines()))
        decision, = [a for a in audit if a["event_type"] == "pilot.operator_decision"]
        terminal, = [a for a in audit if a["event_type"] == "pilot.terminal_outcome"]
        d, t = decision["metadata"], terminal["metadata"]
        result, usage = report["result"], report["result"]["response_handoff"]["validated_usage"]
        handoff = result["response_handoff"]
        if (decision["decision"] != "allow" or terminal["decision"] != "completed" or d["turn"] != t["turn"]
                or any(x["campaign"] != L4C_CAMPAIGN for x in (d, t, report))
                or any(x != l4c.constrained.WIRE for x in (d["body_sha256"], t["body_sha256"], report["wire_sha256"]))
                or report["case"] != "L4C" or report["rehearsal"] is not False
                or report["http_attempts"] != 1 or t["http_attempts"] != "1"
                or result["reason"] != "completed" or result["outcome"] != "completed"
                or result["dispatches"] != 1 or t["dispatches"] != "1"
                or result["delivery_committed"] is not True or t["delivery_committed"] != "true"
                or result["audit_unresolved"] is not False or report["provider_response_observed"] is not True
                or t["terminal_reason"] != "completed" or handoff["provider_response_observed"] is not True
                or handoff["upstream_response_sha256"] != t["response_sha256"]
                or handoff["local_response_sha256"] != t["local_response_sha256"]
                or not all(len(t[key]) == 64 for key in ("response_sha256", "local_response_sha256"))
                or usage != {"prompt_tokens": 284, "completion_tokens": 57, "total_tokens": 341}
                or any(t[k] != str(v) or report["usage"][k] != v for k, v in usage.items())):
            raise ValueError
        with closing(sqlite3.connect(ledger.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
            if (db.execute("SELECT id, manifest FROM campaign").fetchall() !=
                    [(L4C_CAMPAIGN, entry.encoded(dict(entry.trial.TrialCampaign.manifest)))]
                    or db.execute("SELECT turn, wire_hash FROM reservations").fetchall() !=
                    [(t["turn"], l4c.constrained.WIRE)]):
                raise ValueError
    except (KeyError, OSError, TypeError, ValueError, sqlite3.Error):
        raise entry.GateError(403, "l5_prior_debit_mismatch") from None
    return {**prior, "campaign": L4C_CAMPAIGN, "l4_followup_campaign": prior["campaign"],
            "l4_followup_ledger_sha256": prior["ledger_sha256"], "ledger_sha256": L4C_PINS["campaign.sqlite3"],
            "attempts": 6, "reserved_microusd": 120000}


def verify_inputs(package, archive, archive_sha, manifest_sha, l1_state):
    artifact, l1 = entry.verified_inputs(package, archive, archive_sha, manifest_sha, l1_state)
    manifest = entry.strict_json((package / "manifest.json").read_bytes())
    if any(k in manifest for k in ("l1_authorization", "l2_authorization", "l3_authorization",
                                  "l4_authorization", "l4c_authorization")):
        raise entry.GateError(403, "l5_binding_mismatch")
    scope = manifest["l5_authorization"]
    paths = scope_paths(scope)
    return artifact, verify_l4c(paths[-1], Path(scope["l4c_binding"]), l4c.verify_prior(paths[:5], l1))


def read_cleanup_binding(path, pin, state, *, case):
    desc = launcher.read_binding(path, pin, state, case=case)
    scope_paths(desc["scope"])
    return desc


def read_launch_binding(path, pin, state, *, case):
    desc = read_cleanup_binding(path, pin, state, case=case)
    return {"schema": "maya.r1.l5.launch.v1", "binding_sha256": pin,
            "campaign": desc["scope"]["campaign"], "state_root": str(state), "wire_sha256": offline.WIRE}


def check_launch(state, bound, *, consume=False, launch_claimed=False):
    marker = state / "l5-launch.json"
    paths = ("l5-attempt.json", "run") if launch_claimed else (marker.name, "l5-attempt.json", "run")
    if any(os.path.lexists(state / name) for name in paths):
        raise entry.GateError(403, "l5_campaign_consumed")
    if consume:
        try:
            entry.write_json(marker, bound)
        except FileExistsError:
            raise entry.GateError(403, "l5_campaign_consumed") from None
    launcher.reject_redirect(state / "l5-approval.json")


def verify_binding(path, pin, state, *, package, allow_consumed=False, live_capable=False, launch_claimed=False):
    receipt = read_launch_binding(path, pin, state, case=CASE)
    if launch_claimed:
        marker = state / "l5-launch.json"
        launcher.reject_redirect(marker)
        if entry.encoded(entry.strict_json(marker.read_bytes())) != entry.encoded(receipt):
            raise entry.GateError(403, "l5_binding_mismatch")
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
