"""Six fixed slow-header observations on installed libraries; no model calls."""
from contextlib import ExitStack, closing, nullcontext
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sqlite3
import threading
import time


def run(package, output, tls, load):
    from project_maya.governance import PolicyAuthorizationGateway, PolicyRule
    from project_maya.memory.sqlite_vector import LocalSQLiteVectorRetriever
    from project_maya.pilot_business_memory import QUESTION, context_block, read_policy, seed_fixture
    from project_maya.pilot_model_gate import DurablePilotAudit, GateError
    from project_maya.r1_offline import Campaign, DUMMY_KEY, LOGICAL_MODEL, SECRET_REF
    from project_maya.r1_offline_tls import OfflineTLSGate
    from project_maya.r1_token_envelope import LocalTokenizer
    from project_maya.secrets import InMemoryEnterpriseSecretBackend
    import project_maya.r1_offline_tls as transport
    assert Path(transport.__file__).resolve().is_relative_to(package)
    results = []
    for loaded, number in ((False, 0), (False, 1), (False, 2), (True, 0), (True, 1), (True, 2)):
        directory = output / f"headers-{int(loaded)}-{number}"
        directory.mkdir()
        receipts, reviews, opened, durations = [], [], [], []
        state = {"headers_finished": False}
        with ExitStack() as stack:
            audit = DurablePilotAudit(directory / "audit.jsonl")
            stack.callback(audit.close)
            records = seed_fixture(directory / "business.sqlite3", directory / "documents", audit)
            store = LocalSQLiteVectorRetriever(directory / "business.sqlite3", read_only=True)
            stack.callback(store.close)
            before = store.documents()
            class Receiver(BaseHTTPRequestHandler):
                def log_message(self, *args): pass
                def do_POST(self):
                    self.connection.settimeout(2)
                    body = self.rfile.read(int(self.headers["Content-Length"]))
                    receipts.append({"sha256": hashlib.sha256(body).hexdigest(), "bytes": len(body),
                        "wire_verified": bool(reviews and body == reviews[0].body
                            and self.path == "/v1/chat/completions"
                            and self.headers.get("Authorization") == "Bearer " + DUMMY_KEY)})
                    try:
                        for byte in b"HTTP/1.1 200 OK\r\nContent-Length: 100\r\n\r\n":
                            self.wfile.write(bytes([byte])); self.wfile.flush(); time.sleep(.025)
                        state["headers_finished"] = True
                    except OSError:
                        pass
            server = tls.secure_server(ThreadingHTTPServer(("127.0.0.1", 0), Receiver), output / "disposable-tls")
            thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": .01})
            thread.start()
            stack.callback(thread.join, 2)
            stack.callback(server.server_close)
            stack.callback(server.shutdown)
            secret = InMemoryEnterpriseSecretBackend()
            secret.write(SECRET_REF, DUMMY_KEY)
            stack.callback(secret.delete, SECRET_REF)
            def review(request):
                reviews.append(request)
                return True
            gate = OfflineTLSGate(PolicyAuthorizationGateway((PolicyRule("model.egress"),)), audit, review,
                upstream_port=server.server_port, ca_file=output / "disposable-tls/ca.pem",
                campaign=Campaign.initialize(directory / "campaign.sqlite3"), secret_store=secret,
                tokenizer=LocalTokenizer(package / "r1-tokenizer"), upstream_seconds=.15)
            stack.callback(gate.close)
            gate.bind_memory(store, records, read_policy(records))
            gate.memory.prefetch({"query": QUESTION, "session": gate.session})
            raw = json.dumps({"model": LOGICAL_MODEL, "max_tokens": 1024, "stream": False,
                "options": {"num_ctx": 65536}, "messages": [{"role": "system", "content": "NATIVE_TEST_SYSTEM"},
                {"role": "user", "content": QUESTION + "\n\n" + context_block(gate.memory.context)}]}).encode()
            original_open, original_dispatch = gate.open_upstream_connection, gate._dispatch
            def open_connection(**kwargs):
                connection = original_open(**kwargs)
                opened.append(connection)
                return connection
            def dispatch(body):
                start = time.monotonic()
                try: return original_dispatch(body)
                finally: durations.append((start, time.monotonic()))
            gate.open_upstream_connection, gate._dispatch = open_connection, dispatch
            workers = []
            error = None
            with load.bounded_load(package, directory) if loaded else nullcontext(workers) as workers:
                try:
                    gate.admit(gate.token)
                    gate.execute(raw)
                except GateError as caught:
                    error = caught
                result = gate.finalize({})
                elapsed = durations[0][1] - durations[0][0] if len(durations) == 1 else None
                value = {"loaded": loaded, "observation": number, "budget_seconds": .15,
                    "dispatch_seconds": elapsed, "strict_limit_seconds": 1, "receipts": receipts,
                    "reason": error.code if error else "unexpected_success", "result": result,
                    "diagnostic": gate.transport_diagnostic, "headers_finished": state["headers_finished"]}
                (directory / "observation.json").write_text(json.dumps(value, indent=2), encoding="utf-8")
                assert error is not None and error.code == "upstream_uncertain"
                assert len(durations) == 1 and elapsed < 1
                assert len(receipts) == gate.dispatches == 1 and receipts[0]["wire_verified"]
                assert not state["headers_finished"] and result["answer"] is None
                assert not result["delivery_committed"] and not result["audit_unresolved"]
                assert gate.transport_diagnostic["phase"] == "response_headers"
                assert not gate.transport_diagnostic["cleanup_failed"] and gate._credential is None
                assert len(opened) == 1 and opened[0].owned_socket.fileno() == -1
                assert all(r.closed and r.raw.closed for c in opened for r in c.readers)
                with closing(sqlite3.connect(gate.campaign.path)) as db:
                    assert db.execute("SELECT COUNT(*) FROM reservations").fetchone()[0] == 1
                assert store.documents() == before
            if loaded:
                assert len(workers) == 2 and all(w["iterations"] > 0 and w["wall_seconds"] >= 8
                    and w["start_monotonic"] <= durations[0][0] < durations[0][1] <= w["end_monotonic"]
                    for w in workers)
            value["load_workers"] = workers
        assert not thread.is_alive() and not secret.contains(SECRET_REF)
        events = [json.loads(line) for line in (directory / "audit.jsonl").read_text().splitlines()]
        terminal = [e for e in events if e["event_type"] == "pilot.terminal_outcome"]
        assert len(terminal) == 1 and terminal[0]["metadata"]["terminal_reason"] == "upstream_uncertain"
        assert DUMMY_KEY not in (directory / "audit.jsonl").read_text()
        value.update(passed=True, terminal_count=1, listeners_closed=True, business_unchanged=True)
        (directory / "report.json").write_text(json.dumps(value, indent=2), encoding="utf-8")
        results.append(value)
        print(directory.name, "PASS", elapsed, flush=True)
    return results
