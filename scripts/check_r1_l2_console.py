"""Drive the L2 reviewer from an interactive Windows console, without transport."""
import io
import json
from pathlib import Path
import re
import sys
import time

import check_r1_l2_restart as previous
import r1_l2_entry as l2
from project_maya.pilot_model_gate import ReviewRequest


class Transcript:
    def __init__(self):
        self.text = io.StringIO()

    def write(self, value):
        self.text.write(value)
        return sys.stdout.write(value)

    def flush(self):
        sys.stdout.flush()


def main(case):
    assert __debug__ and Path(sys.executable).resolve() == previous.PY
    assert sys.stdin.isatty() and sys.stdout.isatty() and case in {"approve", "deny", "timeout", "buffered-y"}
    def guard(event, _args):
        if event.startswith("socket.") or event in {"subprocess.Popen", "os.system", "os.startfile"}:
            raise RuntimeError("console check cannot use network or children")
    sys.addaudithook(guard)
    wire = previous.BASE / "r1-trial-offline-20261212-verification1/evidence/payment/wire.json"
    body = l2.encoded(previous.read(wire))
    import hashlib
    assert len(body) == 1502 and hashlib.sha256(body).hexdigest() == l2.WIRE
    request = ReviewRequest("synthetic-operator", "console-test", "console-turn",
                            l2.trial.PROPOSED_ENDPOINT, l2.PROVIDER_MODEL, body, l2.WIRE)
    output = Transcript()
    window = l2.ApprovalWindow()
    reviewer = l2.CurrentReview("console-campaign", window, sys.stdin, output)
    print("OFFLINE L2 CONSOLE CHECK. No key or network.", flush=True)
    if case == "buffered-y":
        print("Buffer y and Enter now, before the request is shown.", flush=True)
        time.sleep(20)
    started = window.clock()
    accepted = reviewer(request)
    elapsed = time.monotonic() - started
    payload, prompt, _ = output.text.getvalue().rsplit("\n", 2)
    assert json.loads(payload) == {"destination": request.destination, "sha256": l2.WIRE,
                                   "payload": json.loads(body)}
    assert re.fullmatch(r"Type [0-9a-f]{8} to approve or n to deny, then press Enter \(30-second window\)\.", prompt)
    assert accepted is (case == "approve") and not reviewer(request)
    assert (30 <= elapsed < 34) if case == "timeout" else elapsed < (2 if case == "buffered-y" else 30)
    out = previous.BASE / "r1-l2-fresh-code-console-checks"
    out.mkdir(exist_ok=True)
    evidence = {"case": case, "approved": accepted, "elapsed_seconds": round(elapsed, 3),
                "interactive": True, "wire_sha256": l2.WIRE, "shared_deadline_seconds": 30}
    previous.write(out / (case + ".json"), evidence)
    print(json.dumps(evidence), flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
