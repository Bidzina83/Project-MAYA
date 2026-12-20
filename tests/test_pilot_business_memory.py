import hashlib
import json
import sqlite3

import pytest

from project_maya.governance import PolicyAuthorizationGateway, PolicyRule
from project_maya.memory.sqlite_vector import LocalSQLiteVectorRetriever
from project_maya.pilot_business_memory import (
    ALLOWED_TEXT, DENIED_TEXT, QUESTION, MemoryModelGate, context_block, read_policy, seed_fixture,
)
from project_maya.pilot_model_gate import GateError
from test_pilot_model_gate import Audit, RESPONSE


@pytest.fixture
def bound(tmp_path):
    audit = Audit()
    path = tmp_path / "business.sqlite3"
    manifest = seed_fixture(path, tmp_path / "documents", audit)
    store = LocalSQLiteVectorRetriever(path, read_only=True)
    gate = MemoryModelGate(PolicyAuthorizationGateway((PolicyRule("model.egress"),)), audit,
                           lambda _: True, upstream_port=1)
    gate.bind_memory(store, manifest, read_policy(manifest))
    yield gate, store, path, manifest
    gate.close()
    store.close()


def read(gate):
    return gate.memory.prefetch({"query": QUESTION, "session": gate.session})


def body(gate):
    return json.dumps({"model": "maya-synthetic", "max_tokens": 32, "stream": False,
                       "options": {"num_ctx": 65536}, "messages": [{"role": "user",
                       "content": QUESTION + "\n\n" + context_block(gate.memory.context)}]}).encode()


def test_read_provenance_and_no_mutation(bound):
    gate, store, path, manifest = bound
    before = store.documents()
    result = read(gate)
    assert ALLOWED_TEXT in result["context"] and DENIED_TEXT not in result["context"]
    assert "DENIED_FIXTURE_B" not in result["context"]
    assert len(gate.memory.records) == 1
    assert all(r["source_hash"] == hashlib.sha256(r["content"].encode()).hexdigest()
               for r in gate.memory.records)
    assert read(gate) == result and gate.memory.calls == 1
    gate.check_prerequisites(body(gate))
    assert store.documents() == before
    with pytest.raises(sqlite3.OperationalError):
        store.upsert(before[0])


@pytest.mark.parametrize("fault,code", [("pending", "memory_pending"), ("empty", "memory_empty"),
                                       ("denied", "memory_denied"), ("failed", "memory_failed")])
def test_nonready_receipt_blocks_model(bound, fault, code):
    gate, store, _, _ = bound
    if fault == "empty":
        gate.memory.search_query = "no_such_fixture_term"
    if fault == "denied":
        gate.memory.governed._gateway = PolicyAuthorizationGateway(())
    if fault == "failed":
        store.close()
    if fault != "pending":
        with pytest.raises(GateError):
            read(gate)
    gate.admit(gate.token)
    with pytest.raises(GateError) as error:
        gate.execute(body(gate))
    assert error.value.code == code and gate.dispatches == 0


@pytest.mark.parametrize("change", ["missing_block", "duplicate_block", "changed_query", "forged_session"])
def test_exact_context_and_scope(bound, change):
    gate, _, _, _ = bound
    read(gate)
    if change in {"changed_query", "forged_session"}:
        request = {"query": QUESTION if change == "forged_session" else "other", "session": gate.session}
        if change == "forged_session":
            request["session"] = "other"
        with pytest.raises(GateError):
            gate.memory.prefetch(request)
    else:
        raw = json.loads(body(gate))
        raw["messages"][0]["content"] = QUESTION if change == "missing_block" else (
            raw["messages"][0]["content"] + context_block(gate.memory.context))
        with pytest.raises(GateError) as error:
            gate.check_prerequisites(json.dumps(raw).encode())
        assert error.value.code == "memory_context_mismatch"


def test_postread_source_change_blocks_approval(bound):
    gate, _, path, manifest = bound
    read(gate)
    writer = LocalSQLiteVectorRetriever(path)
    try:
        record = next(r for r in manifest.values() if r["content"] == ALLOWED_TEXT)
        writer.upsert(dict(record, content="altered synthetic source", trust_score=0.8))
    finally:
        writer.close()
    with pytest.raises(GateError) as error:
        gate.check_prerequisites(body(gate))
    assert error.value.code == "memory_changed" and gate.dispatches == 0


def test_memory_audit_failure_is_not_empty(bound):
    gate, _, _, _ = bound
    gate.audit = Audit("authorization.memory")
    with pytest.raises(GateError):
        read(gate)
    assert gate.memory.status == "failed" and gate.audit_failed


def test_store_missing_or_unknown_schema_is_not_created(tmp_path):
    missing = tmp_path / "missing.sqlite3"
    with pytest.raises(sqlite3.OperationalError):
        LocalSQLiteVectorRetriever(missing, read_only=True)
    assert not missing.exists()
    database = tmp_path / "unknown.sqlite3"
    connection = sqlite3.connect(database)
    connection.execute("CREATE TABLE memory_metadata(key TEXT,value TEXT)")
    connection.execute("INSERT INTO memory_metadata VALUES('schema_version','999')")
    connection.commit()
    connection.close()
    before = database.read_bytes()
    with pytest.raises(ValueError):
        LocalSQLiteVectorRetriever(database, read_only=True)
    assert database.read_bytes() == before


def test_model_success_has_host_sources_and_no_business_write(bound):
    gate, store, _, _ = bound
    before = store.documents()
    read(gate)
    gate._dispatch = lambda _: RESPONSE
    gate.admit(gate.token)
    gate.execute(body(gate))
    gate.deliver(lambda: None)
    result = gate.finalize(dict(completed=True, failed=False, final_response="Payment within 30 days."))
    assert result["memory_status"] == "ready" and len(result["sources"]) == 1
    assert result["answer"] and store.documents() == before
    terminal = gate.audit.records[-1]
    assert terminal.metadata["memory_status"] == "ready"
    assert terminal.metadata["context_sha256"] == gate.memory.digest


def test_corrupt_readonly_database_is_not_repaired(tmp_path):
    database = tmp_path / "corrupt.sqlite3"
    database.write_bytes(b"synthetic invalid SQLite database")
    before = database.read_bytes()
    with pytest.raises(sqlite3.DatabaseError):
        LocalSQLiteVectorRetriever(database, read_only=True)
    assert database.read_bytes() == before


def test_wrong_token_and_late_prefetch_cannot_read(bound):
    gate, _, _, _ = bound
    with pytest.raises(GateError) as error:
        gate.memory.authenticate("wrong")
    assert error.value.code == "unauthenticated" and gate.memory.calls == 0
    gate.admit(gate.token)
    with pytest.raises(GateError) as error:
        read(gate)
    assert error.value.code == "memory_turn_unavailable" and gate.memory.calls == 0


def test_copied_context_does_not_create_cross_turn_receipt(bound):
    gate, store, _, manifest = bound
    read(gate)
    other = MemoryModelGate(gate.gateway, Audit(), lambda _: True, upstream_port=1)
    other.bind_memory(store, manifest, read_policy(manifest))
    other.memory.context = gate.memory.context
    with pytest.raises(GateError) as error:
        other.check_prerequisites(body(other))
    assert error.value.code == "memory_pending"
    other.close()
