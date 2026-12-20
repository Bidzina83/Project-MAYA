"""Ordinary installed, synthetic-only Maya/Hermes pilot (not production)."""
import argparse
from contextlib import ExitStack
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path
import platform
import queue
import subprocess
import sys
import sysconfig
import threading
from uuid import uuid4

from .governance import PolicyAuthorizationGateway, PolicyRule
from .memory.sqlite_vector import LocalSQLiteVectorRetriever
from .pilot_business_memory import (
    ALLOWED_TEXT, DENIED_TEXT, FIELDS, QUESTION, MemoryModelGate,
    context_block, read_policy, seed_fixture,
)
from .pilot_model_gate import ANSWER, MODEL, DurablePilotAudit, build_pilot_server

PIN = "b13e2fd6948a59eeb59fe618914147d97a2ee90a"
PROFILE = "maya.synthetic.installed-pilot.v1"
# These reviewed native seams are checked at startup, not a full supply-chain attestation.
RUNTIME_HASHES = {
    "run_agent.py": "fe308a9a9e8a9757e39db9c2eb5579b2287c0debf33a27488cfcd7f6017330b5",
    "agent/agent_init.py": "070a03318756d03e016d4621dcf9b2e205c791e152cdc5e24f0b4b7dd422855d",
    "agent/memory_manager.py": "4fd75a3cafc105c9b0abe7e502fcb32d330825f7d036b7090e3582ac610b15d5",
    "agent/memory_provider.py": "96dab095cbb81ed361a0a08bf501840bfd51121fe760b7296595be39d40a411f",
}
CONFIG = ("agent:\n  environment_probe: false\n  api_max_retries: 1\n"
          "model:\n  context_length: 65536\n  ollama_num_ctx: 65536\n"
          "compression:\n  enabled: false\n"
          "memory:\n  provider: maya_pilot_read\n  memory_enabled: false\n"
          "  user_profile_enabled: false\n")


def verify_interpreter():
    if (sys.version_info[:3] != (3, 13, 14) or platform.system() != "Windows"
            or sysconfig.get_platform() != "win-amd64"):
        raise ValueError("unsupported_python_profile")


def verify_runtime():
    verify_interpreter()
    distribution = importlib.metadata.distribution("hermes-agent")
    maya = importlib.metadata.distribution("project_maya")
    for installed in (distribution, maya):
        direct = json.loads(installed.read_text("direct_url.json") or "{}")
        if direct.get("dir_info", {}).get("editable"):
            raise ValueError("editable_install_not_supported")
    if distribution.version != "0.17.0":
        raise ValueError("unsupported_hermes_version")
    for name, expected in RUNTIME_HASHES.items():
        path = Path(distribution.locate_file(name)).resolve()
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError("native_contract_changed")
    for name, installed in (("run_agent", distribution), ("project_maya", maya)):
        origin = Path(importlib.util.find_spec(name).origin).resolve()
        expected = Path(installed.locate_file("run_agent.py" if name == "run_agent"
                                             else "project_maya/__init__.py")).resolve()
        if origin != expected or not origin.is_relative_to(Path(sys.prefix).resolve()):
            raise ValueError("noninstalled_module_origin")
    return {"python": platform.python_version(), "hermes_version": distribution.version,
            "reviewed_commit": PIN, "native_seams_verified": len(RUNTIME_HASHES)}


def write_json(path, value):
    raw = (json.dumps(value, indent=2, ensure_ascii=True) + "\n").encode()
    with path.open("xb", buffering=0) as stream:
        if stream.write(raw) != len(raw):
            raise OSError("incomplete_report")
        os.fsync(stream.fileno())


