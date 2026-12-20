"""Synthetic Stage 3 acceptance with native provider discovery and real HTTP."""
import argparse
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.metadata
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading

ROOT = Path(__file__).resolve().parents[1]
FORK = ROOT.parent / "hermes-agent"
PIN = "b13e2fd6948a59eeb59fe618914147d97a2ee90a"
INSTALLED = sorted((d.metadata["Name"], d.version) for d in importlib.metadata.distributions())
sys.path.insert(0, str(ROOT / "src"))
from project_maya.governance import PolicyAuthorizationGateway, PolicyRule
from project_maya.memory.sqlite_vector import LocalSQLiteVectorRetriever
from project_maya.pilot_business_memory import (
    ALLOWED_TEXT, QUESTION, MemoryModelGate, context_block, read_policy, seed_fixture,
)
from project_maya.pilot_model_gate import ANSWER, DurablePilotAudit


def child(home, port, case):
    def guard(event, args):
        if event == "socket.connect" and args[1][:2] != ("127.0.0.1", port):
            raise PermissionError("fixture_only")
        if event in {"subprocess.Popen", "os.system"}:
            raise PermissionError("no_subprocess")
    sys.addaudithook(guard)
    os.chdir(home)
    sys.path.insert(0, str(FORK))
    from project_maya.pilot_memory_provider import configure
    binding = json.loads(sys.stdin.readline())
    configure(port, binding["token"], binding["session"], fail_before_contact=case == "provider_failure")
    from run_agent import AIAgent
    class PilotAgent(AIAgent):
        _disable_streaming = True
        def _create_openai_client(self, client_kwargs, *, reason, shared):
            return super()._create_openai_client(dict(client_kwargs, max_retries=0, timeout=60),
                                                reason=reason, shared=shared)
    result, agent, provider = {}, None, None
    try:
        agent = PilotAgent(provider="custom", api_mode="chat_completions",
            base_url=f"http://127.0.0.1:{port}/v1", api_key=binding["token"],
            model="maya-synthetic", max_tokens=32, max_iterations=1, enabled_toolsets=[],
            skip_memory=False, skip_context_files=True, load_soul_identity=False, session_db=None,
            session_id=binding["session"], fallback_model=None, credential_pool=None,
            quiet_mode=True, save_trajectories=False, request_overrides={"stream": False})
        provider = agent._memory_manager.get_provider("maya_pilot_read")
        result.update(module=sys.modules["run_agent"].__file__, tools=len(agent.tools),
                      provider_names=[p.name for p in agent._memory_manager.providers],
                      provider_initialized=provider.initialized,
                      builtin_memory=bool(agent._memory_enabled or agent._user_profile_enabled or agent._memory_store),
                      sdk_retries=agent.client.max_retries, application_budget=agent._api_max_retries)
        if (result["tools"] or result["builtin_memory"] or not provider.initialized
                or result["provider_names"] != ["maya_pilot_read"]):
            raise RuntimeError("Unexpected memory profile")
        native = agent.run_conversation(QUESTION)
        result.update({k: native.get(k) for k in ("completed", "failed", "interrupted", "partial", "final_response")})
        result["provider_calls"] = provider.calls
        result["provider_status"] = provider.last_status
    except Exception as error:
        result["error_type"] = type(error).__name__
    finally:
        if agent is not None:
            agent.shutdown_memory_provider()
            agent.close()
        (home / "native.json").write_text(json.dumps(result), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--child", type=Path)
    parser.add_argument("--seed", type=Path)
    parser.add_argument("--port", type=int)
    parser.add_argument("--case")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.seed:
        audit = DurablePilotAudit(args.seed / "import-audit.jsonl")
        try:
            manifest = seed_fixture(args.seed / "base.sqlite3", args.seed / "documents", audit)
            (args.seed / "manifest.json").write_text(json.dumps(manifest, indent=2))
        finally:
            audit.close()
        return
    if args.child:
        return child(args.child, args.port, args.case)
    if args.output is None:
        parser.error("--output required")
    if subprocess.check_output(["git", "-C", str(FORK), "rev-parse", "HEAD"], text=True).strip() != PIN:
        raise RuntimeError("runtime pin changed")
    if subprocess.check_output(["git", "-C", str(FORK), "status", "--porcelain"]):
        raise RuntimeError("runtime dirty")
    baseline_path = ROOT / ".codex-build/reset-stage1-20261211-corrected/freeze.json"
    baseline = json.loads(baseline_path.read_text())
    if [list(r) for r in INSTALLED] != baseline["installed"]:
        raise RuntimeError("dependency inventory changed")
    for name, sha in baseline["source"].items():
        if hashlib.sha256((FORK / name).read_bytes()).hexdigest() != sha:
            raise RuntimeError("runtime source hash changed")
    output = args.output.resolve()
    if not output.is_relative_to(ROOT):
        raise ValueError("output outside workspace")
    output.mkdir(parents=True, exist_ok=False)
    files = [Path(__file__), ROOT / "src/project_maya/pilot_model_gate.py",
             ROOT / "src/project_maya/pilot_business_memory.py", ROOT / "src/project_maya/pilot_memory_provider.py",
             *sorted((ROOT / "src/project_maya/memory").glob("*.py")),
             ROOT / "src/project_maya/governance.py", ROOT / "src/project_maya/audit.py"]
    freeze = {"hermes_commit": PIN, "stage1_freeze_sha256": hashlib.sha256(baseline_path.read_bytes()).hexdigest(),
              "python_sha256": hashlib.sha256(Path(sys.executable).read_bytes()).hexdigest(),
              "installed": INSTALLED, "sources": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                                                  for p in files}}
    (output / "freeze.json").write_text(json.dumps(freeze, indent=2))
    seed = output / "import"
    seed.mkdir()
    subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--seed", str(seed)],
                   check=True, timeout=30)
    manifest = json.loads((seed / "manifest.json").read_text())
    reports = []
    cases = ("approve", "operator_deny", "read_denied", "empty", "store_failure", "provider_failure",
             "source_changed", "invalid_citation")
    for case in cases:
        root, receipts = output / case, []
        home = root / "hermes"
        home.mkdir(parents=True)
        database = root / "business.sqlite3"
        shutil.copyfile(seed / "base.sqlite3", database)
        store = LocalSQLiteVectorRetriever(database, read_only=True)
        before = store.documents()
        class Receiver(BaseHTTPRequestHandler):
            def log_message(self, *unused):
                pass
            def do_POST(self):
                raw = self.rfile.read(int(self.headers["Content-Length"]))
                parsed = json.loads(raw)
                users = [m["content"] for m in parsed["messages"] if m["role"] == "user"]
                valid = (users == [QUESTION + "\n\n" + context_block(gate.memory.context)]
                         and ALLOWED_TEXT in gate.memory.context and "DENIED_FIXTURE_B" not in raw.decode())
                receipts.append({"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw), "context_verified": valid})
                body = json.dumps({"model": "maya-synthetic", "id": "synthetic", "object": "chat.completion",
                    "created": 0, "choices": [{"index": 0, "finish_reason": "stop", "message": {
                    "role": "assistant", "content": ANSWER + (" [source:unknown]" if case == "invalid_citation" else "")}}]}).encode()
                self.send_response(200 if valid else 400)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
        receiver = ThreadingHTTPServer(("127.0.0.1", 0), Receiver)
        threading.Thread(target=receiver.serve_forever, daemon=True).start()
        audit = DurablePilotAudit(root / "audit.jsonl")
        def review(request):
            if case == "source_changed":
                writer = LocalSQLiteVectorRetriever(database)
                try:
                    record = next(r for r in manifest.values() if r["content"] == ALLOWED_TEXT)
                    writer.upsert(dict(record, content="synthetic changed source", trust_score=0.8))
                finally:
                    writer.close()
            return case != "operator_deny"
        gate = MemoryModelGate(PolicyAuthorizationGateway((PolicyRule("model.egress"),)), audit,
                               review, upstream_port=receiver.server_port)
        gate.bind_memory(store, manifest, PolicyAuthorizationGateway(()) if case == "read_denied" else read_policy(manifest),
                         search_query="no_such_fixture_term" if case == "empty" else "Acme")
        if case == "store_failure":
            store.close()
        from project_maya.pilot_model_gate import build_pilot_server
        server = build_pilot_server(gate)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        plugin = home / "plugins/maya_pilot_read"
        plugin.mkdir(parents=True)
        (plugin / "__init__.py").write_text("from project_maya.pilot_memory_provider import PilotMemoryProvider\n")
        (home / "config.yaml").write_text("agent:\n  environment_probe: false\n  api_max_retries: 1\nmodel:\n  context_length: 65536\n  ollama_num_ctx: 65536\ncompression:\n  enabled: false\nmemory:\n  provider: maya_pilot_read\n  memory_enabled: false\n  user_profile_enabled: false\n")
        env = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR", "PATH") if k in os.environ}
        env.update(HERMES_HOME=str(home), HOME=str(home), USERPROFILE=str(home), APPDATA=str(home),
                   LOCALAPPDATA=str(home), TEMP=str(home), TMP=str(home), HERMES_DISABLE_LAZY_INSTALLS="1")
        try:
            with (home / "stdout.txt").open("wb") as stdout, (home / "stderr.txt").open("wb") as stderr:
                process = subprocess.Popen([sys.executable, "-I", "-B", str(Path(__file__).resolve()),
                    "--child", str(home), "--port", str(server.server_port), "--case", case],
                    cwd=home, env=env, stdin=subprocess.PIPE, stdout=stdout, stderr=stderr)
                stop = "natural"
                try:
                    process.communicate(json.dumps({"token": gate.token, "session": gate.session}).encode() + b"\n", timeout=90)
                except subprocess.TimeoutExpired:
                    gate.cancel()
                    process.kill()
                    process.communicate(timeout=10)
                    stop = "watchdog_kill"
            native_path = home / "native.json"
            native = json.loads(native_path.read_text()) if native_path.exists() else {}
            result = gate.finalize(native)
            check = LocalSQLiteVectorRetriever(database, read_only=True)
            try:
                after = check.documents()
            finally:
                check.close()
            reasons = {"approve": "completed", "operator_deny": "operator_denied",
                       "read_denied": "memory_denied", "empty": "memory_empty", "store_failure": "memory_failed",
                       "provider_failure": "memory_pending", "source_changed": "memory_changed",
                       "invalid_citation": "response_invalid"}
            counts = 1 if case in {"approve", "invalid_citation"} else 0
            audits = [json.loads(line) for line in (root / "audit.jsonl").read_text().splitlines()]
            terminal = [e for e in audits if e["event_type"] == "pilot.terminal_outcome"]
            passed = (stop == "natural" and process.returncode == 0 and native.get("provider_calls") == 1
                      and native.get("provider_initialized") is True and native.get("tools") == 0
                      and native.get("builtin_memory") is False and native.get("sdk_retries") == 0
                      and native.get("application_budget") == 1 and len(receipts) == counts
                      and all(r["context_verified"] and r["sha256"] == gate.body_hash for r in receipts)
                      and result["reason"] == reasons[case]
                      and native.get("completed") is (case == "approve")
                      and native.get("failed") is (case != "approve")
                      and bool(result["answer"]) is (case == "approve")
                      and len(result["sources"]) == int(case == "approve")
                      and len(terminal) == 1 and terminal[0]["metadata"]["terminal_reason"] == reasons[case]
                      and terminal[0]["metadata"]["memory_status"] == gate.memory.status
                      and gate.memory.calls == (0 if case == "provider_failure" else 1)
                      and ((before != after) if case == "source_changed" else before == after))
            reports.append({"case": case, "passed": passed, "native": native, "result": result,
                            "receipts": receipts, "reads": gate.memory.calls,
                            "business_unchanged": before == after,
                            "audit_events": [e["event_type"] for e in audits]})
            (output / "results.json").write_text(json.dumps(reports, indent=2))
            print(case, "PASS" if passed else "FAIL", result, flush=True)
            if not passed:
                raise RuntimeError("Stage 3 case failed; stop")
        finally:
            server.shutdown()
            server.server_close()
            receiver.shutdown()
            receiver.server_close()
            gate.close()
            audit.close()
            store.close()


if __name__ == "__main__":
    main()
