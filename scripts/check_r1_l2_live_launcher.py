"""Exercise the source CLI handler with a real console and loopback-only transport."""
from contextlib import ExitStack
import hashlib
import importlib.util
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import ssl
import sys
import time

import check_r1_l2_restart as previous
import r1_l2_live_launcher as launcher


entry = launcher.entry
BASE = previous.BASE
PACKAGE = BASE / "r1-l2-default-off-1-checks/extracted/Maya-R1-L2-Default-Off-1"
DESCRIPTOR = BASE / "r1-l2-default-off-1/binding.json"
PIN = "5b510432c213f6027279b5cb3ce038d4501e1e1467798153a0dae3fbee5864bd"
BASELINE = BASE / "r1-l2-default-off-1-state"
OUT = BASE / "r1-l2-fresh-code-launcher-checks"
STATE = OUT / "campaign"
MEMORY = BASE / "r1-l2-default-off-1-memory"
FIXTURE = PACKAGE / "checks/accept_maya_r1_offline.py"
DUMMY = "maya-test-only-offline-fixture"


def preservation():
    data = {str(p): previous.inventory(p) for p in (*previous.SPENT, BASELINE, MEMORY)}
    archive = Path(previous.read(DESCRIPTOR)["archive"])
    for path in (DESCRIPTOR, archive):
        data[str(path)] = previous.sha(path)
    return data


class Rehearsal:
    def __init__(self, fixture_bound, receiver=None, context=None):
        self.bound = fixture_bound
        self.receiver, self.context = receiver, context
        self.secret = self

    def verify(self, path, pin, state, *, package, allow_consumed, live_capable):
        current = launcher.verify_binding(path, pin, BASELINE, package=package)
        assert current["artifact"] == self.bound["artifact"] and current["prior"] == self.bound["prior"]
        assert current["snapshot"] == self.bound["snapshot"] and not live_capable
        if state != STATE or str(state) != self.bound["state_root"]:
            raise entry.GateError(403, "l2_binding_mismatch")
        launcher.verify_campaign(state, self.bound["campaign"], allow_consumed=allow_consumed)
        return self.bound

    def authority(self):
        assert not (STATE / "l2-approval.json").exists()
        return b"offline-only-not-an-activation"

    def connection(self, deadline):
        assert self.receiver is not None
        return entry.trial._ProviderConnection(self.context, 30, deadline=deadline,
            resolve=lambda _: "127.0.0.1", port=self.receiver.server_port)

    def contains(self, ref):
        assert ref == entry.trial.TRIAL_REF
        return (STATE / "dummy-present").is_file()

    def read(self, ref):
        assert self.contains(ref)
        return DUMMY

    def delete(self, ref):
        assert ref == entry.trial.TRIAL_REF
        (STATE / "dummy-present").unlink(missing_ok=True)


def invoke(action, rehearsal=None, *flags):
    return launcher.main([action, "--binding", str(DESCRIPTOR), "--binding-sha256", PIN,
                          "--campaign", str(STATE), *flags], package=PACKAGE, rehearsal=rehearsal)


