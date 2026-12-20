"""One three-case observation of frozen installed TLS code; no runtime patches."""
import argparse
from contextlib import ExitStack
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
import zlib

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / (".codex-build/r1-installed-tls-20261211-verification2/"
                  "Extraction 1 # portable/Maya-R1-Offline-TLS-2")
CERTS = ROOT / ".codex-build/r1-installed-tls-20261211-verification2/evidence/disposable-tls"
ARCHIVE = ROOT / ".codex-build/r1-installed-tls-20261211-candidate2/Maya-R1-Offline-TLS-2.zip"
ARCHIVE_SHA = "f6400020a5027ef1432cb882fdf072964be338ba1752f2932dccf85b9f3803eb"
MANIFEST_SHA = "4907f5a5b57773c202b096ef3d69b47ac1dff4ac8b883844dd584aca8a717705"
CASES = ("normal", "slow_headers", "slow_headers_load")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2)


def check_tree():
    if sha(PACKAGE / "manifest.json") != MANIFEST_SHA:
        raise ValueError("frozen_manifest_changed")
    manifest = json.loads((PACKAGE / "manifest.json").read_bytes())
    files = {p.relative_to(PACKAGE).as_posix(): sha(p) for p in PACKAGE.rglob("*")
             if p.is_file() and p != PACKAGE / "manifest.json"}
    if files != manifest["files"]:
        raise ValueError("frozen_payload_changed")
    return len(files)


def guard(event, args):
    if event == "socket.connect" and args[1][0] != "127.0.0.1":
        raise PermissionError("trace_loopback_only")
    if event == "socket.getaddrinfo" and args[0] not in ("127.0.0.1", None):
        raise PermissionError("trace_no_external_dns")


def load_worker(output, number):
    # Defined read-only workload: two workers, eight seconds, no unbounded growth.
    raw = (PACKAGE / "python/python313.zip").read_bytes()
    vocab = PACKAGE / "r1-tokenizer/o200k_base.tiktoken"
    start = time.monotonic()
    cpu = time.process_time()
    count = 0
    (output / f"load-{number}.ready").touch(exist_ok=False)
    while time.monotonic() - start < 8:
        hashlib.sha256(vocab.read_bytes()).digest()
        zlib.compress(raw, 6)
        count += 1
    save(output / f"load-{number}.json", {"iterations": count,
        "wall_seconds": time.monotonic() - start, "cpu_seconds": time.process_time() - cpu,
        "bytes_per_compress": len(raw), "writes_to_candidate": 0})


