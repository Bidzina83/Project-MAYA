"""Default-off operator entry for the fixed Beacon delivery case."""
from contextlib import closing
from functools import partial
import os
from pathlib import Path
import sqlite3

import r1_l2_entry as entry
import r1_l2_live_launcher as launcher


SOURCE = "business:9305ba04593cb2886cacec2f60237fd23d4f90a27019cb1cc9accd2f65e439c2:0"
WIRE = "9cc04bf9afe6db999d186883795d37550157461a7407c5f12b1474de82c47448"
QUESTION = "What are Beacon delivery terms?"
L2_CAMPAIGN = "b678209f9be448a89fb05c237aa50891"
L2_EVIDENCE = {
    "l2-attempt.json": "27623116080c642283021ef4f2a97053bc893dd8b03f70f697a6b86867c7b23b",
    "run/report.json": "44c13c281065ebd1021f25568c107f4b4c3d3858ec832e7df5909bfcbff88fb6",
    "run/audit.jsonl": "ca7c4232ada5dc998ac686b7b563d5734e0efb4c1c31800f5e242de0b2aa9e88",
    "campaign.sqlite3": "b213c705fd0bf056c363e19e8952d3efd1fded6b3bf646e94afe9dc816c1ddd5",
}


class BeaconGate(entry.L2Gate):
    wire_sha256 = WIRE

    def prepare_body(self, raw):
        if [r["id"] for r in self.memory.records] != [SOURCE]:
            self.memory.require(raw)
            raise entry.GateError(403, "l3_context_mismatch")
        body = entry.trial._TrialGate.prepare_body(self, raw)
        if len(body) != 1488 or entry.hashlib.sha256(body).hexdigest() != WIRE:
            raise entry.GateError(403, "l3_wire_mismatch")
        return body

    def validate_response(self, raw):
        super().validate_response(raw)
        answer = entry.strict_json(self.answer_text.encode())
        if answer["abstained"] or self.source_ids != [SOURCE]:
            self.answer_text, self.usage, self.source_ids = None, None, []
            raise entry.GateError(502, "response_invalid")


def verify_l2_debit(state, l1):
    try:
        ledger = state / "campaign.sqlite3"
        if (os.path.lexists(state / "l2-approval.json")
                or any(os.path.lexists(str(ledger) + suffix) for suffix in entry.SQLITE_SIDECARS)
                or any(entry.digest(state / name) != expected for name, expected in L2_EVIDENCE.items())):
            raise ValueError
        report = entry.strict_json((state / "run/report.json").read_bytes())
        terminal, = [e["metadata"] for e in map(entry.strict_json, (state / "run/audit.jsonl").read_bytes().splitlines())
                     if e["event_type"] == "pilot.terminal_outcome"]
        if (report["campaign"] != L2_CAMPAIGN or report["http_attempts"] != 1
                or report["result"]["reason"] != "completed" or terminal["campaign"] != L2_CAMPAIGN
                or terminal["http_attempts"] != "1" or terminal["body_sha256"] != entry.WIRE):
            raise ValueError
        with closing(sqlite3.connect(ledger.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
            if (db.execute("SELECT id, manifest FROM campaign").fetchall() !=
                    [(L2_CAMPAIGN, entry.encoded(dict(entry.trial.TrialCampaign.manifest)))]
                    or db.execute("SELECT turn, wire_hash FROM reservations").fetchall() !=
                    [(terminal["turn"], entry.WIRE)]):
                raise ValueError
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error):
        raise entry.GateError(403, "l3_prior_debit_mismatch") from None
    return {"campaign": L2_CAMPAIGN, "l1_campaign": l1["campaign"], "attempts": 2,
            "reserved_microusd": 40000, "l1_ledger_sha256": l1["ledger_sha256"],
            "ledger_sha256": L2_EVIDENCE["campaign.sqlite3"]}


def verify_inputs(package, archive, archive_sha, manifest_sha, l1_state):
    artifact, l1 = entry.verified_inputs(package, archive, archive_sha, manifest_sha, l1_state)
    scope = entry.strict_json((package / "manifest.json").read_bytes())["l3_authorization"]
    return artifact, verify_l2_debit(Path(scope["l2_state"]).resolve(), l1)


def main(argv=None, *, package=None, rehearsal=None, gate=None):
    if gate is not None and rehearsal is None:
        raise ValueError("a test gate requires an offline rehearsal")
    return launcher.main(argv, package=package, rehearsal=rehearsal,
        profile=("L3", QUESTION, "R1_BEACON", SOURCE, gate or BeaconGate),
        binding_verifier=partial(launcher.verify_binding, case="L3", wire=WIRE, verify_inputs=verify_inputs))


if __name__ == "__main__":
    raise SystemExit(main())
