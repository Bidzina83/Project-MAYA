"""Two fixed question forms, with the accepted L5 response protection."""
from hashlib import sha256

import r1_l5_live_launcher as l5


entry = l5.entry
SOURCE = entry.SOURCE
QUESTION = "When must Acme pay?"
WIRE = "f3d200de2999758e5b259f62ef3180924dc7032c786e01495d566130a06365b8"
WIRE_BYTES = 1493
CONTROL_QUESTION = entry.QUESTION
CONTROL_WIRE = entry.WIRE
CONTROL_BYTES = 1502


class ParaphraseResponseGate(l5.ProtectedResponseGate):
    wire_sha256 = WIRE
    wire_bytes = WIRE_BYTES

    def prepare_body(self, raw):
        body = entry.trial._TrialGate.prepare_body(self, raw)
        if len(body) != self.wire_bytes or sha256(body).hexdigest() != self.wire_sha256:
            raise entry.GateError(403, "l6_wire_mismatch")
        return body

    def validate_answer_content(self, answer):
        super().validate_answer_content(answer)
        if answer["abstained"] is not False or answer["source_ids"] != [SOURCE]:
            raise ValueError("l6_answer_contract")

    def check_delivery(self):
        self.snapshot_check()
        if (self.memory.status != "ready" or [r["id"] for r in self.memory.records] != [SOURCE]
                or self.source_ids != [SOURCE]):
            raise entry.GateError(403, "l6_source_proof_failed")
        self.memory.verify_records()


class ParaphraseGate(ParaphraseResponseGate):
    def __init__(self, *args, **kwargs):
        if kwargs.get("live") or kwargs.get("connection") is None:
            raise entry.GateError(403, "l6_offline_only")
        super().__init__(*args, **kwargs)


class PaymentControlGate(ParaphraseGate):
    wire_sha256 = CONTROL_WIRE
    wire_bytes = CONTROL_BYTES
