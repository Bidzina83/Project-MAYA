"""Run bounded synthetic pilot acceptance against the real reviewed Hermes fork."""
import argparse
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[1]
FORK = ROOT.parent / "hermes-agent"
PIN = "b13e2fd6948a59eeb59fe618914147d97a2ee90a"
INSTALLED = sorted((d.metadata["Name"], d.version) for d in importlib.metadata.distributions())
sys.path.insert(0, str(ROOT / "src"))
from project_maya.governance import PolicyAuthorizationGateway, PolicyRule
from project_maya.pilot_model_gate import ANSWER, DurablePilotAudit, PilotModelGate, build_pilot_server


def child(home, port):
    def guard(event, args):
        if event == "socket.connect" and args[1][:2] != ("127.0.0.1", port):
            raise PermissionError("fixture_only")
        if event in {"subprocess.Popen", "os.system"}:
            raise PermissionError("no_subprocess")
    sys.addaudithook(guard)
    os.chdir(home)
    sys.path.insert(0, str(FORK))
    from run_agent import AIAgent
    class PilotAgent(AIAgent):
        _disable_streaming = True
        def _create_openai_client(self, client_kwargs, *, reason, shared):
            return super()._create_openai_client(dict(client_kwargs, max_retries=0, timeout=60.0),
                                                reason=reason, shared=shared)
    result, agent = {}, None
    try:
        agent = PilotAgent(provider="custom", api_mode="chat_completions",
            base_url=f"http://127.0.0.1:{port}/v1", api_key=sys.stdin.readline().strip(),
            model="maya-synthetic", max_tokens=32, max_iterations=1, enabled_toolsets=[],
            skip_memory=True, skip_context_files=True, load_soul_identity=False, session_db=None,
            fallback_model=None, credential_pool=None, quiet_mode=True, save_trajectories=False,
            request_overrides={"stream": False})
        result.update(module=sys.modules["run_agent"].__file__, tools=len(agent.tools),
                      application_budget=agent._api_max_retries, sdk_retries=agent.client.max_retries)
        native = agent.run_conversation("Synthetic purchase order 1042: payment within 30 days. What are the terms?")
        result.update({k: native.get(k) for k in ("completed", "failed", "interrupted", "partial", "final_response")})
    except Exception as error:
        result["error_type"] = type(error).__name__
    finally:
        if agent is not None:
            agent.close()
        (home / "native.json").write_text(json.dumps(result), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--child", type=Path)
    parser.add_argument("--port", type=int)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.child:
        return child(args.child, args.port)
    if args.output is None:
        parser.error("--output required")
    if subprocess.check_output(["git", "-C", str(FORK), "rev-parse", "HEAD"], text=True).strip() != PIN:
        raise RuntimeError("source pin mismatch")
    if subprocess.check_output(["git", "-C", str(FORK), "status", "--porcelain"]):
        raise RuntimeError("dirty runtime")
    output = args.output.resolve()
    if not output.is_relative_to(ROOT):
        raise ValueError("output outside workspace")
    output.mkdir(parents=True, exist_ok=False)
    stage1 = ROOT / ".codex-build/reset-stage1-20261211-corrected/freeze.json"
    baseline = json.loads(stage1.read_text())
    # Snapshot before adding src so editable metadata is not counted twice.
    installed = INSTALLED
    if [list(x) for x in installed] != baseline["installed"]:
        raise RuntimeError("dependency inventory changed")
    for name, sha in baseline["source"].items():
        if hashlib.sha256((FORK / name).read_bytes()).hexdigest() != sha:
            raise RuntimeError("source hash mismatch")
    freeze = {"hermes_commit": PIN, "stage1_freeze_sha256": hashlib.sha256(stage1.read_bytes()).hexdigest(),
              "python_sha256": hashlib.sha256(Path(sys.executable).read_bytes()).hexdigest(),
              "installed": installed, "sources": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in [Path(__file__), ROOT / "src/project_maya/pilot_model_gate.py",
                          ROOT / "src/project_maya/governance.py", ROOT / "src/project_maya/audit.py"]}}
    (output / "freeze.json").write_text(json.dumps(freeze, indent=2))
    reports = []
    cases = ("approve", "operator_deny", "policy_deny", "expire", "cancel_before",
             "cancel_after", "audit_before", "audit_after", "upstream_unavailable", "malformed",
             "expire_during_audit", "cancel_before_delivery", "terminal_audit_fault")
    for case in cases:
        home = output / case
        home.mkdir()
        receipts = []
        class Receiver(BaseHTTPRequestHandler):
            def log_message(self, *unused):
                pass
            def do_POST(self):
                raw = self.rfile.read(int(self.headers["Content-Length"]))
                receipts.append({"path": self.path, "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)})
                if case == "cancel_after":
                    gate.cancel()
                body = b"{" if case == "malformed" else json.dumps({
                    "model": "maya-synthetic", "choices": [{"index": 0, "finish_reason": "stop",
                    "message": {"role": "assistant", "content": ANSWER}}],
                    "id": "synthetic", "object": "chat.completion", "created": 0}).encode()
                try:
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                except OSError:
                    pass
        upstream = ThreadingHTTPServer(("127.0.0.1", 0), Receiver)
        port = upstream.server_port
        if case == "upstream_unavailable":
            upstream.server_close()
        else:
            threading.Thread(target=upstream.serve_forever, daemon=True).start()
        durable = DurablePilotAudit(home / "audit.jsonl")
        class FaultAudit:
            def write(self, record):
                if ((case == "audit_before" and record.event_type == "pilot.dispatch_intent")
                        or (case == "audit_after" and record.event_type == "pilot.dispatch_outcome")
                        or (case == "terminal_audit_fault" and record.event_type == "pilot.terminal_outcome")):
                    raise OSError("synthetic audit fault")
                if case == "expire_during_audit" and record.event_type == "pilot.dispatch_intent":
                    time.sleep(0.7)
                if case == "cancel_before_delivery" and record.event_type == "pilot.response_delivery":
                    gate.cancel()
                durable.write(record)
        def review(request):
            if case == "expire":
                time.sleep(0.15)
            if case == "cancel_before":
                gate.cancel()
            return case != "operator_deny"
        gate = PilotModelGate(PolicyAuthorizationGateway(() if case == "policy_deny" else (
            PolicyRule("model.egress", "model:maya-synthetic", "dispatch", "synthetic-operator"),)),
            FaultAudit(), review, upstream_port=port,
            approval_seconds=0.05 if case == "expire" else (0.5 if case == "expire_during_audit" else 30))
        server = build_pilot_server(gate)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        (home / "config.yaml").write_text("agent:\n  environment_probe: false\n  api_max_retries: 1\nmodel:\n  context_length: 65536\n  ollama_num_ctx: 65536\ncompression:\n  enabled: false\n")
        env = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR", "PATH") if k in os.environ}
        env.update(HERMES_HOME=str(home), HOME=str(home), USERPROFILE=str(home), APPDATA=str(home),
                   LOCALAPPDATA=str(home), TEMP=str(home), TMP=str(home), HERMES_DISABLE_LAZY_INSTALLS="1")
        try:
            with (home / "stdout.txt").open("wb") as stdout, (home / "stderr.txt").open("wb") as stderr:
                process = subprocess.Popen([sys.executable, "-I", "-B", str(Path(__file__).resolve()),
                    "--child", str(home), "--port", str(server.server_port)], cwd=home, env=env,
                    stdin=subprocess.PIPE, stdout=stdout, stderr=stderr)
                stopped = "natural"
                try:
                    process.communicate((gate.token + "\n").encode(), timeout=90)
                except subprocess.TimeoutExpired:
                    gate.cancel()
                    process.kill()
                    process.communicate(timeout=10)
                    stopped = "watchdog_kill"
            native_path = home / "native.json"
            native = json.loads(native_path.read_text()) if native_path.exists() else {}
            outcome = gate.finalize(native)
            expected = 0 if case in {"operator_deny", "policy_deny", "expire", "cancel_before", "audit_before", "upstream_unavailable", "expire_during_audit"} else 1
            reasons = {"approve": "completed", "operator_deny": "operator_denied",
                       "policy_deny": "policy_denied", "expire": "approval_expired",
                       "cancel_before": "cancelled", "cancel_after": "cancelled_after_dispatch",
                       "audit_before": "audit_or_gate_failed", "audit_after": "audit_or_gate_failed",
                       "upstream_unavailable": "upstream_uncertain", "malformed": "response_invalid",
                       "expire_during_audit": "approval_expired",
                       "cancel_before_delivery": "cancelled_after_dispatch",
                       "terminal_audit_fault": "terminal_audit_failed"}
            expected_outcomes = {"approve": "completed", "operator_deny": "operator_denied",
                                 "policy_deny": "policy_denied", "expire": "approval_expired",
                                 "cancel_before": "cancelled", "audit_before": "failed_pre_dispatch",
                                 "expire_during_audit": "approval_expired"}
            base_events = ["model_request_validated", "policy_decision"]
            sequences = {
                "policy_deny": base_events,
                "expire": base_events,
                "cancel_before": base_events,
                "operator_deny": base_events + ["operator_decision"],
                "audit_before": base_events + ["operator_decision"],
            }
            sequence = sequences.get(case, base_events + ["operator_decision", "dispatch_intent"])
            if case in {"approve", "cancel_before_delivery", "terminal_audit_fault"}:
                sequence = sequence + ["dispatch_outcome", "response_delivery"]
            unresolved = case in {"audit_before", "audit_after", "terminal_audit_fault"}
            if not unresolved:
                sequence = sequence + ["terminal_outcome"]
            audits = [json.loads(line) for line in (home / "audit.jsonl").read_text().splitlines()]
            expected_dispatches = int(case not in {"operator_deny", "policy_deny", "expire", "cancel_before", "audit_before", "expire_during_audit"})
            terminals = [e for e in audits if e["event_type"] == "pilot.terminal_outcome"]
            native_success = case in {"approve", "terminal_audit_fault"}
            terminal_ok = ((not terminals) if unresolved else (
                len(terminals) == 1 and terminals[0]["decision"] == outcome["outcome"]
                and terminals[0]["metadata"]["terminal_reason"] == reasons[case]
                and int(terminals[0]["metadata"]["dispatches"]) == expected_dispatches))
            passed = (stopped == "natural" and process.returncode == 0 and bool(native)
                      and native.get("tools") == 0 and native.get("sdk_retries") == 0
                      and native.get("application_budget") == 1 and len(receipts) == expected
                      and native.get("completed") is native_success
                      and native.get("failed") is (not native_success)
                      and outcome["reason"] == reasons[case]
                      and outcome["outcome"] == expected_outcomes.get(case, "uncertain")
                      and outcome["dispatches"] == expected_dispatches
                      and outcome["delivery_committed"] is native_success
                      and outcome["audit_unresolved"] is unresolved
                      and [e["event_type"] for e in audits] == ["pilot." + e for e in sequence]
                      and terminal_ok
                      and all(e["metadata"]["body_sha256"] == gate.body_hash
                              and int(e["metadata"]["body_bytes"]) == gate.body_bytes
                              for e in audits)
                      and ((outcome["answer"] == ANSWER) if case == "approve" else outcome["answer"] is None)
                      and all(r["sha256"] == gate.body_hash for r in receipts))
            reports.append({"case": case, "passed": passed, "stop": stopped,
                            "native": native, "outcome": outcome, "receipts": receipts,
                            "audit_events": [e["event_type"] for e in audits],
                            "terminal_verified": terminal_ok})
            (output / "results.json").write_text(json.dumps(reports, indent=2))
            print(case, "PASS" if passed else "FAIL", outcome, flush=True)
            if not passed:
                raise RuntimeError("acceptance case failed; stop before more runs")
        finally:
            server.shutdown()
            server.server_close()
            if case != "upstream_unavailable":
                upstream.shutdown()
                upstream.server_close()
            gate.close()
            durable.close()


if __name__ == "__main__":
    main()