def publish_report(report):
    """Report persistence failure must not erase an already committed effect."""
    path = Path(report["report_path"])
    try:
        write_json(path, report)
    except OSError as error:
        result = report["result"]
        fallback = {
            "schema": report.get("schema", PROFILE), "outcome": "report_write_failed",
            "error_type": type(error).__name__, "answer": None,
            "turn_outcome": result["outcome"], "turn_reason": result["reason"],
            "dispatches": result["dispatches"],
            "delivery_committed": result["delivery_committed"],
            "audit_unresolved": result["audit_unresolved"],
            "receipts_joined": report["receipts_joined"],
            "receiver_receipts": len(report["receipts"]),
            "child_exit": report["child_exit"], "child_stop": report["child_stop"],
            "listeners_closed": report["listeners_closed"],
            "ports": report["ports"],
            "run_path": str(path.parent), "report_path": str(path),
            "audit_path": str(path.parent / "audit.jsonl"),
            "report_persisted": False, "production_qualified": False,
            "containment_qualified": False,
        }
        if type(report.get("http_attempts")) is int:
            fallback["http_attempts"] = report["http_attempts"]
        if "response_rejection" in result:
            fallback["response_rejection"] = result["response_rejection"]
            fallback["provider_response_observed"] = report["provider_response_observed"]
        if "response_handoff" in result:
            fallback["response_handoff"] = result["response_handoff"]
        print(json.dumps(fallback), flush=True)
        return False
    print(json.dumps(report, indent=2), flush=True)
    return True


def load_profile(root):
    profile = json.loads((root / "profile.json").read_text(encoding="utf-8"))
    if set(profile) != {"schema", "hermes_commit", "records"} or (
            profile["schema"] != PROFILE or profile["hermes_commit"] != PIN):
        raise ValueError("incompatible_pilot_profile")
    records = profile["records"]
    if (not isinstance(records, dict) or len(records) != 2
            or {r["content"] for r in records.values()} != {ALLOWED_TEXT, DENIED_TEXT}):
        raise ValueError("incompatible_fixture_manifest")
    for key, record in records.items():
        name = "acme-po-1042.txt" if record["content"] == ALLOWED_TEXT else "restricted.txt"
        document = root / "documents" / name
        if (set(record) != set(FIELDS) or key != record["id"]
                or record["source_path"] != name
                or record["category"] != "business_document"
                or hashlib.sha256(document.read_bytes()).hexdigest() != record["source_hash"]):
            raise ValueError("fixture_manifest_changed")
    store = LocalSQLiteVectorRetriever(root / "business.sqlite3", read_only=True)
    try:
        observed = {r["id"]: {k: r[k] for k in FIELDS} for r in store.documents()}
        if observed != records:
            raise ValueError("business_records_changed")
    except BaseException:
        store.close()
        raise
    return store, records


class ConsoleReview:
    def __init__(self, stream, output, seconds=30):
        self.stream, self.output, self.seconds = stream, output, seconds

    def __call__(self, request):
        print(json.dumps({"destination": request.destination, "sha256": request.sha256,
                          "payload": json.loads(request.body)}, indent=2), file=self.output, flush=True)
        print(f"Type y to approve or n to deny, then press Enter ({self.seconds:g} seconds).",
              file=self.output, flush=True)
        lines = queue.Queue(maxsize=1)
        def read():
            try:
                lines.put(self.stream.readline())
            except Exception:
                lines.put("")
        threading.Thread(target=read, daemon=True).start()
        try:
            return lines.get(timeout=self.seconds).strip().lower() == "y"
        except queue.Empty:
            return False


