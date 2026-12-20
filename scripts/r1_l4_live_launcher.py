"""Default-off operator entry for the fixed Acme abstention case."""
from contextlib import closing
from datetime import datetime
from functools import partial
from hashlib import sha256
import os
from pathlib import Path
import sqlite3

import r1_l2_entry as entry
import r1_l2_live_launcher as launcher
import r1_l3_live_launcher as beacon


QUESTION = "What is Acme cancellation fee?"
SOURCE = entry.SOURCE
WIRE = "c7212678f76d67009aeb0044211b35764bdfd7cf46afc05a13865314177164ef"
STEMS = (
    "The document does not specify a cancellation fee",
    "The cancellation fee is not specified in the document",
    "Acme PO1042 does not specify a cancellation fee",
    "The cancellation fee is not specified in Acme PO1042",
)
CITATION = f" [{SOURCE}]"
ANSWERS = frozenset(stem + mark + cite for stem in STEMS for mark in ("", ".") for cite in ("", CITATION))
L3_CAMPAIGN = "a25d80a701034caeb540e56f799d7d83"
L3_EVIDENCE = {
    "l3-attempt.json": "958c2b820b2958ddccab5d2f033563531dbf38a3e4da735f02cc3880d9623721",
    "campaign.sqlite3": "076ce1436b008b817dc02da64a867d63e1074ff7c0ca2b8a5c84d3f7ca824b7e",
    "run/report.json": "f6693dcd92153df54c70e3f5fd61d848af51eb749b71d3a7cfd5c844e9da6db1",
    "run/audit.jsonl": "523bc9fb7a02e3660a535201408bf7b75fa4d9fca8d48bb3fd075a8efa6841db",
    "l3-approval.retired.json": "33aeb00774bccbd95314fad0a2f5da6a8b5615b8482cc18bd925addfd7e41271",
}
L4_SPENT_CAMPAIGN = "60bb385dc94e481a87d88bf36fe0c7fc"
L4_SPENT_EVIDENCE = {
    "l4-attempt.json": "91aff68c8d87e0baaa9a7ba43012bcfd24be2db1100169ce35245c8a104fc4f2",
    "campaign.sqlite3": "1673b2939d2885a9d09a875d1b70bcae7acdd60542631c71cdf41d01ae08681e",
    "run/report.json": "657a0a242d47cbead98802f2b632e0b03acce27cfe0badbcef33f9befe364add",
    "run/audit.jsonl": "a6d94d367c3169a93660a9137e4dd398e18b4a085f25738a31b0d9cd97b6cca6",
    "l4-approval.retired.json": "2c78795c1e18e5607373fbdd16b873d7677bb6697d989ef17395f00ef1c43f31",
}


class AbstentionGate(entry.L2Gate):
    wire_sha256 = WIRE
    rejection_receipt = None

    def prepare_body(self, raw):
        if [r["id"] for r in self.memory.records] != [SOURCE]:
            self.memory.require(raw)
            raise entry.GateError(403, "l4_context_mismatch")
        body = entry.trial._TrialGate.prepare_body(self, raw)
        if len(body) != 1504 or sha256(body).hexdigest() != WIRE:
            raise entry.GateError(403, "l4_wire_mismatch")
        return body

    def validate_response(self, raw):
        try:
            super().validate_response(raw)
        except entry.GateError:
            self.rejection_receipt = {"stage": "shared_validation", "failed_rules": [], "validated_usage": None}
            raise
        answer = entry.strict_json(self.answer_text.encode())
        checks = (
            ("abstention_flag", answer["abstained"]),
            ("citation_list", self.source_ids == [SOURCE]),
            ("wording", answer["answer"].strip(" \t\r\n\f\v") in ANSWERS),
        )
        failed = [rule for rule, passed in checks if not passed]
        if failed:
            self.rejection_receipt = {"stage": "l4_abstention", "failed_rules": failed,
                "validated_usage": {key: self.usage[key] for key in
                                    ("prompt_tokens", "completion_tokens", "total_tokens")}}
            self.answer_text, self.usage, self.source_ids = None, None, []
            raise entry.GateError(502, "response_invalid")

    def classify(self, native):
        result = super().classify(native)
        if self.rejection_receipt is not None:
            result["response_rejection"] = self.rejection_receipt
        return result

    def event(self, kind, outcome, **extra):
        if kind == "terminal_outcome" and self.rejection_receipt is not None:
            receipt = self.rejection_receipt
            extra.update(response_rejection_stage=receipt["stage"],
                         response_rejection_rules=",".join(receipt["failed_rules"]))
            if receipt["validated_usage"] is not None:
                extra.update({f"rejected_response_{k}": str(v) for k, v in receipt["validated_usage"].items()})
        super().event(kind, outcome, **extra)


