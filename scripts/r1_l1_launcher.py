"""One fixed R1 L1 turn with a default-off, campaign-bound live mode."""
import argparse
from contextlib import ExitStack, closing, contextmanager
from datetime import datetime, timezone
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.metadata
import importlib.util
import json
import msvcrt
import os
from pathlib import Path
import socket
import ssl
import sqlite3
import subprocess
import sys
import time

from project_maya import r1_provider_trial as trial
from project_maya.governance import PolicyAuthorizationGateway, PolicyRule
from project_maya.memory.sqlite_vector import LocalSQLiteVectorRetriever
from project_maya.pilot_entry import ConsoleReview, clean_child_env, publish_report, serve, write_json
from project_maya.pilot_model_gate import DurablePilotAudit, GateError, build_pilot_server, strict_json
from project_maya.r1_offline import PROVIDER_MODEL, encoded
from project_maya.r1_token_envelope import LocalTokenizer
from project_maya.secrets import WindowsDPAPISecretStore

PACKAGE = Path(__file__).resolve().parents[1]
WIRE_SHA = "8217947f9c2268ce63f0487ecd7e3d1c7e1a2270643ffcd96d7a3a151e2fd832"
QUESTION = "What are Acme payment terms?"
SOURCE = "business:6a6b5dd21200129f37bfef4cdb212be352fde39bb75f99d576d15c8d485f2d74:0"
DUMMY = "maya-l1-rehearsal-not-a-provider-key"