def child(home, port):
    verify_runtime()
    binding = json.loads(sys.stdin.readline())
    from .pilot_memory_provider import configure
    configure(port, binding["token"], binding["session"])
    from run_agent import AIAgent
    class PilotAgent(AIAgent):
        _disable_streaming = True
        def _create_openai_client(self, client_kwargs, *, reason, shared):
            return super()._create_openai_client(dict(client_kwargs, max_retries=0, timeout=60),
                                                reason=reason, shared=shared)
    agent, result = None, {}
    try:
        agent = PilotAgent(provider="custom", api_mode="chat_completions",
            base_url=f"http://127.0.0.1:{port}/v1", api_key=binding["token"],
            model=MODEL, max_tokens=32, max_iterations=1, enabled_toolsets=[],
            skip_memory=False, skip_context_files=True, load_soul_identity=False,
            session_db=None, session_id=binding["session"], fallback_model=None,
            credential_pool=None, quiet_mode=True, save_trajectories=False,
            request_overrides={"stream": False})
        provider = agent._memory_manager.get_provider("maya_pilot_read")
        result.update(tools=len(agent.tools), sdk_retries=agent.client.max_retries,
            application_budget=agent._api_max_retries, provider_initialized=provider.initialized,
            provider_names=[p.name for p in agent._memory_manager.providers],
            builtin_memory=bool(agent._memory_enabled or agent._user_profile_enabled or agent._memory_store),
            runtime_origin=sys.modules["run_agent"].__file__, maya_origin=__file__)
        if (result["tools"] or result["builtin_memory"] or not provider.initialized
                or result["provider_names"] != ["maya_pilot_read"]
                or result["sdk_retries"] != 0 or result["application_budget"] != 1):
            raise ValueError("native_profile_mismatch")
        native = agent.run_conversation(QUESTION)
        result.update({k: native.get(k) for k in
                       ("completed", "failed", "interrupted", "partial", "final_response")})
        result["provider_calls"] = provider.calls
    except Exception as error:
        result = {"error_type": type(error).__name__}
    finally:
        if agent is not None:
            try:
                agent.shutdown_memory_provider()
                agent.close()
            except Exception as error:
                result = {"error_type": type(error).__name__}
        write_json(home / "native.json", result)
    return 2 if "error_type" in result else 0


def clean_child_env(home):
    env = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR", "PATH") if k in os.environ}
    env.update(HERMES_HOME=str(home), HOME=str(home), USERPROFILE=str(home), APPDATA=str(home),
               LOCALAPPDATA=str(home), TEMP=str(home), TMP=str(home), HERMES_DISABLE_LAZY_INSTALLS="1")
    return env


def serve(stack, server):
    thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
    thread.start()
    def stop():
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
    stack.callback(stop)
    return server