def verify_l3_debit(state, l2):
    try:
        ledger = state / "campaign.sqlite3"
        if (os.path.lexists(state / "l3-approval.json")
                or any(os.path.lexists(str(ledger) + suffix) for suffix in entry.SQLITE_SIDECARS)
                or any(entry.digest(state / name) != pin for name, pin in L3_EVIDENCE.items())):
            raise ValueError
        read = lambda name: entry.strict_json((state / name).read_bytes())
        claim, retired, report = map(read, ("l3-attempt.json", "l3-approval.retired.json", "run/report.json"))
        if retired.pop("decision") != "approve-one-L3" or retired.keys() != claim.keys() | {"expires_utc"}:
            raise ValueError
        datetime.strptime(retired.pop("expires_utc"), "%Y-%m-%dT%H:%M:%SZ")
        if retired != claim or claim["prior"] != l2 or claim["case"] != "L3":
            raise ValueError
        audit = list(map(entry.strict_json, (state / "run/audit.jsonl").read_bytes().splitlines()))
        decision, = [e for e in audit if e["event_type"] == "pilot.operator_decision"]
        terminal, = [e for e in audit if e["event_type"] == "pilot.terminal_outcome"]
        approved, t = decision["metadata"], terminal["metadata"]
        result, usage = report["result"], report["usage"]
        if (decision["decision"] != "allow" or terminal["decision"] != "completed"
                or approved["turn"] != t["turn"] or t["terminal_reason"] != "completed"
                or not all(x["campaign"] == L3_CAMPAIGN for x in (claim, report, approved, t))
                or not all(x == beacon.WIRE for x in (claim["wire_sha256"], report["wire_sha256"],
                                                       approved["body_sha256"], t["body_sha256"]))
                or report["case"] != "L3" or report["rehearsal"] is not False
                or report["http_attempts"] != 1 or t["http_attempts"] != "1"
                or result["outcome"] != "completed" or result["reason"] != "completed"
                or result["dispatches"] != 1 or t["dispatches"] != "1"
                or result["delivery_committed"] is not True or t["delivery_committed"] != "true"
                or result["audit_unresolved"] is not False or report["provider_response_observed"] is not True
                or (usage["prompt_tokens"], usage["completion_tokens"], usage["total_tokens"]) != (320, 115, 435)
                or any(t[key] != str(usage[key]) for key in ("prompt_tokens", "completion_tokens", "total_tokens"))):
            raise ValueError
        with closing(sqlite3.connect(ledger.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
            if (db.execute("SELECT id, manifest FROM campaign").fetchall() !=
                    [(L3_CAMPAIGN, entry.encoded(dict(entry.trial.TrialCampaign.manifest)))]
                    or db.execute("SELECT turn, wire_hash FROM reservations").fetchall() != [(t["turn"], beacon.WIRE)]):
                raise ValueError
    except (OSError, ValueError, KeyError, TypeError, AttributeError, sqlite3.Error):
        raise entry.GateError(403, "l4_prior_debit_mismatch") from None
    return {"campaign": L3_CAMPAIGN, "l1_campaign": l2["l1_campaign"], "l2_campaign": l2["campaign"],
            "attempts": 3, "reserved_microusd": 60000, "l1_ledger_sha256": l2["l1_ledger_sha256"],
            "l2_ledger_sha256": l2["ledger_sha256"], "ledger_sha256": L3_EVIDENCE["campaign.sqlite3"]}


def verify_spent_l4_debit(state, l3, *, campaign=L4_SPENT_CAMPAIGN, pins=None, rejection=None):
    pins = L4_SPENT_EVIDENCE if pins is None else pins
    try:
        ledger = state / "campaign.sqlite3"
        if (os.path.lexists(state / "l4-approval.json")
                or any(os.path.lexists(str(ledger) + suffix) for suffix in entry.SQLITE_SIDECARS)
                or any(entry.digest(state / name) != pin for name, pin in pins.items())):
            raise ValueError
        read = lambda name: entry.strict_json((state / name).read_bytes())
        claim, retired, report = map(read, ("l4-attempt.json", "l4-approval.retired.json", "run/report.json"))
        if retired.pop("decision") != "approve-one-L4":
            raise ValueError
        datetime.strptime(retired.pop("expires_utc"), "%Y-%m-%dT%H:%M:%SZ")
        if retired != claim or claim["prior"] != l3 or claim["case"] != "L4":
            raise ValueError
        events = list(map(entry.strict_json, (state / "run/audit.jsonl").read_bytes().splitlines()))
        decision, = [e for e in events if e["event_type"] == "pilot.operator_decision"]
        terminal, = [e for e in events if e["event_type"] == "pilot.terminal_outcome"]
        approved, t = decision["metadata"], terminal["metadata"]
        result = report["result"]
        if (decision["decision"] != "allow" or terminal["decision"] != "uncertain"
                or approved["turn"] != t["turn"] or t["terminal_reason"] != "response_invalid"
                or not all(x["campaign"] == campaign for x in (claim, report, approved, t))
                or not all(x == WIRE for x in (claim["wire_sha256"], report["wire_sha256"],
                                              approved["body_sha256"], t["body_sha256"]))
                or report["case"] != "L4" or report["rehearsal"] is not False
                or report["http_attempts"] != 1 or t["http_attempts"] != "1"
                or result["outcome"] != "uncertain" or result["reason"] != "response_invalid"
                or result["dispatches"] != 1 or t["dispatches"] != "1"
                or result["delivery_committed"] is not False or t["delivery_committed"] != "false"
                or result["audit_unresolved"] is not False or result["answer"] is not None or result["sources"]
                or report["provider_response_observed"] is not True or t["provider_response_observed"] != "true"):
            raise ValueError
        if rejection is not None:
            stage, rules, usage = (rejection[key] for key in ("stage", "failed_rules", "validated_usage"))
            if (result["response_rejection"] != rejection or t["response_rejection_stage"] != stage
                    or t["response_rejection_rules"] != ",".join(rules)
                    or any(t[f"rejected_response_{key}"] != str(value) for key, value in usage.items())):
                raise ValueError
        with closing(sqlite3.connect(ledger.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
            if (db.execute("SELECT id, manifest FROM campaign").fetchall() !=
                    [(campaign, entry.encoded(dict(entry.trial.TrialCampaign.manifest)))]
                    or db.execute("SELECT turn, wire_hash FROM reservations").fetchall() != [(t["turn"], WIRE)]):
                raise ValueError
    except (OSError, ValueError, KeyError, TypeError, AttributeError, sqlite3.Error):
        raise entry.GateError(403, "l4_spent_debit_mismatch") from None
    return {"campaign": campaign, "l1_campaign": l3["l1_campaign"], "l2_campaign": l3["l2_campaign"],
            "l3_campaign": l3.get("l3_campaign", l3["campaign"]), "attempts": l3["attempts"] + 1,
            "reserved_microusd": l3["reserved_microusd"] + 20000,
            "l1_ledger_sha256": l3["l1_ledger_sha256"], "l2_ledger_sha256": l3["l2_ledger_sha256"],
            "l3_ledger_sha256": l3.get("l3_ledger_sha256", l3["ledger_sha256"]), "ledger_sha256": pins["campaign.sqlite3"]}


def prior_state_paths(scope):
    try:
        keys = ("l1_state", "l2_state", "l3_state", "l4_spent_state")
        paths = tuple(Path(scope[key]).resolve() for key in keys)
        state = Path(scope["state_root"]).resolve()
        if (scope["campaign"] in {entry.L1_CAMPAIGN, beacon.L2_CAMPAIGN, L3_CAMPAIGN, L4_SPENT_CAMPAIGN}
                or any(str(path) != scope[key] or not entry.separate_snapshot(state, path)
                       for key, path in zip(keys, paths))):
            raise ValueError
        return paths
    except (OSError, ValueError, KeyError, TypeError):
        raise entry.GateError(403, "l4_binding_mismatch") from None


def verify_inputs(package, archive, archive_sha, manifest_sha, l1_state):
    artifact, l1 = entry.verified_inputs(package, archive, archive_sha, manifest_sha, l1_state)
    try:
        manifest = entry.strict_json((package / "manifest.json").read_bytes())
        if any(f"l{level}_authorization" in manifest for level in (1, 2, 3)):
            raise ValueError
        _, l2_state, l3_state, l4_state = prior_state_paths(manifest["l4_authorization"])
    except (OSError, ValueError, KeyError, TypeError):
        raise entry.GateError(403, "l4_binding_mismatch") from None
    l3 = verify_l3_debit(l3_state, beacon.verify_l2_debit(l2_state, l1))
    return artifact, verify_spent_l4_debit(l4_state, l3)


def read_cleanup_binding(path, pin, state, *, case):
    descriptor = launcher.read_binding(path, pin, state, case=case)
    prior_state_paths(descriptor["scope"])
    return descriptor


def main(argv=None, *, package=None, rehearsal=None):
    return launcher.main(argv, package=package, rehearsal=rehearsal,
        profile=("L4", QUESTION, "R1_ACME", SOURCE, AbstentionGate),
        cleanup_binding_reader=read_cleanup_binding,
        binding_verifier=partial(launcher.verify_binding, case="L4", wire=WIRE, verify_inputs=verify_inputs))


if __name__ == "__main__":
    raise SystemExit(main())
