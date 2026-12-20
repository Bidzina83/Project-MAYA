"""Exercise the installed L1 approval component through a real Windows console."""
import hashlib
import io
import json
from pathlib import Path
import sys
import time

from project_maya import pilot_entry
from project_maya.pilot_model_gate import ReviewRequest
from project_maya.r1_offline import encoded


BUILD = Path(__file__).resolve().parents[1] / ".codex-build"
PACKAGE = (BUILD / "r1-l1-live-candidate-3-checks/Extracted # default off"
           / "Maya-R1-L1-Live-Candidate-3")
OUT = BUILD / "r1-l1-candidate-3-console-rehearsal"
WIRE = "8217947f9c2268ce63f0487ecd7e3d1c7e1a2270643ffcd96d7a3a151e2fd832"


def reject_effects(event, args):
    if event.startswith("socket.") or event in {"subprocess.Popen", "os.system", "os.startfile"}:
        raise RuntimeError("prompt_rehearsal_no_network_or_process")


class Transcript:
    def __init__(self, stream):
        self.stream = stream
        self.text = io.StringIO()

    def write(self, text):
        self.text.write(text)
        return self.stream.write(text)

    def flush(self):
        self.stream.flush()


def main(label):
    assert __debug__ and sys.stdin.isatty() and sys.stdout.isatty()
    assert Path(sys.executable).resolve() == PACKAGE / "python/python.exe"
    sys.addaudithook(reject_effects)
    manifest = json.loads((PACKAGE / "manifest.json").read_bytes())
    entry = Path(pilot_entry.__file__).resolve()
    sha = lambda data: hashlib.sha256(data).hexdigest()
    assert sha(entry.read_bytes()) == manifest["files"][entry.relative_to(PACKAGE).as_posix()]
    assert manifest["l1_authorization"]["body_sha256"] == WIRE
    wire = BUILD / "r1-trial-offline-20261212-verification1/evidence/payment/wire.json"
    body = encoded(json.loads(wire.read_bytes()))
    assert len(body) == 1502 and sha(body) == WIRE
    auth = manifest["l1_authorization"]
    request = ReviewRequest("synthetic-operator", "offline", "offline",
                            auth["endpoint"], auth["model"], body, WIRE)
    print("OFFLINE PROMPT ONLY. No credential or network. Respond only after the prompt.", flush=True)
    output = Transcript(sys.stdout)
    started = time.monotonic()
    approved = pilot_entry.ConsoleReview(sys.stdin, output, seconds=31)(request)
    elapsed = time.monotonic() - started
    payload, prompt = output.text.getvalue().rsplit("\n", 2)[:2]
    preview = json.loads(payload)
    assert preview == {"destination": auth["endpoint"], "sha256": WIRE, "payload": json.loads(body)}
    assert prompt == "Type y to approve or n to deny, then press Enter (31 seconds)."
    evidence = {"case": label, "approved": approved, "elapsed_seconds": round(elapsed, 3),
                "interactive_stdin": True, "interactive_stdout": True,
                "wire_sha256": WIRE, "wire_bytes": len(body), "preview_matches": True,
                "network_blocked": True, "child_launch_blocked": True}
    with (OUT / f"prompt-{label}.json").open("x", encoding="utf-8") as file:
        json.dump(evidence, file, indent=2)
    print(json.dumps(evidence), flush=True)
    assert approved is (label == "approve")
    assert (30 <= elapsed <= 36) if label == "timeout" else (elapsed < 30)


if __name__ == "__main__":
    label, = sys.argv[1:]
    assert label in ("approve", "deny", "timeout")
    main(label)