def run_turn(root, store, records, runtime):
    run = root / "runs" / uuid4().hex
    home = run / "hermes"
    home.mkdir(parents=True)
    plugin = home / "plugins/maya_pilot_read"
    plugin.mkdir(parents=True)
    (plugin / "__init__.py").write_text("from project_maya.pilot_memory_provider import PilotMemoryProvider\n")
    (home / "config.yaml").write_text(CONFIG)
    receipts, native = [], {}
    with ExitStack() as stack:
        audit = DurablePilotAudit(run / "audit.jsonl")
        stack.callback(audit.close)
        class Receiver(BaseHTTPRequestHandler):
            def log_message(self, *unused):
                pass
            def do_POST(self):
                self.connection.settimeout(5)
                size = int(self.headers.get("Content-Length", "0"))
                if not 1 <= size <= 131072:
                    self.send_error(413)
                    return
                raw = self.rfile.read(size)
                users = [m["content"] for m in json.loads(raw)["messages"] if m["role"] == "user"]
                valid = (self.path == "/v1/chat/completions"
                    and users == [QUESTION + "\n\n" + context_block(gate.memory.context)]
                    and ALLOWED_TEXT in gate.memory.context and "DENIED_FIXTURE_B" not in raw.decode())
                receipts.append({"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw),
                                 "context_verified": valid})
                write_json(run / "receiver.json", receipts)
                raw_response = json.dumps({"model": MODEL, "id": "synthetic", "object": "chat.completion",
                    "created": 0, "choices": [{"index": 0, "finish_reason": "stop", "message": {
                    "role": "assistant", "content": ANSWER}}]}).encode()
                self.send_response(200 if valid else 400)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw_response)))
                self.end_headers()
                self.wfile.write(raw_response)
        receiver = serve(stack, ThreadingHTTPServer(("127.0.0.1", 0), Receiver))
        gate = MemoryModelGate(PolicyAuthorizationGateway((PolicyRule("model.egress"),)), audit,
            ConsoleReview(sys.stdin, sys.stdout), upstream_port=receiver.server_port)
        gate.bind_memory(store, records, read_policy(records))
        stack.callback(gate.close)
        server = serve(stack, build_pilot_server(gate))
        ports = [server.server_port, receiver.server_port]
        with (home / "stdout.txt").open("xb") as stdout, (home / "stderr.txt").open("xb") as stderr:
            process = subprocess.Popen([sys.executable, "-I", "-B", "-m", "project_maya.pilot_entry",
                "--child", str(home), "--port", str(server.server_port)], cwd=home,
                env=clean_child_env(home), stdin=subprocess.PIPE, stdout=stdout, stderr=stderr)
            stop = "natural"
            try:
                process.communicate(json.dumps({"token": gate.token, "session": gate.session}).encode()
                                    + b"\n", timeout=90)
            except (subprocess.TimeoutExpired, KeyboardInterrupt):
                stop = "host_stop"
                gate.cancel()
                process.kill()
                process.communicate(timeout=10)
            finally:
                if process.poll() is None:
                    gate.cancel()
                    process.kill()
                    process.wait(timeout=10)
        if (home / "native.json").exists():
            native = json.loads((home / "native.json").read_text())
        if process.returncode or stop != "natural":
            gate.cancel()
        joined = (native.get("provider_calls") == 1
                  and len(receipts) == gate.dispatches
                  and all(r["sha256"] == gate.body_hash and r["context_verified"] for r in receipts))
        if not joined and gate.delivery_committed:
            gate.cancel()
        result = gate.finalize(native)
        if not receipts:
            write_json(run / "receiver.json", [])
        report = {"schema": PROFILE, "runtime": runtime, "result": result,
                  "receipts": receipts, "native": native, "child_exit": process.returncode,
                  "child_stop": stop, "receipts_joined": joined,
                  "ports": ports, "report_path": str(run / "report.json"),
                  "production_qualified": False, "containment_qualified": False}
    report["listeners_closed"] = True
    if not publish_report(report):
        return 2
    negative = result["reason"] in {"operator_denied", "approval_expired", "policy_denied"}
    return 0 if not process.returncode and (result["answer"] or negative) and not result["audit_unresolved"] else 2


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--synthetic-pilot", action="store_true")
    parser.add_argument("--data-dir", type=Path)
    parser.add_argument("--initialize", action="store_true")
    parser.add_argument("--child", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--port", type=int, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.child:
        return child(args.child, args.port)
    if not args.synthetic_pilot or args.data_dir is None:
        parser.error("--synthetic-pilot and --data-dir are required; no production use")
    try:
        runtime = verify_runtime()
        if os.name == "nt":
            import ctypes
            if ctypes.windll.shell32.IsUserAnAdmin():
                raise ValueError("use_non_administrator_terminal")
        root = args.data_dir.resolve()
        if root.is_relative_to(Path(sys.prefix).resolve()) or root.is_relative_to(Path(__file__).resolve().parent):
            raise ValueError("data_must_be_outside_installation")
        if args.initialize:
            root.mkdir(parents=True, exist_ok=False)
        elif not root.is_dir():
            raise ValueError("initialize_new_pilot_directory_explicitly")
        lock = root / ".pilot-running"
        with lock.open("x"):
            pass
        try:
            if args.initialize:
                audit = DurablePilotAudit(root / "import-audit.jsonl")
                try:
                    records = seed_fixture(root / "business.sqlite3", root / "documents", audit)
                    write_json(root / "profile.json", {"schema": PROFILE, "hermes_commit": PIN, "records": records})
                finally:
                    audit.close()
            store, records = load_profile(root)
            try:
                return run_turn(root, store, records, runtime)
            finally:
                store.close()
        finally:
            lock.unlink()
    except (Exception, KeyboardInterrupt) as error:
        print(json.dumps({"outcome": "pilot_failed", "error_type": type(error).__name__,
                          "answer": None, "production_qualified": False}), flush=True)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
