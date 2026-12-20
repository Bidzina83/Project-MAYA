"""R1 L2 source entry; external execution is disabled in this revision."""
from contextlib import ExitStack, closing
from dataclasses import dataclass
from datetime import datetime, timezone
import argparse
import hashlib
import json
import os
from pathlib import Path
from pathlib import PurePosixPath
import queue
import secrets
import sqlite3
import subprocess
import sys
import threading
import time
import zipfile

from project_maya import r1_provider_trial as trial
from project_maya.governance import PolicyAuthorizationGateway, PolicyRule
from project_maya.memory.sqlite_vector import LocalSQLiteVectorRetriever
from project_maya.pilot_entry import clean_child_env, publish_report, serve, write_json
from project_maya.pilot_model_gate import DurablePilotAudit, GateError, build_pilot_server, strict_json
from project_maya.r1_offline import PROVIDER_MODEL, encoded
from project_maya.r1_token_envelope import LocalTokenizer


LIVE_ENABLED = False
SECONDS = 30
WIRE = "8217947f9c2268ce63f0487ecd7e3d1c7e1a2270643ffcd96d7a3a151e2fd832"
SOURCE = "business:6a6b5dd21200129f37bfef4cdb212be352fde39bb75f99d576d15c8d485f2d74:0"
QUESTION = "What are Acme payment terms?"
MEMORY = ("business.sqlite3", "records.json", "business.sqlite3-wal")
SNAPSHOT_FILES = MEMORY[:2]
SQLITE_SIDECARS = ("-wal", "-shm", "-journal")
L1_CAMPAIGN = "60fddd00dbd3460384a8f8de317d8b4b"
L1_EVIDENCE = {
    "claim": "3925d0908257d4b5bb481cdc4fd7b02f783b6c714555ab870ccae73f5160368c",
    "ledger": "289055ba4a1686dc834c74bc4458d4a0e0cc3803dfba47d1b31bb138c3b66598",
    "report": "00e192b040faa7f87f6d9d83cb7e2f7a5586836320fb9a85a746f0e0120a8a79",
    "audit": "cda9c44838a4f6f9d0a9f8f6f90c7847963ac7689a188cc9d15d902dbfe0ffe0",
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verified_inputs(package, archive, archive_sha256, manifest_sha256, l1_state):
    """Verify independently reviewed digests, not values from the activation."""
    try:
        if digest(archive) != archive_sha256 or digest(package / "manifest.json") != manifest_sha256:
            raise ValueError
        manifest = strict_json((package / "manifest.json").read_bytes())
        with zipfile.ZipFile(archive) as capsule:
            member, = [name for name in capsule.namelist()
                       if len(PurePosixPath(name).parts) == 2
                       and PurePosixPath(name).name == "manifest.json"]
            if hashlib.sha256(capsule.read(member)).hexdigest() != manifest_sha256:
                raise ValueError
        files = {p.relative_to(package).as_posix(): digest(p) for p in package.rglob("*")
                 if p.is_file() and p != package / "manifest.json"}
        if files != manifest["files"]:
            raise ValueError
    except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile):
        raise GateError(403, "l2_artifact_mismatch") from None
    try:
        claim_path = l1_state / "l1-attempt.json"
        if digest(claim_path) != L1_EVIDENCE["claim"]:
            raise ValueError
        marker = strict_json(claim_path.read_bytes())
        run = Path(marker["profile_root"]) / "run"
        ledger, report, audit = (l1_state / "campaign.sqlite3", run / "report.json", run / "audit.jsonl")
        if (l1_state / "live-approval.json").exists() or any(
            digest(p) != L1_EVIDENCE[name] for name, p in
            (("ledger", ledger), ("report", report), ("audit", audit))
        ) or any(os.path.lexists(str(ledger) + suffix) for suffix in SQLITE_SIDECARS):
            raise ValueError
        result = strict_json(report.read_bytes())
        terminal, = [event["metadata"] for event in map(strict_json, audit.read_bytes().splitlines())
                     if event["event_type"] == "pilot.terminal_outcome"]
        if (marker["campaign"] != L1_CAMPAIGN or result["runtime"]["authorized_campaign_id"] != L1_CAMPAIGN
                or result["http_attempts"] != 1 or result["result"]["reason"] != "completed"
                or terminal["campaign"] != L1_CAMPAIGN or terminal["http_attempts"] != "1"
                or terminal["body_sha256"] != WIRE or terminal["terminal_reason"] != "completed"):
            raise ValueError
        with closing(sqlite3.connect(ledger.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
            if (db.execute("SELECT id, manifest FROM campaign").fetchall() !=
                    [(L1_CAMPAIGN, encoded(dict(trial.TrialCampaign.manifest)))]
                    or db.execute("SELECT turn, wire_hash FROM reservations").fetchall() !=
                    [(terminal["turn"], WIRE)]):
                raise ValueError
    except (OSError, sqlite3.Error, ValueError, KeyError, TypeError):
        raise GateError(403, "l2_prior_debit_mismatch") from None
    return ({"archive_sha256": archive_sha256, "manifest_sha256": manifest_sha256},
            {"campaign": L1_CAMPAIGN, "attempts": 1, "reserved_microusd": 20000,
             "ledger_sha256": L1_EVIDENCE["ledger"]})


def binding(root, campaign, runtime, snapshot, prior, *, case="L2", wire=WIRE):
    return {"schema": f"maya.r1.{case.lower()}.activation.v1", "case": case, "campaign": campaign,
            "state_root": str(root), "artifact": runtime, "snapshot": snapshot,
            "prior": prior, "model": PROVIDER_MODEL, "endpoint": trial.PROPOSED_ENDPOINT,
            "wire_sha256": wire, "max_attempts": 1, "reserve_microusd": 20000}


def require_activation(root, bound, path, *, now=None):
    try:
        with path.open("rb") as stream:
            raw = stream.read(8193)
        if len(raw) > 8192:
            raise ValueError
        value = strict_json(raw)
        expires = datetime.strptime(value["expires_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=timezone.utc)
        expected = {**bound, "expires_utc": value["expires_utc"], "decision": "approve-one-" + bound["case"]}
        if (type(value["max_attempts"]) is not int or type(value["reserve_microusd"]) is not int
                or encoded(value) != encoded(expected) or str(root) != bound["state_root"]
                or not 0 < (expires - (now or datetime.now(timezone.utc))).total_seconds() <= 3600):
            raise ValueError
        return encoded(value)
    except (KeyError, TypeError, ValueError, OSError, RecursionError):
        raise GateError(403, "l2_activation_required") from None


def memory_hashes(root):
    database = root / SNAPSHOT_FILES[0]
    if any(os.path.lexists(str(database) + suffix) for suffix in SQLITE_SIDECARS):
        raise GateError(403, "l2_snapshot_mismatch")
    try:
        with database.open("rb") as stream:
            header = stream.read(20)
        # SQLite stores the write/read format versions at offsets 18 and 19.
        # Rollback-journal format is 1/1; do not open a WAL-format database here.
        if not header.startswith(b"SQLite format 3\0") or header[18:20] != b"\x01\x01":
            raise GateError(403, "l2_snapshot_mismatch")
        return {name: digest(root / name) for name in SNAPSHOT_FILES}
    except OSError:
        raise GateError(403, "l2_snapshot_mismatch") from None


def separate_snapshot(state, memory):
    return not (memory.is_relative_to(state) or state.is_relative_to(memory))


def claim(root, campaign, bound):
    try:
        write_json(root / f"{bound['case'].lower()}-attempt.json", bound)
    except FileExistsError:
        raise GateError(403, "l2_campaign_consumed") from None
    with closing(sqlite3.connect(campaign.path.as_uri() + "?mode=ro", uri=True)) as db:
        if (db.execute("SELECT id, manifest FROM campaign").fetchall() !=
                [(campaign.campaign_id, encoded(dict(campaign.manifest)))]
                or db.execute("SELECT 1 FROM reservations LIMIT 1").fetchone()):
            raise GateError(403, "l2_ledger_mismatch")


class ApprovalWindow:
    """Share the existing gate's first clock sample with the console reviewer."""
    def __init__(self):
        self.deadline = None

    def clock(self):
        now = time.monotonic()
        if self.deadline is None:
            self.deadline = now + SECONDS
        return now

    def require_current(self):
        if self.deadline is None or self.clock() >= self.deadline:
            raise GateError(403, "approval_expired")


@dataclass(frozen=True)
class Consent:
    scope: tuple
    received: float
    allow: bool


class CurrentReview:
    def __init__(self, campaign, window, stream, output, *, read_decision=None):
        self.campaign, self.window = campaign, window
        self.stream, self.output = stream, output
        self.read_decision = read_decision
        self.used = False

    def console_decision(self, scope, code):
        line = self.stream.readline()
        return Consent(scope, time.monotonic(), line.strip().lower() == code)

    def __call__(self, request):
        if self.used or self.window.deadline is None:
            return False
        self.used = True
        deadline = self.window.deadline
        scope = (self.campaign, request.actor, request.session, request.turn,
                 request.destination, request.model, request.sha256, request.body, deadline)
        print(json.dumps({"destination": request.destination, "sha256": request.sha256,
                          "payload": json.loads(request.body)}, indent=2), file=self.output, flush=True)
        code = secrets.token_hex(4)
        print(f"Type {code} to approve or n to deny, then press Enter (30-second window).",
              file=self.output, flush=True)
        opened = time.monotonic()
        choices = queue.Queue(maxsize=1)
        def read():
            try:
                choices.put(self.read_decision(scope) if self.read_decision is not None
                            else self.console_decision(scope, code))
            except Exception:
                choices.put(None)
        threading.Thread(target=read, daemon=True).start()
        try:
            # The gate owns timeout classification; don't turn expiry into a denial.
            decision = choices.get(timeout=max(0, deadline - time.monotonic()) + .05)
        except queue.Empty:
            return False
        return (type(decision) is Consent and decision.scope == scope and decision.allow is True
                and opened <= decision.received < deadline and time.monotonic() < deadline)


class L2Gate(trial._TrialGate):
    def __init__(self, *args, activation, snapshot_check, approval_window, connection=None, live=False, **kwargs):
        self.activation = activation
        self.snapshot_check = snapshot_check
        self.approval_window = approval_window
        self.connection = connection
        self.live = live
        self.reservation_started = False
        self.readback_failed = ()
        super().__init__(*args, **kwargs)

    def classify(self, native):
        result = super().classify(native)
        if self.readback_failed:
            result.update(outcome="uncertain" if self.dispatches else "failed_pre_dispatch",
                          reason="l2_readback_failed", answer=None, sources=[],
                          readback_failed=list(self.readback_failed))
            if result["audit_unresolved"]:
                result["reason"] = "terminal_audit_failed"
        return result

    def reserve_dispatch(self):
        if self.reservation_started:
            raise GateError(403, "l2_reservation_consumed")
        self.reservation_started = True
        super().reserve_dispatch()

    def prepare_body(self, raw):
        body = super().prepare_body(raw)
        if len(body) != 1502 or hashlib.sha256(body).hexdigest() != WIRE:
            raise GateError(403, "l2_wire_mismatch")
        return body

    def check_prerequisites(self, raw):
        self.activation()
        self.snapshot_check()
        super().check_prerequisites(raw)

    def check_before_http_send(self):
        if self.cancel_requested.is_set():
            raise GateError(409, "cancelled_after_dispatch")
        self.activation()
        if self.cancel_requested.is_set():
            raise GateError(409, "cancelled_after_dispatch")
        self.approval_window.require_current()

    def open_upstream_connection(self, *, deadline):
        self.activation()
        if self.connection is not None:
            return self.connection(deadline)
        if not self.live:
            raise GateError(403, "l2_live_disabled")
        return trial._ProviderConnection(trial._platform_context(), self.upstream_seconds,
            deadline=deadline, resolve=trial._resolve_public)


def run(root, memory, bound, package, fixture, secret, *, verified, connection=None,
        review_input=None, output=None, allow_recall=True, report_sink=publish_report,
        live=False, rehearsal_authority=None, offline_profile=None, review_stream=None,
        trial_profile=None):
    """Run the L2 entry against an identified capsule; injected transport is test-only."""
    if ((connection is None and not live)
            or (live and (connection is not None or rehearsal_authority is not None
                          or review_input is not None or offline_profile is not None
                          or review_stream is not None or not sys.stdin.isatty()))
            or (offline_profile is not None and (connection is None or rehearsal_authority is None))):
        raise GateError(403, "l2_live_disabled")
    case, question, search, source, gate_type = offline_profile or trial_profile or (
        "L2", QUESTION, "R1_ACME", SOURCE, L2Gate)
    legacy_probe = offline_profile is not None
    expected = binding(root.resolve(), bound["campaign"], verified[0], bound["snapshot"], verified[1],
                       case="L2" if legacy_probe else case, wire=getattr(gate_type, "wire_sha256", WIRE))
    if legacy_probe:
        expected["case"] = case
    root, memory = root.resolve(), memory.resolve()
    artifact, prior = verified
    if (not separate_snapshot(root, memory)
            or str(root) != bound["state_root"] or bound["case"] != case
            or bound["campaign"] in {prior["campaign"], prior.get("l1_campaign")}
            or str(memory) != bound["snapshot"]["path"]
            or artifact["manifest_sha256"] != digest(package / "manifest.json")):
        raise GateError(403, "l2_binding_mismatch")
    if encoded(expected) != encoded(bound):
        raise GateError(403, "l2_binding_mismatch")

    def snapshot_check():
        files = bound["snapshot"]["files"]
        if files.keys() != set(SNAPSHOT_FILES) or memory_hashes(memory) != files:
            raise GateError(403, "l2_snapshot_mismatch")

    path = root / f"{'l2' if legacy_probe else case.lower()}-approval.json"
    def authorization():
        if rehearsal_authority is not None:
            return rehearsal_authority()
        return require_activation(root, bound, path)
    initial = authorization()
    def activation():
        if authorization() != initial:
            raise GateError(403, "l2_activation_changed")

    snapshot_check()
    campaign = trial.TrialCampaign(root / "campaign.sqlite3", bound["campaign"])
    claim(root, campaign, bound)
    records = strict_json((memory / "records.json").read_bytes())
    run_dir = root / "run"
    home = run_dir / "hermes"
    plugin = home / "plugins/maya_pilot_read"
    plugin.mkdir(parents=True)
    (plugin / "__init__.py").write_text(
        "from project_maya.pilot_memory_provider import PilotMemoryProvider\n", encoding="ascii")
    (home / "config.yaml").write_text(fixture.CONFIG, encoding="utf-8")
    window = ApprovalWindow()
    review = CurrentReview(campaign.campaign_id, window, review_stream or sys.stdin, output or sys.stdout,
                           read_decision=review_input)
    with ExitStack() as stack:
        store = LocalSQLiteVectorRetriever(memory / "business.sqlite3", read_only=True)
        stack.callback(store.close)
        before = store.documents()
        audit = DurablePilotAudit(run_dir / "audit.jsonl")
        stack.callback(audit.close)
        gate = gate_type(PolicyAuthorizationGateway((PolicyRule("model.egress"),)), audit, review,
            campaign=campaign, secret_store=secret, tokenizer=LocalTokenizer(package / "r1-tokenizer"),
            activation=activation, snapshot_check=snapshot_check, approval_window=window,
            connection=connection, live=live,
            approval_seconds=SECONDS, clock=window.clock)
        stack.callback(gate.close)
        policy = (PolicyRule("memory.read", "business_document", "search", "synthetic-operator"),)
        if allow_recall:
            policy += (PolicyRule("memory.read", source, "recall", "synthetic-operator"),)
        gate.bind_memory(store, records, PolicyAuthorizationGateway(policy),
                         question=question, search_query=search)
        server = serve(stack, build_pilot_server(gate))
        server.daemon_threads = False
        with (home / "stdout.txt").open("xb") as stdout, (home / "stderr.txt").open("xb") as stderr:
            child_path = Path(fixture.__file__).resolve()
            argv = [sys.executable, "-I", "-B", str(child_path), "--child", str(home),
                    "--port", str(server.server_port)]
            with subprocess.Popen(argv, executable=sys.executable, cwd=home, env=clean_child_env(home),
                                  stdin=subprocess.PIPE, stdout=stdout, stderr=stderr) as child:
                try:
                    child.communicate(encoded({"token": gate.token, "session": gate.session,
                                                "question": question}) + b"\n", timeout=90)
                    child_stop = "natural"
                except (subprocess.TimeoutExpired, KeyboardInterrupt):
                    gate.cancel()
                    child.kill()
                    child.communicate(timeout=10)
                    child_stop = "host_stop"
        server.shutdown()
        server.server_close()
        native_path = home / "native.json"
        native, failures = {}, []
        try:
            native = strict_json(native_path.read_bytes())
            if not isinstance(native, dict):
                raise ValueError
        except (OSError, ValueError, RecursionError):
            native = {}
            failures.append("native")
        try:
            memory_same = store.documents() == before
            snapshot_check()
            if not memory_same:
                failures.append("memory")
        except (OSError, ValueError, sqlite3.Error, GateError):
            failures.append("memory")
        gate.readback_failed = tuple(failures)
        if (child.returncode != 0 or child_stop != "natural" or native.get("provider_calls") != 1
                or failures):
            gate.cancel()
        result = gate.finalize(native)
    report = {"schema": f"maya.r1.{case.lower()}.report.v1", "case": case, "rehearsal": connection is not None,
              "result": result, "http_attempts": gate.http_attempts, "receipts": [],
              "receipts_joined": False, "provider_response_observed": gate.provider_response_observed,
              "provider_request_id": gate.provider_request_id, "provider_response_id": gate.provider_response_id,
              "usage": gate.usage, "campaign": campaign.campaign_id, "wire_sha256": gate.body_hash,
              "host_pid": os.getpid(), "child_pid": child.pid, "child_exit": child.returncode,
              "child_stop": child_stop, "ports": [server.server_port],
              "native_provider_calls": native.get("provider_calls"),
              "native_runtime_origin": native.get("runtime_origin"),
              "listeners_closed": server.socket.fileno() == -1,
              "report_path": str(run_dir / "report.json")}
    return report, report_sink(report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("verify", "run"), nargs="?", default="run")
    for name in ("package", "archive", "l1-state"):
        parser.add_argument("--" + name, type=Path)
    parser.add_argument("--archive-sha256")
    parser.add_argument("--manifest-sha256")
    args = parser.parse_args()
    if args.action == "run":
        print("l2_refused:l2_live_disabled", file=sys.stderr)
        raise SystemExit(2)
    if not all((args.package, args.archive, args.l1_state, args.archive_sha256, args.manifest_sha256)):
        parser.error("verify requires artifact paths, reviewed digests, and L1 state")
    try:
        print(json.dumps(verified_inputs(args.package.resolve(), args.archive.resolve(),
            args.archive_sha256, args.manifest_sha256, args.l1_state.resolve())))
    except GateError as error:
        print("l2_refused:" + error.code, file=sys.stderr)
        raise SystemExit(2) from None
