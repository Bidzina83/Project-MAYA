import hashlib
from pathlib import Path
import sqlite3

import pytest

from project_maya.memory.sqlite_vector import LocalSQLiteVectorRetriever, inspect_local_vector_store


@pytest.mark.parametrize("name", ["memory.sqlite3", "memory #fragment.sqlite3", "memory %2F [data].sqlite3"])
def test_inspection_escapes_path_and_remains_readonly(tmp_path, name):
    path = tmp_path / name
    store = LocalSQLiteVectorRetriever(path)
    store.upsert({"id": "one", "content": "synthetic fixture"})
    store.close()
    before = hashlib.sha256(path.read_bytes()).hexdigest()
    result = inspect_local_vector_store(path)
    assert result["status"] == "ready" and result["records"] == 1
    assert result["vectors"] == 0 and result["schema_version"] == 1
    assert hashlib.sha256(path.read_bytes()).hexdigest() == before
    # Read-only WAL access can create SQLite coordination sidecars, not records.
    assert {p.name for p in tmp_path.iterdir()} <= {name, name + "-wal", name + "-shm"}


def test_inspection_of_relative_path(tmp_path, monkeypatch):
    path = tmp_path / "relative #memory.sqlite3"
    store = LocalSQLiteVectorRetriever(path)
    store.close()
    monkeypatch.chdir(tmp_path)
    assert inspect_local_vector_store(Path(path.name))["status"] == "ready"


def test_inspection_never_creates_a_missing_database(tmp_path):
    path = tmp_path / "missing #memory.sqlite3"
    assert inspect_local_vector_store(path) == {"status": "missing", "records": 0, "vectors": 0}
    assert not path.exists()


def test_inspection_does_not_repair_corrupt_database(tmp_path):
    path = tmp_path / "corrupt.sqlite3"
    path.write_bytes(b"invalid synthetic database")
    before = path.read_bytes()
    with pytest.raises(sqlite3.DatabaseError):
        inspect_local_vector_store(path)
    assert path.read_bytes() == before