def load_check(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def binding(runtime, model, campaign_id):
    return {"campaign": campaign_id, "case": "L1", "wire_sha256": WIRE_SHA,
            "endpoint": trial.PROPOSED_ENDPOINT, "model": model,
            "manifest_sha256": runtime["manifest_sha256"]}


def initialize_campaign(root, runtime, model):
    root.mkdir(exist_ok=False)
    campaign = trial.TrialCampaign.initialize(root / "campaign.sqlite3")
    write_json(root / "campaign.json", binding(runtime, model, campaign.campaign_id))


def authorized_campaign(root, manifest):
    authorization = manifest.get("l1_authorization")
    if authorization is None:
        return None
    if (authorization.get("scope") not in {"offline-rehearsal-only", "l1-live-candidate"}
            or manifest.get("live_enabled") is not False
            or manifest.get("key_provisioning_enabled") is not False
            or authorization.get("endpoint") != trial.PROPOSED_ENDPOINT
            or authorization.get("body_sha256") != WIRE_SHA
            or authorization.get("model") != PROVIDER_MODEL
            or str(root) != authorization.get("state_root")):
        raise GateError(403, "l1_campaign_not_authorized")
    return authorization["campaign_id"]


def verify_live_approval(root, runtime, manifest, *, now=None):
    auth = manifest.get("l1_authorization", {})
    if auth.get("scope") != "l1-live-candidate":
        raise GateError(403, "provider_trial_disabled")
    authorized_campaign(root, manifest)
    path = root / "live-approval.json"
    try:
        with path.open("rb") as stream:
            raw = stream.read(4097)
        if len(raw) > 4096:
            raise ValueError
        approval = strict_json(raw)
        current = datetime.now(timezone.utc) if now is None else now
        expires = datetime.strptime(approval["expires_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        expected = {**binding(runtime, PROVIDER_MODEL, auth["campaign_id"]),
                    "schema": "maya.r1.l1.operator-approval.v1", "decision": "approve-one-live-L1",
                    "archive_sha256": runtime["archive_sha256"], "state_root": str(root),
                    "max_attempts": 1, "reserve_microusd": 20000,
                    "expires_utc": approval["expires_utc"]}
        if (approval != expected or type(approval["max_attempts"]) is not int
                or type(approval["reserve_microusd"]) is not int
                or not 0 < (expires - current).total_seconds() <= 3600):
            raise ValueError
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        raise GateError(403, "l1_live_approval_required") from None


def archive_binding(root, runtime, manifest):
    expected = manifest["l1_authorization"]
    archive = root.parent / expected["archive_location"]
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    sidecar = strict_json((root / "artifact.json").read_bytes())
    if sidecar != {"archive_sha256": digest, "manifest_sha256": runtime["manifest_sha256"]}:
        raise GateError(403, "l1_artifact_mismatch")
    return digest


def check_l1_http_send(check_live, cancellation):
    if cancellation.is_set():
        raise GateError(409, "cancelled_after_dispatch")
    if check_live is not None:
        check_live()
    if cancellation.is_set():
        raise GateError(409, "cancelled_after_dispatch")


def campaign_binding(root, runtime, model):
    profile = json.loads((root / "campaign.json").read_bytes())
    if profile != binding(runtime, model, profile["campaign"]):
        raise ValueError("l1_campaign_mismatch")
    authorized = runtime.get("authorized_campaign_id")
    if authorized is not None:
        if profile["campaign"] != authorized:
            raise GateError(403, "l1_campaign_not_authorized")
        with closing(sqlite3.connect((root / "campaign.sqlite3").as_uri() + "?mode=ro",
                                    uri=True, timeout=.25)) as db:
            if db.execute("SELECT id, manifest FROM campaign").fetchall() != [
                    (authorized, encoded(dict(trial.TrialCampaign.manifest)))]:
                raise GateError(403, "l1_campaign_ledger_mismatch")
    return profile


def initialize(root, fixture, campaign_root, runtime):
    profile = campaign_binding(campaign_root, runtime, fixture.PROVIDER_MODEL)
    root.mkdir(exist_ok=False)
    with ExitStack() as stack:
        audit = DurablePilotAudit(root / "import-audit.jsonl")
        stack.callback(audit.close)
        records = fixture.seed(root, audit)
    if SOURCE not in records:
        raise ValueError("l1_source_mismatch")
    write_json(root / "profile.json", {**profile, "campaign_root": str(campaign_root)})
    write_json(root / "records.json", records)


def claim(root, campaign_root, runtime, model):
    expected = campaign_binding(campaign_root, runtime, model)
    profile = json.loads((root / "profile.json").read_bytes())
    if profile != {**expected, "campaign_root": str(campaign_root)}:
        raise ValueError("l1_profile_mismatch")
    # Exclusive creation is never rolled back. Even a crash before dispatch
    # requires review; relaunch is not a way to retry an uncertain attempt.
    write_json(campaign_root / "l1-attempt.json", {**expected, "profile_root": str(root)})
    return trial.TrialCampaign(campaign_root / "campaign.sqlite3", profile["campaign"])


def check_owner(root, campaign_root, runtime, model):
    expected = {**campaign_binding(campaign_root, runtime, model), "profile_root": str(root)}
    if json.loads((campaign_root / "l1-attempt.json").read_bytes()) != expected:
        raise ValueError("l1_attempt_owner_mismatch")


@contextmanager
def own_profile(root):
    # Windows releases the byte lock if the launcher is terminated.
    with (root / ".l1-owner").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        try:
            yield
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


def run_turn(root, campaign_root, runtime, fixture, tls, *, rehearsal, hold_response=False,
             check_live=None):
    campaign = claim(root, campaign_root, runtime, fixture.PROVIDER_MODEL)
    records = json.loads((root / "records.json").read_bytes())
    run = root / "run"
    home = run / "hermes"
    plugin = home / "plugins/maya_pilot_read"
    plugin.mkdir(parents=True)
    (plugin / "__init__.py").write_text("from project_maya.pilot_memory_provider import PilotMemoryProvider\n")
    (home / "config.yaml").write_text(fixture.CONFIG)
    receipts = []
    with ExitStack() as stack:
        store = LocalSQLiteVectorRetriever(root / "business.sqlite3", read_only=True)
        stack.callback(store.close)
        audit = DurablePilotAudit(run / "audit.jsonl")
        stack.callback(audit.close)
        secret = WindowsDPAPISecretStore((root if rehearsal else campaign_root) / "secrets")

        class L1Gate(trial._TrialGate):
            def prepare_body(self, raw):
                wire = super().prepare_body(raw)
                if hashlib.sha256(wire).hexdigest() != WIRE_SHA:
                    raise GateError(403, "l1_wire_mismatch")
                return wire

            def check_prerequisites(self, raw):
                if not rehearsal:
                    check_live()
                super().check_prerequisites(raw)

            def open_upstream_connection(self, *, deadline):
                check_live()
                return trial._ProviderConnection(trial._platform_context(), self.upstream_seconds,
                                                 deadline=deadline, resolve=trial._resolve_public)

            def check_before_http_send(self):
                check_l1_http_send(None if rehearsal else check_live, self.cancel_requested)

        if rehearsal:
            if secret.contains(trial.TRIAL_REF):
                raise ValueError("l1_rehearsal_credential_already_present")
            stack.callback(secret.delete, trial.TRIAL_REF)
            secret.write(trial.TRIAL_REF, DUMMY)
            certs = tls.certificates(run / "tls", dns_name=trial.HOST)

            class Receiver(BaseHTTPRequestHandler):
                def log_message(self, *args):
                    pass

                def do_POST(self):
                    self.connection.settimeout(2)
                    size = int(self.headers["Content-Length"])
                    raw = self.rfile.read(size) if size == 1502 else b""
                    digest = hashlib.sha256(raw).hexdigest()
                    valid = (digest == WIRE_SHA and self.path == "/v1/chat/completions"
                        and self.headers["Host"] == trial.HOST
                        and self.headers["Authorization"] == "Bearer " + DUMMY)
                    receipts.append({"sha256": digest, "bytes": len(raw), "wire_verified": valid})
                    if hold_response and valid:
                        write_json(run / "dispatch-observed.json", receipts[-1])
                        until = time.monotonic() + 20
                        while not gate.cancel_requested.is_set() and time.monotonic() < until:
                            gate.cancel_requested.wait(.05)
                        self.close_connection = True
                        return
                    answer = json.dumps({"answer": "Payment within 30 days of invoice.",
                        "source_ids": [SOURCE], "abstained": False})
                    body = json.dumps({"model": fixture.PROVIDER_MODEL, "id": "chatcmpl-fixture",
                        "usage": {"prompt_tokens": 500, "completion_tokens": 30, "total_tokens": 530},
                        "choices": [{"finish_reason": "stop", "message": {"role": "assistant",
                            "content": answer}}]}).encode()
                    self.send_response(200 if valid else 400)
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)

            receiver = serve(stack, tls.secure_server(ThreadingHTTPServer(("127.0.0.1", 0), Receiver), certs))

            class RehearsalGate(L1Gate):
                def open_upstream_connection(self, *, deadline):
                    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
                    context.load_verify_locations(cafile=str(certs / "ca.pem"))
                    return trial._ProviderConnection(context, self.upstream_seconds,
                        deadline=deadline, resolve=lambda _: "127.0.0.1", port=receiver.server_port)

            gate_type = RehearsalGate
        else:
            gate_type = L1Gate
        gate = gate_type(PolicyAuthorizationGateway((PolicyRule("model.egress"),)), audit,
            ConsoleReview(sys.stdin, sys.stdout, seconds=31), campaign=campaign, secret_store=secret,
            tokenizer=LocalTokenizer(PACKAGE / "r1-tokenizer"))
        stack.callback(gate.close)
        policy = PolicyAuthorizationGateway((
            PolicyRule("memory.read", "business_document", "search", "synthetic-operator"),
            PolicyRule("memory.read", SOURCE, "recall", "synthetic-operator")))
        gate.bind_memory(store, records, policy, question=QUESTION, search_query="R1_ACME")
        server = build_pilot_server(gate)
        server.daemon_threads = False
        serve(stack, server)
        ports = [server.server_port] + ([receiver.server_port] if rehearsal else [])
        child_stop = "natural"
        with (home / "stdout.txt").open("xb") as out, (home / "stderr.txt").open("xb") as err:
            with subprocess.Popen([sys.executable, "-I", "-B", str(Path(fixture.__file__)),
                    "--child", str(home), "--port", str(server.server_port)],
                    cwd=home, env=clean_child_env(home), stdin=subprocess.PIPE, stdout=out, stderr=err) as child:
                try:
                    child.stdin.write(json.dumps({"token": gate.token, "session": gate.session,
                        "question": QUESTION}).encode() + b"\n")
                    child.stdin.close()
                    deadline = time.monotonic() + 90
                    while child.poll() is None:
                        if (root / "stop-request.json").exists() or time.monotonic() >= deadline:
                            child_stop = "host_stop"
                            gate.cancel_requested.set()
                            break
                        try:
                            child.wait(timeout=.1)
                        except subprocess.TimeoutExpired:
                            continue
                except KeyboardInterrupt:
                    child_stop = "host_stop"
                    gate.cancel_requested.set()
                finally:
                    if child.poll() is None:
                        child.kill()
                        child.wait(timeout=10)
        # Drain the server's non-daemon handlers before recording terminal state.
        server.shutdown()
        server.server_close()
        native_path = home / "native.json"
        native = json.loads(native_path.read_bytes()) if native_path.exists() else {}
        if child.returncode != 0 or child_stop != "natural" or native.get("provider_calls") != 1:
            gate.cancel()
        joined = rehearsal and len(receipts) == gate.http_attempts and all(r["wire_verified"] for r in receipts)
        if rehearsal and not joined:
            gate.cancel()
        result = gate.finalize(native)
        report = {"schema": "maya.r1.l1.report.v1", "rehearsal": rehearsal, "runtime": runtime,
            "result": result, "http_attempts": gate.http_attempts, "receipts": receipts,
            "receipts_joined": joined, "child_exit": child.returncode, "child_stop": child_stop,
            "ports": ports, "child_pid": child.pid, "report_path": str(run / "report.json")}
        if not rehearsal:
            report.update(provider_response_observed=gate.provider_response_observed,
                          provider_request_id=gate.provider_request_id,
                          provider_response_id=gate.provider_response_id,
                          usage={k: gate.usage[k] for k in ("prompt_tokens", "completion_tokens",
                                 "total_tokens")} if gate.usage else None,
                          local_wire_sha256=gate.body_hash)
    report["listeners_closed"] = True
    for port in ports:
        with socket.socket() as probe:
            probe.settimeout(.15)
            if probe.connect_ex(("127.0.0.1", port)) == 0:
                report["listeners_closed"] = False
    published = publish_report(report)
    accepted = result["reason"] in {"completed", "operator_denied", "approval_expired"}
    return 0 if (published and accepted and child.returncode == 0 and (joined or not rehearsal)
                 and report["listeners_closed"] and not result["audit_unresolved"]) else 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("initialize-campaign", "initialize", "run", "stop", "cleanup", "provision"))
    parser.add_argument("--profile", type=Path)
    parser.add_argument("--campaign", type=Path)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--rehearse", action="store_true")
    modes.add_argument("--live", action="store_true")
    parser.add_argument("--hold-response", action="store_true")
    args = parser.parse_args()
    if not args.rehearse and not args.live:
        print("provider_trial_disabled", file=sys.stderr)
        return 2
    if args.campaign is None or (args.action != "initialize-campaign" and args.profile is None):
        parser.error("--campaign and (except for initialize-campaign) --profile are required")
    campaign_root = args.campaign.resolve()
    root = args.profile.resolve() if args.profile else None
    if any(p.is_relative_to(PACKAGE) for p in (campaign_root, root) if p is not None):
        parser.error("Campaign and profile must be outside the package")
    if root and (root.is_relative_to(campaign_root) or campaign_root.is_relative_to(root)):
        parser.error("Campaign and profile must be separate directories")
    try:
        if trial.LIVE_TRIAL_ENABLED is not False:
            raise ValueError("l1_rehearsal_requires_disabled_transport")
        manifest_file = PACKAGE / "manifest.json"
        manifest_bytes = manifest_file.read_bytes()
        manifest = json.loads(manifest_bytes)
        authorized = authorized_campaign(campaign_root, manifest)
        live_candidate = manifest.get("l1_authorization", {}).get("scope") == "l1-live-candidate"
        if live_candidate != args.live:
            raise GateError(403, "provider_trial_disabled")
        if args.action == "provision" and not args.live:
            raise GateError(403, "provider_trial_disabled")
        if args.hold_response and (not args.rehearse or authorized is None or args.action != "run"):
            raise ValueError("l1_hold_requires_bound_rehearsal_run")
        if args.action == "stop":
            runtime = {"manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
                       "authorized_campaign_id": authorized}
            check_owner(root, campaign_root, runtime, PROVIDER_MODEL)
            write_json(root / "stop-request.json", {"case": "L1", "requested": True})
            print("Stop requested; wait for the launcher report before cleanup.")
            return 0
        runtime = load_check("r1_installed_checks").verify_package()
        runtime["authorized_campaign_id"] = authorized
        if args.live:
            runtime["archive_sha256"] = archive_binding(campaign_root, runtime, manifest)
        def check_live():
            if not args.live:
                raise GateError(403, "provider_trial_disabled")
            verify_live_approval(campaign_root, runtime, manifest)
        if args.live and args.action in {"provision", "run"}:
            check_live()
        fixture = load_check("accept_maya_r1_offline")
        sys.path.remove(str(PACKAGE / "src"))
        fixture.FORK = Path(importlib.metadata.distribution("hermes-agent").locate_file(""))
        if not args.live:
            sys.addaudithook(fixture.network_guard)
        if args.action == "initialize-campaign":
            if authorized is not None:
                raise GateError(403, "l1_campaign_already_provisioned")
            initialize_campaign(campaign_root, runtime, fixture.PROVIDER_MODEL)
        elif args.action == "initialize":
            initialize(root, fixture, campaign_root, runtime)
        elif args.action == "provision":
            with own_profile(campaign_root):
                if not sys.stdin.isatty():
                    raise GateError(403, "l1_interactive_console_required")
                expected = campaign_binding(campaign_root, runtime, PROVIDER_MODEL)
                if json.loads((root / "profile.json").read_bytes()) != {
                        **expected, "campaign_root": str(campaign_root)}:
                    raise GateError(403, "l1_profile_mismatch")
                if (campaign_root / "l1-attempt.json").exists():
                    raise GateError(403, "l1_campaign_consumed")
                check_live()
                trial._provision(WindowsDPAPISecretStore(campaign_root / "secrets"))
        else:
            with own_profile(campaign_root if args.live else root):
                if args.action == "run":
                    if args.live and not sys.stdin.isatty():
                        raise GateError(403, "l1_interactive_console_required")
                    return run_turn(root, campaign_root, runtime, fixture, load_check("r1_tls_fixture"),
                                    rehearsal=args.rehearse, hold_response=args.hold_response, check_live=check_live)
                if args.live:
                    campaign_binding(campaign_root, runtime, PROVIDER_MODEL)
                    store = WindowsDPAPISecretStore(campaign_root / "secrets")
                    store.delete(trial.TRIAL_REF)
                    if store.contains(trial.TRIAL_REF):
                        raise ValueError("l1_cleanup_incomplete")
                    print("Local credential absent; provider revocation is separate.")
                    return 0
                check_owner(root, campaign_root, runtime, fixture.PROVIDER_MODEL)
                secret = WindowsDPAPISecretStore(root / "secrets")
                secret.delete(trial.TRIAL_REF)
                if secret.contains(trial.TRIAL_REF):
                    raise ValueError("l1_cleanup_incomplete")
                print("Local rehearsal credential absent; ledger and attempt marker preserved.")
        return 0
    except (GateError, OSError, ValueError, sqlite3.Error) as error:
        print("l1_refused:" + (error.code if isinstance(error, GateError) else type(error).__name__),
              file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
