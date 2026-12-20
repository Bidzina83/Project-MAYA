"""Run the frozen native fixture against installed Maya/Hermes and local TLS only."""
import argparse
from contextlib import ExitStack
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path
import socket
import ssl
import subprocess
import sys
import threading
import time

PACKAGE = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def load(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify_package():
    manifest = json.loads((PACKAGE / "manifest.json").read_bytes())
    actual = {p.relative_to(PACKAGE).as_posix(): digest(p) for p in PACKAGE.rglob("*")
              if p.is_file() and p != PACKAGE / "manifest.json"}
    if actual != manifest["files"]:
        raise ValueError("installed_payload_changed")
    from project_maya.pilot_entry import verify_runtime
    from project_maya.r1_offline import SYSTEM_PATH, SYSTEM_SHA
    from project_maya.r1_token_envelope import LocalTokenizer
    runtime = verify_runtime()
    if digest(SYSTEM_PATH) != SYSTEM_SHA:
        raise ValueError("installed_system_artifact_changed")
    LocalTokenizer(PACKAGE / "r1-tokenizer").verify()
    prefix = Path(sys.prefix).resolve()
    if not all(Path(p).resolve().is_relative_to(prefix) for p in sys.path):
        raise ValueError("noninstalled_import_path")
    runtime.update(maya_version=importlib.metadata.version("project_maya"),
                   manifest_sha256=digest(PACKAGE / "manifest.json"))
    return runtime


def configure_fixture(output):
    fixture = load("accept_maya_r1_offline")
    # The accepted fixture's source-checkout paths are not runtime sources here.
    sys.path.remove(str(PACKAGE / "src"))
    fixture.FORK = Path(importlib.metadata.distribution("hermes-agent").locate_file(""))
    fixture.TOKENIZER_ROOT = PACKAGE / "r1-tokenizer"
    tls = load("r1_tls_fixture")
    from project_maya.r1_offline_tls import OfflineTLSGate
    certs = output / "disposable-tls"
    original_serve = fixture.serve
    def serve(stack, server):
        if server.RequestHandlerClass.__name__ == "Receiver":
            tls.secure_server(server, certs)
        return original_serve(stack, server)
    def gate(*args, **kwargs):
        if kwargs.get("upstream_seconds") == .03:
            kwargs["upstream_seconds"] = .1
        return OfflineTLSGate(*args, ca_file=certs / "ca.pem", **kwargs)
    fixture.serve, fixture.R1OfflineGate = serve, gate
    sys.addaudithook(fixture.network_guard)
    return fixture, tls


def tls_probes(output, tls):
    from project_maya.r1_offline_tls import DeadlineConnection
    certs = output / "disposable-tls"
    results = []
    class Receiver(BaseHTTPRequestHandler):
        def log_message(self, *args): pass
        def do_GET(self):
            self.send_response(200); self.send_header("Content-Length", "2"); self.end_headers()
            self.wfile.write(b"ok")
    for kind in ("valid", "wrong_name", "expired", "untrusted"):
        with ExitStack() as stack:
            server = tls.secure_server(ThreadingHTTPServer(("127.0.0.1", 0), Receiver), certs,
                                       "valid" if kind == "untrusted" else kind)
            thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": .01})
            thread.start()
            stack.callback(thread.join, 2)
            stack.callback(server.server_close)
            stack.callback(server.shutdown)
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            if kind != "untrusted": context.load_verify_locations(cafile=str(certs / "ca.pem"))
            connection = DeadlineConnection(server.server_port, context, 2)
            verified = False
            try:
                connection.connect()
                connection.request("GET", "/")
                assert connection.getresponse().read() == b"ok"
                verified = True
            except ssl.SSLCertVerificationError:
                pass
            finally:
                assert not connection.finish()
            assert verified is (kind == "valid")
            assert connection.owned_socket.fileno() == -1
            results.append({"case": kind, "passed": True, "certificate_accepted": verified})
    with tls.stalled_peer() as port:
        connection = DeadlineConnection(port, ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT), .15)
        begin = time.monotonic()
        try:
            connection.connect()
            raise AssertionError("stalled handshake succeeded")
        except (OSError, TimeoutError):
            pass
        finally:
            assert not connection.finish()
        elapsed = time.monotonic() - begin
        assert elapsed < 1 and connection.owned_socket.fileno() == -1
        results.append({"case": "stalled_handshake", "passed": True, "elapsed_seconds": elapsed})
    save(output / "tls-probes.json", results)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--case")
    parser.add_argument("--campaign", type=Path)
    parser.add_argument("--campaign-id")
    args = parser.parse_args()
    runtime = verify_package()
    output = args.output.resolve()
    if output.is_relative_to(PACKAGE):
        parser.error("output must be outside the installed candidate")
    fixture, tls = configure_fixture(output)
    if args.case:
        records = json.loads((output / "records.json").read_bytes())
        report = fixture.run_case(output, args.case, fixture.Campaign(args.campaign, args.campaign_id),
                                  records, audit_fault=fixture.AUDIT_FAULTS.get(args.case))
        report["installed_runtime"] = runtime
        report["transport"] = "offline-loopback-tls"
        assert all(Path(report["native"]["runtime_origin"]).resolve().is_relative_to(Path(sys.prefix).resolve())
                   for _ in [0])
        save(output / args.case / "report.json", report)
        return
    output.mkdir(parents=True, exist_ok=False)
    tls.certificates(output / "disposable-tls")
    probes = tls_probes(output, tls)
    deadline_results = load("r1_installed_deadline").run(PACKAGE, output, tls, load("r1_deadline_load"))
    audit = fixture.DurablePilotAudit(output / "import-audit.jsonl")
    try: records = fixture.seed(output, audit)
    finally: audit.close()
    save(output / "records.json", records)
    cases = (*fixture.BASELINE_CASES, "deny", "expiry", "read_denied", "store_failure", "missing_key",
             "source_changed", "cancel_before", "audit_before", "401", "429", "500", "malformed",
             "citation", "length", "disconnect", "slow", "cancel_after", "cancel_delivery",
             "audit_after", "terminal_fault", "budget")
    reports = []
    baseline = fixture.Campaign.initialize(output / "baseline-campaign.sqlite3")
    for case in cases:
        campaign = baseline if case in fixture.BASELINE_CASES else fixture.Campaign.initialize(output / (case + ".sqlite3"))
        if case == "budget":
            for i in range(12): campaign.reserve(str(i), "a" * 64)
        env = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR") if k in os.environ}
        env.update(PATH=str(Path(env["SYSTEMROOT"]) / "System32"),
                   PYTHONPATH=str(output / "poison-pythonpath"), PYTHONHOME=str(output / "poison-pythonhome"),
                   HTTPS_PROXY="http://127.0.0.1:1", HTTP_PROXY="http://127.0.0.1:1",
                   OPENAI_API_KEY="offline-environment-poison-not-a-key")
        with (output / (case + ".stdout.txt")).open("xb") as stdout, (output / (case + ".stderr.txt")).open("xb") as stderr:
            subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--output", str(output),
                "--case", case, "--campaign", str(campaign.path), "--campaign-id", campaign.campaign_id],
                cwd=output, env=env, stdout=stdout, stderr=stderr, check=True, timeout=110)
        report = json.loads((output / case / "report.json").read_bytes())
        reports.append(report)
        save(output / "results.json", reports)
        print(case, "PASS", report["result"]["reason"], flush=True)
    assert verify_package() == runtime
    assert not list(output.rglob("*.secret"))
    assert reports[0]["receipts"][0]["sha256"] == reports[1]["receipts"][0]["sha256"]
    save(output / "summary.json", {"native_cases": len(reports), "native_passed": len(reports),
        "tls_probes": len(probes), "slow_header_observations": len(deadline_results),
        "slow_header_seconds": [r["dispatch_seconds"] for r in deadline_results],
        "runtime": runtime, "live_calls": 0, "live_enabled": False,
        "production_qualified": False, "clean_windows_qualified": False,
        "provider_prompt_bound_proven": False, "transport": "offline-loopback-tls",
        "limits": "Installed/extracted evidence on this host, not real-provider or clean-machine qualification."})


if __name__ == "__main__":
    main()