def observe(output, case):
    from project_maya.governance import PolicyAuthorizationGateway, PolicyRule
    from project_maya.memory.sqlite_vector import LocalSQLiteVectorRetriever
    from project_maya.pilot_business_memory import QUESTION, context_block, read_policy, seed_fixture
    from project_maya.pilot_model_gate import DurablePilotAudit, GateError
    from project_maya.r1_offline import Campaign, DUMMY_KEY, LOGICAL_MODEL, PROVIDER_MODEL, SECRET_REF
    from project_maya.r1_offline_tls import OfflineTLSGate
    from project_maya.r1_token_envelope import LocalTokenizer
    from project_maya.secrets import InMemoryEnterpriseSecretBackend
    import project_maya.r1_offline_tls as transport
    assert Path(transport.__file__).resolve().is_relative_to(PACKAGE)
    assert Path(sys.prefix).resolve() == (PACKAGE / "python").resolve()
    spec = importlib.util.spec_from_file_location("frozen_tls_fixture", PACKAGE / "checks/r1_tls_fixture.py")
    fixture = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fixture)
    events, receipts = [], []
    owner = threading.get_ident()
    watchdog_ids = set()
    def mark(name, **extra):
        events.append({"at_ns": time.monotonic_ns(), "event": name,
                       "thread": threading.get_ident(), **extra})
    def profile(frame, event, arg):
        if event not in {"call", "return", "c_call", "c_return", "c_exception"}:
            return
        filename = frame.f_code.co_filename.replace("\\", "/").rsplit("/", 1)[-1]
        function = frame.f_code.co_name
        identity = threading.get_ident()
        target = frame.f_locals.get("self")
        if filename == "threading.py" and function == "run" and type(target) is threading.Timer:
            watchdog_ids.add(identity)
        if identity != owner and identity not in watchdog_ids:
            return
        if filename not in {"r1_offline_tls.py", "client.py", "ssl.py", "socket.py", "threading.py"}:
            return
        if filename == "threading.py" and function not in {
                "run", "start", "join", "_wait_for_tstate_lock", "wait", "set", "cancel"}:
            return
        name = function if event in {"call", "return"} else getattr(arg, "__qualname__", str(type(arg)))
        item = {"at_ns": time.monotonic_ns(), "event": event, "file": filename,
                "function": name, "caller": function, "frame": id(frame),
                "thread": identity, "role": "owner" if identity == owner else "watchdog"}
        if filename == "r1_offline_tls.py" and function == "__init__" and event == "return":
            item["deadline_ns"] = int(target.deadline * 1e9)
        events.append(item)
    with ExitStack() as stack:
        audit = DurablePilotAudit(output / "audit.jsonl")
        stack.callback(audit.close)
        records = seed_fixture(output / "business.sqlite3", output / "documents", audit)
        store = LocalSQLiteVectorRetriever(output / "business.sqlite3", read_only=True)
        stack.callback(store.close)
        class Receiver(BaseHTTPRequestHandler):
            def log_message(self, *args): pass
            def do_POST(self):
                raw = self.rfile.read(int(self.headers["Content-Length"]))
                receipts.append(hashlib.sha256(raw).hexdigest())
                mark("fixture.http_received")
                try:
                    if case != "normal":
                        for n, byte in enumerate(b"HTTP/1.1 200 OK\r\nContent-Length: 100\r\n\r\n"):
                            self.wfile.write(bytes([byte])); self.wfile.flush()
                            mark("fixture.header_byte", index=n)
                            time.sleep(.025)
                        return
                    body = json.dumps({"model": PROVIDER_MODEL, "usage": {"prompt_tokens": 100,
                        "completion_tokens": 20, "total_tokens": 120}, "choices": [{
                        "finish_reason": "stop", "message": {"role": "assistant", "content": json.dumps({
                        "answer": "Payment within 30 days.", "source_ids": [gate.memory.records[0]["id"]],
                        "abstained": False})}}]}).encode()
                    self.send_response(200); self.send_header("Content-Length", str(len(body)))
                    self.end_headers(); self.wfile.write(body)
                except OSError:
                    mark("fixture.peer_closed")
        server = fixture.secure_server(ThreadingHTTPServer(("127.0.0.1", 0), Receiver), CERTS)
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": .01})
        thread.start()
        stack.callback(thread.join, 2); stack.callback(server.server_close); stack.callback(server.shutdown)
        secret = InMemoryEnterpriseSecretBackend()
        secret.write(SECRET_REF, DUMMY_KEY)
        gate = OfflineTLSGate(PolicyAuthorizationGateway((PolicyRule("model.egress"),)), audit,
            lambda request: True, upstream_port=server.server_port, ca_file=CERTS / "ca.pem",
            campaign=Campaign.initialize(output / "campaign.sqlite3"), secret_store=secret,
            tokenizer=LocalTokenizer(PACKAGE / "r1-tokenizer"),
            upstream_seconds=2 if case == "normal" else .15)
        stack.callback(gate.close)
        gate.bind_memory(store, records, read_policy(records))
        gate.memory.prefetch({"query": QUESTION, "session": gate.session})
        raw = json.dumps({"model": LOGICAL_MODEL, "max_tokens": 1024, "stream": False,
            "options": {"num_ctx": 65536}, "messages": [{"role": "system", "content": "TRACE_NATIVE_SYSTEM"},
            {"role": "user", "content": QUESTION + "\n\n" + context_block(gate.memory.context)}]}).encode()
        workers = []
        if case == "slow_headers_load":
            for n in range(2):
                p = subprocess.Popen([sys.executable, "-I", "-B", str(Path(__file__).resolve()),
                    "--worker", str(n), "--output", str(output)], cwd=output)
                workers.append(p)
            deadline = time.monotonic() + 10
            while not all((output / f"load-{n}.ready").exists() for n in range(2)):
                if time.monotonic() >= deadline: raise TimeoutError("load_startup")
                time.sleep(.01)
        reason = "response_validated"
        mark("observation.start")
        sys.setprofile(profile)
        threading.setprofile(profile)
        try:
            gate.admit(gate.token)
            gate.execute(raw)
        except GateError as error:
            reason = error.code
        finally:
            sys.setprofile(None)
            threading.setprofile(None)
            mark("observation.end")
            for p in workers:
                try: p.wait(timeout=12)
                finally:
                    if p.poll() is None: p.kill(); p.wait(timeout=3)
        assert all(p.returncode == 0 for p in workers)
        result = gate.finalize({})
        mark("cleanup.begin")
    mark("cleanup.end")
    save(output / "trace.json", {"schema": "maya.r1.observational-timing.v1", "case": case,
        "runtime_origin": transport.__file__, "runtime_sha256": sha(Path(transport.__file__)),
        "configured_seconds": 2 if case == "normal" else .15,
        "unchanged_slow_dispatch_acceptance_seconds": 1, "reason": reason,
        "result": result, "receiver_count": len(receipts), "receiver_hashes": receipts,
        "events": events, "live_calls": 0, "runtime_patched": False,
        "observer": "sys.setprofile/threading.setprofile; in-memory timestamps; no method replacements",
        "observer_effect": "Profiling and timestamp collection add overhead; this is diagnosis, not acceptance."})
    assert len(receipts) == gate.dispatches == 1
    assert reason == ("response_validated" if case == "normal" else "upstream_uncertain")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--case", choices=CASES)
    parser.add_argument("--worker", type=int, choices=(0, 1))
    args = parser.parse_args()
    sys.addaudithook(guard)
    output = args.output.resolve()
    if args.worker is not None:
        return load_worker(output, args.worker)
    if args.case:
        return observe(output, args.case)
    if not output.is_relative_to(ROOT / ".codex-build"):
        parser.error("trace output must be a new workspace build directory")
    output.mkdir(parents=True, exist_ok=False)
    assert sha(ARCHIVE) == ARCHIVE_SHA
    files = check_tree()
    before_certs = {p.name: sha(p) for p in CERTS.iterdir() if p.is_file()}
    save(output / "freeze.json", {"archive_sha256": ARCHIVE_SHA, "manifest_sha256": MANIFEST_SHA,
        "payload_files": files, "observer_sha256": sha(Path(__file__)), "cases": CASES,
        "certificates": before_certs, "automatic_repeats": 0, "runtime_changes": 0,
        "load": "two read/hash/compress processes for eight seconds, only in third case",
        "old_failure_unchanged": True, "live_calls": 0})
    for case in CASES:
        run = output / case
        run.mkdir()
        with (run / "stdout.txt").open("xb") as stdout, (run / "stderr.txt").open("xb") as stderr:
            subprocess.run([str(PACKAGE / "python/python.exe"), "-I", "-B", str(Path(__file__).resolve()),
                "--case", case, "--output", str(run)], cwd=run,
                env={k: v for k, v in os.environ.items() if k in {"SYSTEMROOT", "WINDIR", "PATH"}},
                stdout=stdout, stderr=stderr, check=True, timeout=40)
        print(case, "observed", flush=True)
    assert check_tree() == files and sha(ARCHIVE) == ARCHIVE_SHA
    assert before_certs == {p.name: sha(p) for p in CERTS.iterdir() if p.is_file()}
    save(output / "completion.json", {"observations": 3, "archive_unchanged": True,
        "payload_unchanged": True, "certificates_unchanged": True, "live_calls": 0,
        "readiness_accepted": False, "reports": {case: sha(output / case / "trace.json") for case in CASES}})


if __name__ == "__main__": main()
