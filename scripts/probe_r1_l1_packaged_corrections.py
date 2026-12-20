"""Component probes using only the extracted runtime under bundled Python."""
from contextlib import ExitStack, redirect_stdout
from datetime import datetime, timedelta, timezone
import importlib.util
import io
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import ssl
import sys
import threading
import types
from unittest.mock import patch

from project_maya import pilot_entry, r1_offline_tls, r1_provider_trial as trial
from project_maya.pilot_model_gate import GateError


def main(package, output):
    for module in (pilot_entry, r1_offline_tls, trial):
        assert Path(module.__file__).resolve().is_relative_to(package / "python")
    def local_only(event, args):
        if event in {"socket.connect", "socket.bind"} and args[1][0] != "127.0.0.1":
            raise RuntimeError("loopback_only")
        if event in {"socket.getaddrinfo", "subprocess.Popen"}:
            raise RuntimeError("no_resolution_or_child")
    sys.addaudithook(local_only)
    def load(name):
        spec = importlib.util.spec_from_file_location(name, package / "checks" / (name + ".py"))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    l1 = load("r1_l1_launcher")
    tls = load("r1_tls_fixture")
    output.mkdir()
    certs = tls.certificates(output / "certs", dns_name=trial.HOST)
    receipts = []
    class Receiver(BaseHTTPRequestHandler):
        def do_POST(self):
            receipts.append(True)
            self.send_error(500)
    with ExitStack() as stack:
        server = pilot_entry.serve(stack, tls.secure_server(
            ThreadingHTTPServer(("127.0.0.1", 0), Receiver), certs))
        for variant in ("expired", "withdrawn", "stop", "stop_during_recheck"):
            now = datetime(2026, 12, 12, tzinfo=timezone.utc)
            expires = now + timedelta(seconds=20)
            runtime = {"manifest_sha256": "a"*64, "archive_sha256": "b"*64}
            manifest = {"live_enabled": False, "key_provisioning_enabled": False,
                "l1_authorization": {"scope": "l1-live-candidate", "state_root": str(output),
                "campaign_id": "test-only", "model": l1.PROVIDER_MODEL,
                "endpoint": trial.PROPOSED_ENDPOINT, "body_sha256": l1.WIRE_SHA}}
            record = output / "live-approval.json"
            record.write_text(json.dumps({**l1.binding(runtime, l1.PROVIDER_MODEL, "test-only"),
                "schema": "maya.r1.l1.operator-approval.v1", "decision": "approve-one-live-L1",
                "archive_sha256": runtime["archive_sha256"], "state_root": str(output),
                "max_attempts": 1, "reserve_microusd": 20000,
                "expires_utc": expires.strftime("%Y-%m-%dT%H:%M:%SZ")}), encoding="utf-8")
            gate = types.SimpleNamespace(upstream_seconds=3, cancel_requested=threading.Event(),
                _credential="dummy-never-a-provider-key", http_attempts=0)
            connected = []
            def check_live():
                l1.verify_live_approval(output, runtime, manifest, now=now)
                if connected and variant == "stop_during_recheck":
                    gate.cancel_requested.set()
            def connect(*, deadline):
                check_live()
                context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
                context.load_verify_locations(cafile=str(certs / "ca.pem"))
                connection = trial._ProviderConnection(context, 3, deadline=deadline,
                    resolve=lambda _: "127.0.0.1", port=server.server_port)
                original = connection.connect
                def change_after_connect():
                    nonlocal now
                    original()
                    connected.append(connection)
                    if variant == "expired":
                        now = expires
                    elif variant == "withdrawn":
                        record.unlink()
                    elif variant == "stop":
                        gate.cancel_requested.set()
                connection.connect = change_after_connect
                return connection
            gate.open_upstream_connection = connect
            gate.upstream_headers = lambda: trial._TrialGate.upstream_headers(gate)
            gate.check_before_http_send = lambda: l1.check_l1_http_send(check_live, gate.cancel_requested)
            gate.upstream_request_started = lambda: trial._TrialGate.upstream_request_started(gate)
            expected = "l1_live_approval_required" if variant in ("expired", "withdrawn") else "cancelled_after_dispatch"
            try:
                r1_offline_tls.TLSDispatchGate._dispatch(gate, b"synthetic-only")
            except GateError as err:
                assert err.code == expected
            else:
                raise AssertionError("send Boundary failed")
            assert len(connected) == 1 and connected[0].owned_socket.fileno() == -1
            assert not receipts and gate.http_attempts == 0 and gate._credential is None
            record.unlink(missing_ok=True)
    for i, (attempts, delivered) in enumerate(((0, False), (1, False), (1, True))):
        report = {"schema": "maya.r1.l1.report.v1", "rehearsal": False,
            "report_path": str(output / f"report-{i}.json"), "http_attempts": attempts,
            "receipts": [], "receipts_joined": False, "child_exit": 0, "child_stop": "natural",
            "listeners_closed": True, "ports": [], "result": {"outcome": "uncertain",
                "reason": "upstream_uncertain", "dispatches": 1, "delivery_committed": delivered,
                "audit_unresolved": False, "answer": "never print this answer"}}
        out = io.StringIO()
        with patch.object(pilot_entry.os, "fsync", side_effect=OSError("synthetic")), redirect_stdout(out):
            assert not pilot_entry.publish_report(report)
        result = json.loads(out.getvalue())
        assert result["http_attempts"] == attempts and result["dispatches"] == 1
        assert result["receiver_receipts"] == 0 and result["delivery_committed"] is delivered
        assert result["answer"] is None and not result["report_persisted"]
        (output / f"fallback-{i}.json").write_text(json.dumps(result), encoding="utf-8")
    (output / "verification.json").write_text(json.dumps({
        "send_boundary_cases": 4, "report_failure_cases": 3, "live_calls": 0}), encoding="utf-8")


if __name__ == "__main__":
    main(*(Path(arg).resolve() for arg in sys.argv[1:]))
