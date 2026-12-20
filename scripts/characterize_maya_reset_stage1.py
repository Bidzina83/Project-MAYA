"""Bounded, synthetic real-Hermes characterization; never a product launcher."""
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

PIN = "b13e2fd6948a59eeb59fe618914147d97a2ee90a"
ROOT = Path(__file__).resolve().parents[1]
FORK = ROOT.parent / "hermes-agent"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def child(home, port):
    # A guard against accidental test egress, not product containment.
    def guard(event, args):
        if event == "socket.connect":
            address = args[1]
            if not isinstance(address, tuple) or address[:2] != ("127.0.0.1", port):
                raise PermissionError("characterization_nonfixture_network")
        if event in {"subprocess.Popen", "os.system"}:
            raise PermissionError("characterization_subprocess_disabled")
    sys.addaudithook(guard)
    os.chdir(home)
    sys.path.insert(0, str(FORK))
    from run_agent import AIAgent
    class PilotAgent(AIAgent):
        # Source-confirmed native non-streaming switch and client factory seam.
        _disable_streaming = True

        def _create_openai_client(self, client_kwargs, *, reason, shared):
            return super()._create_openai_client(
                dict(client_kwargs, max_retries=0, timeout=3.0),
                reason=reason, shared=shared)
    agent = None
    result = {}
    try:
        agent = PilotAgent(provider="custom", api_mode="chat_completions",
                        base_url=f"http://127.0.0.1:{port}/v1", api_key="synthetic",
                        model="maya-synthetic", max_tokens=32, max_iterations=1,
                        enabled_toolsets=[], skip_memory=True, skip_context_files=True,
                        load_soul_identity=False, session_db=None, fallback_model=None,
                        credential_pool=None, quiet_mode=True, save_trajectories=False,
                        request_overrides={"stream": False})
        result["module"] = sys.modules["run_agent"].__file__
        result["tools"] = len(agent.tools)
        result["application_attempt_budget"] = agent._api_max_retries
        result["sdk_max_retries"] = getattr(agent.client, "max_retries", None)
        turn = agent.run_conversation("Synthetic purchase order 1042: payment within 30 days. What are the terms?")
        result["final_response"] = turn.get("final_response")
        result["turn_keys"] = sorted(turn)
        result["failed"] = turn.get("failed")
        result["completed"] = turn.get("completed")
    except Exception as error:
        result["error_type"] = type(error).__name__
    finally:
        if agent is not None:
            agent.close()
        (home / "child-result.json").write_text(json.dumps(result), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--child", type=Path)
    parser.add_argument("--port", type=int)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.child:
        child(args.child, args.port)
        return
    if args.output is None:
        parser.error("--output required; must not already exist")
    head = subprocess.check_output(["git", "-C", str(FORK), "rev-parse", "HEAD"], text=True).strip()
    if head != PIN or subprocess.check_output(["git", "-C", str(FORK), "status", "--porcelain"]):
        raise RuntimeError("Hermes pin/worktree mismatch")
    output = args.output.resolve()
    if not output.is_relative_to(ROOT):
        raise ValueError("Output must stay in workspace")
    output.mkdir(parents=True, exist_ok=False)
    paths = subprocess.check_output(["git", "-C", str(FORK), "ls-files", "-z"]).decode().split("\0")
    freeze = {"hermes_commit": PIN, "python": sys.version,
              "python_sha256": digest(Path(sys.executable)),
              "harness_sha256": digest(Path(__file__)),
              "installed": sorted((d.metadata["Name"], d.version) for d in importlib.metadata.distributions()),
              "source": {p: digest(FORK / p) for p in paths if p and (FORK / p).is_file()},
              "lock_reproducibility_verified": False}
    (output / "freeze.json").write_text(json.dumps(freeze, indent=2), encoding="utf-8")
    reports = []
    for case in ("success", "unavailable", "refusal", "delayed", "cancelled", "malformed"):
        receipts = []
        received = threading.Event()
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *unused):
                pass
            def do_POST(self):
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 131072:
                    self.send_error(413)
                    return
                raw = self.rfile.read(size)
                receipts.append({"path": self.path, "bytes": len(raw),
                                 "sha256": hashlib.sha256(raw).hexdigest(), "body": json.loads(raw)})
                if self.path == "/v1/chat/completions":
                    received.set()
                if case in {"delayed", "cancelled"}:
                    time.sleep(2)
                body = b"{" if case == "malformed" else json.dumps({
                    "id": "synthetic", "object": "chat.completion", "created": 0,
                    "model": "maya-synthetic", "choices": [{"index": 0,
                        "message": {"role": "assistant", "content": "Payment within 30 days."},
                        "finish_reason": "stop"}]}).encode()
                if case == "refusal":
                    body = b'{"error":{"message":"Synthetic policy refusal","type":"permission_denied","code":"maya_denied"}}'
                try:
                    self.send_response(403 if case == "refusal" else 200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    pass
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        port = server.server_port
        if case == "unavailable":
            server.server_close()
        else:
            threading.Thread(target=server.serve_forever, daemon=True).start()
        home = output / case
        home.mkdir()
        (home / "config.yaml").write_text("agent:\n  environment_probe: false\n  api_max_retries: 1\nmodel:\n  context_length: 65536\n  ollama_num_ctx: 65536\ncompression:\n  enabled: false\n", encoding="ascii")
        env = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR", "PATH") if k in os.environ}
        env.update(HERMES_HOME=str(home), HOME=str(home), USERPROFILE=str(home),
                   APPDATA=str(home), LOCALAPPDATA=str(home), TEMP=str(home), TMP=str(home),
                   HERMES_DISABLE_LAZY_INSTALLS="1", PYTHONIOENCODING="utf-8")
        with (home / "stdout.txt").open("wb") as stdout, (home / "stderr.txt").open("wb") as stderr:
            process = subprocess.Popen([sys.executable, "-I", "-B", str(Path(__file__).resolve()),
                                        "--child", str(home), "--port", str(port)],
                                       cwd=home, env=env, stdout=stdout, stderr=stderr)
            stop = "natural"
            try:
                if case == "cancelled":
                    if received.wait(45):
                        process.terminate()
                        stop = "host_terminated_after_receipt_not_cooperative_cancel"
                process.wait(timeout=45)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
                stop = "host_deadline_kill"
        if case != "unavailable":
            server.shutdown()
            server.server_close()
        child_result = home / "child-result.json"
        reports.append({"case": case, "receipts": receipts, "exit_code": process.returncode,
                        "stop": stop, "child": json.loads(child_result.read_text()) if child_result.exists() else None,
                        "state_files": sorted(str(p.relative_to(home)) for p in home.rglob("*") if p.is_file())})
        (output / "results.json").write_text(json.dumps(reports, indent=2), encoding="utf-8")
        print(case, len(receipts), stop, flush=True)


if __name__ == "__main__":
    main()