def main(action):
    python = Path(sys.executable).resolve()
    assert __debug__ and (python == PACKAGE / "python/python.exe" or
                         (PACKAGE.name == "Maya-R1-L2-Default-Off-1" and python == previous.PY))
    previous.install_guard(FIXTURE, python=python)
    assert invoke("run") == 2 and invoke("provision") == 2
    if action in {"run", "buffered-y"}:
        buffered = action == "buffered-y"
        assert sys.stdin.isatty() and sys.stdout.isatty()
        base = launcher.verify_binding(DESCRIPTOR, PIN, BASELINE, package=PACKAGE)
        OUT.mkdir()
        previous.write(OUT / "preservation-before.json", preservation())
        STATE.mkdir()
        campaign = entry.trial.TrialCampaign.initialize(STATE / "campaign.sqlite3")
        bound = entry.binding(STATE, campaign.campaign_id, base["artifact"], base["snapshot"], base["prior"])
        previous.write(OUT / "test-scope.json", bound)
        (STATE / "dummy-present").touch(exist_ok=False)
        spec = importlib.util.spec_from_file_location("offline_l2_tls", PACKAGE / "checks/r1_tls_fixture.py")
        tls = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tls)
        certs = tls.certificates(OUT / "tls", dns_name=entry.trial.HOST)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.load_verify_locations(cafile=str(certs / "ca.pem"))
        receipts = []

        class Receiver(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass

            def do_POST(self):
                self.connection.settimeout(2)
                size = int(self.headers["Content-Length"])
                raw = self.rfile.read(size) if size == 1502 else b""
                wire = hashlib.sha256(raw).hexdigest()
                valid = (wire == entry.WIRE and self.path == "/v1/chat/completions"
                         and self.headers.get("Authorization") == "Bearer " + DUMMY)
                receipts.append({"sha256": wire, "bytes": size, "valid": valid})
                answer = json.dumps({"answer": "Payment within 30 days of invoice.",
                                     "source_ids": [entry.SOURCE], "abstained": False})
                body = json.dumps({"model": entry.PROVIDER_MODEL, "id": "chatcmpl-l2-command-test",
                    "usage": {"prompt_tokens": 326, "completion_tokens": 80, "total_tokens": 406},
                    "choices": [{"finish_reason": "stop", "message": {"role": "assistant",
                                                                      "content": answer}}]}).encode()
                self.send_response(200 if valid else 400)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

        with ExitStack() as stack:
            receiver = entry.serve(stack, tls.secure_server(ThreadingHTTPServer(
                ("127.0.0.1", 0), Receiver), certs))
            rehearsal = Rehearsal(bound, receiver, context)
            assert invoke("run", rehearsal, "--live") == 2
            if buffered:
                print("OFFLINE ONLY. Buffer y and Enter NOW, before the request is shown.", flush=True)
                time.sleep(15)
            else:
                print("OFFLINE ONLY. Enter the approval code shown at the Maya review prompt.", flush=True)
            assert invoke("run", rehearsal) == 0
        previous.assert_closed(receiver.server_port)
        report = previous.read(STATE / "run/report.json")
        previous.assert_closed(report["ports"][0])
        sends = 0 if buffered else 1
        assert report["result"]["reason"] == ("operator_denied" if buffered else "completed")
        assert report["result"]["delivery_committed"] is bool(sends)
        assert report["http_attempts"] == report["result"]["dispatches"] == sends
        assert report["child_exit"] == 0 and report["listeners_closed"]
        assert receipts == ([{"sha256": entry.WIRE, "bytes": 1502, "valid": True}] if sends else [])
        events = previous.events(STATE / "run/audit.jsonl")
        operator, = [e for e in events if e["event_type"] == "pilot.operator_decision"]
        terminal, = [e for e in events if e["event_type"] == "pilot.terminal_outcome"]
        assert operator["decision"] == ("deny" if buffered else "allow")
        assert previous.ledger(campaign.path) == ([(terminal["metadata"]["turn"], entry.WIRE)] if sends else [])
        previous.write(OUT / "turn.json", {"pid": report["host_pid"], "receipts": receipts,
            "claim": previous.sha(STATE / "l2-attempt.json"), "ledger": previous.sha(campaign.path),
            "attempts": sends})
    else:
        assert action == "restart-cleanup"
        bound = previous.read(OUT / "test-scope.json")
        turn = previous.read(OUT / "turn.json")
        assert turn["pid"] != os.getpid()
        rehearsal = Rehearsal(bound)
        assert invoke("run", rehearsal) == 2
        assert rehearsal.contains(entry.trial.TRIAL_REF)
        assert invoke("cleanup", rehearsal) == 0
        assert not rehearsal.contains(entry.trial.TRIAL_REF)
        assert invoke("cleanup", rehearsal) == 0
        assert turn["claim"] == previous.sha(STATE / "l2-attempt.json")
        assert turn["ledger"] == previous.sha(STATE / "campaign.sqlite3")
        assert not (STATE / "l2-approval.json").exists()
        assert preservation() == previous.read(OUT / "preservation-before.json")
        previous.write(OUT / "verification.json", {"offline_loopback_attempts": turn["attempts"],
            "fresh_console_approval": turn["attempts"] == 1, "restart_refused": True, "cleanup_idempotent": True,
            "spent_l1_and_baseline_unchanged": True, "activation_written": False,
            "provider_keys": 0, "provider_calls": 0})


if __name__ == "__main__":
    main(sys.argv[1])
