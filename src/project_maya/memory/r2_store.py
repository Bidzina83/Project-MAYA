"""Versioned R2 extension of the existing SQLite retriever (no V1 migration)."""
from contextlib import closing, contextmanager
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import stat
import threading
from uuid import uuid4
from ..governance import ActionDeniedError
from ..audit import NullAuditSink

from .sqlite_vector import LocalSQLiteVectorRetriever, _prepare_document


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(path):
    path = Path(os.path.abspath(path))
    for part in (path, *path.parents):
        if os.path.lexists(part):
            info = part.lstat()
            if part.is_symlink() or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                raise ValueError("redirected_path")
    if path.resolve() != path:
        raise ValueError("redirected_path")
    return path


class R2Store(LocalSQLiteVectorRetriever):
    """Same record/FTS storage, with a catalog and explicit schema boundary."""

    requires_collection_binding = True
    _lease = None

    def __init__(self, path, *, read_only=False, _ownership=None):
        self._ownership = _ownership
        super().__init__(path, read_only=read_only)

    def _open_lease(self, service, *, mode):
        if self._lease is not None or service.store is not self:
            raise ActionDeniedError('collection_busy')
        self._lease = (service, threading.current_thread(), mode)

    def _close_lease(self, service):
        if self._lease is not None and self._lease[0] is service:
            self._lease = None

    def check_governed(self, facade, operation):
        lease = self._lease
        if (lease is None or lease[0].governed is not facade or lease[1] is not threading.current_thread()
                or lease[2] != 'normal' or isinstance(facade._audit_sink, NullAuditSink)):
            raise ActionDeniedError('collection_lease_required')
        service = lease[0]
        if (self.pending() or not service._authorized_collection() or canonical(self.path)!=self.path
                or self._execute("SELECT value FROM memory_metadata WHERE key='schema_version'").fetchone()!=('3',)):
            raise ActionDeniedError('collection_not_ready')
        service._event('readiness',operation,'collection',None,'allow')

    def validate_admitted(self, facade, record):
        self.check_governed(facade,'recall')
        return self._lease[0]._validate(record)

    def governed_search(self, facade, query, category, limit):
        self.check_governed(facade,'search')
        if category not in (None,'business_document') or type(limit) is not int or limit<1:
            raise ActionDeniedError('r2_search_mode')
        status, records = self._lease[0]._select(query, min(limit,3))
        if status=='denied':
            raise ActionDeniedError('memory_denied')
        if status not in ('ready','empty'):
            raise ValueError('memory_'+status)
        return records

    @classmethod
    def initialize(cls, path, *, _ownership=None):
        path = canonical(path)
        if _ownership is not None:
            _ownership.require(path)
        if not path.parent.is_dir():
            raise ValueError("missing_collection_root")
        with path.open("xb"):
            pass
        with closing(LocalSQLiteVectorRetriever(path)) as initial:
            db = initial._require_connection()
            with db:
                db.execute("CREATE TABLE r2_sources (source_id TEXT PRIMARY KEY, source_json TEXT NOT NULL)")
                db.execute("CREATE TABLE r2_pending (operation_id TEXT PRIMARY KEY)")
                db.execute("INSERT INTO memory_metadata VALUES ('r2_authority','unbound')")
                db.execute("INSERT INTO memory_metadata VALUES ('r2_collection_id',?)", (uuid4().hex,))
                db.execute("UPDATE memory_metadata SET value='3' WHERE key='schema_version'")
        return cls(path, _ownership=_ownership)

    def _open(self):
        self._path = canonical(self._path)
        if self._ownership is not None:
            self._ownership.require(self._path)
        if not self._path.is_file():
            raise ValueError("missing_r2_store")
        mode = "ro" if self._read_only else "rw"
        db = sqlite3.connect(self._path.as_uri() + "?mode=" + mode, uri=True, timeout=2,
                             check_same_thread=self._ownership is not None)
        try:
            if self._read_only and self._ownership is not None and self._ownership.verified_inspection:
                db.execute('PRAGMA query_only=ON')
                if db.execute('PRAGMA query_only').fetchone() != (1,):
                    raise ValueError('inspection_readback')
            if db.execute("SELECT value FROM memory_metadata WHERE key='schema_version'").fetchone() != ('3',):
                raise ValueError("wrong_r2_schema")
            for table in ('r2_sources', 'r2_pending', 'memory_records', 'memory_records_fts'):
                db.execute(f'SELECT * FROM {table} LIMIT 0')
            if db.execute("SELECT value FROM memory_metadata WHERE key='r2_authority'").fetchone() is None:
                raise ValueError('missing_r2_authority')
            identity = db.execute("SELECT value FROM memory_metadata WHERE key='r2_collection_id'").fetchone()
            if identity is None or len(identity[0]) != 32 or any(c not in '0123456789abcdef' for c in identity[0]):
                raise ValueError('missing_r2_collection_identity')
            if db.execute('PRAGMA quick_check').fetchone() != ('ok',):
                raise ValueError('invalid_r2_store')
            db.execute('PRAGMA busy_timeout=2000')
            db.execute('PRAGMA query_only=ON' if self._read_only else 'PRAGMA synchronous=FULL')
        except Exception:
            try: db.close()
            except Exception:
                if self._ownership is not None: self._ownership.unresolved=True
                raise
            raise
        self._connection = db

    def upsert(self, doc):
        raise ValueError('use_source_transaction')

    def bulk_upsert(self, docs):
        raise ValueError('use_source_transaction')

    def replace_embeddings(self, embeddings):
        raise ValueError('r2_embeddings_disabled')

    def source(self, source_id):
        row = self._execute('SELECT source_json FROM r2_sources WHERE source_id=?', (source_id,)).fetchone()
        return json.loads(row[0]) if row else None

    def source_ids(self):
        return [r[0] for r in self._execute('SELECT source_id FROM r2_sources ORDER BY source_id')]

    def chunk_ids(self, source_id):
        return [r[0] for r in self._execute('SELECT record_id FROM memory_records WHERE record_id LIKE ? ORDER BY record_id',
                                           ('business:v2:' + source_id + ':%',))]

    def candidate_ids(self, terms, *, any_term=False):
        if not terms or len(terms)>24 or any(not t.isalnum() for t in terms):
            raise ValueError('invalid_search_terms')
        match = (' OR ' if any_term else ' AND ').join('"'+t+'"' for t in terms)
        return [r[0] for r in self._execute('SELECT r.record_id FROM memory_records_fts JOIN memory_records r '
            'ON r.record_id=memory_records_fts.record_id WHERE memory_records_fts MATCH ? AND r.category=? '
            'ORDER BY bm25(memory_records_fts),r.record_id LIMIT 513', (match,'business_document'))]

    def pending(self):
        return self._execute('SELECT operation_id FROM r2_pending').fetchall()

    def authority(self):
        return self._execute("SELECT value FROM memory_metadata WHERE key='r2_authority'").fetchone()[0]

    def collection_id(self):
        return self._execute("SELECT value FROM memory_metadata WHERE key='r2_collection_id'").fetchone()[0]

    def _renew_restored_identity(self):
        with self._require_connection() as db:
            if self.authority() != 'unbound' or self.pending():
                raise ValueError('restore_not_unbound')
            db.execute("UPDATE memory_metadata SET value=? WHERE key='r2_collection_id'", (uuid4().hex,))

    def set_authority(self, value):
        with self._require_connection() as db:
            db.execute("UPDATE memory_metadata SET value=? WHERE key='r2_authority'", (value,))

    def commit_binding(self, value, operation_id):
        if self._ownership is None:
            raise ActionDeniedError('lease_required')
        self._ownership.require(self.path)
        with self._require_connection() as db:
            db.execute('BEGIN IMMEDIATE')
            if self.pending()!=[(operation_id,)] or self.authority()!='unbound':
                raise ActionDeniedError('collection_not_ready')
            if db.execute("UPDATE memory_metadata SET value=? WHERE key='r2_authority' AND value='unbound'", (value,)).rowcount!=1:
                raise ActionDeniedError('collection_not_ready')

    def begin_operation(self, operation_id):
        with self._require_connection() as db:
            db.execute('BEGIN IMMEDIATE')
            if self.pending():
                raise ValueError('unresolved_mutation')
            db.execute('INSERT INTO r2_pending VALUES (?)', (operation_id,))

    def replace_source(self, source, records, *, expected, operation_id):
        db = self._require_connection()
        prepared = [_prepare_document(r) for r in records]
        with self._lock, db:
            db.execute('BEGIN IMMEDIATE')
            if self.pending() != [(operation_id,)] or self.source(source['source_id']) != expected:
                raise ValueError('stale_or_unresolved')
            old_ids = self.chunk_ids(source['source_id'])
            totals = [self.source(i) for i in self.source_ids() if i != source['source_id']]
            if sum(x['byte_count'] for x in totals if x['active']) + (source['byte_count'] if source['active'] else 0)>262144:
                raise ValueError('collection_limit')
            if self._execute('SELECT count(*) FROM memory_records').fetchone()[0]-len(old_ids)+len(records)>512:
                raise ValueError('chunk_limit')
            for rid in old_ids:
                db.execute('DELETE FROM memory_records_fts WHERE record_id=?',(rid,))
                db.execute('DELETE FROM memory_records WHERE record_id=?',(rid,))
            self._write_prepared(db,prepared)
            db.execute('INSERT INTO r2_sources VALUES (?,?) ON CONFLICT(source_id) DO UPDATE SET source_json=excluded.source_json',
                       (source['source_id'],json.dumps(source,sort_keys=True,ensure_ascii=True)))

    def acknowledge(self, operation_id):
        with self._require_connection() as db:
            if db.execute('DELETE FROM r2_pending WHERE operation_id=?',(operation_id,)).rowcount!=1:
                raise ValueError('missing_pending_operation')

    def logical(self):
        return {'sources':[self.source(i) for i in self.source_ids()], 'records':self.documents(),
                'fts':self._execute('SELECT record_id,content FROM memory_records_fts ORDER BY record_id').fetchall()}

    def snapshot(self, destination):
        destination=canonical(destination)
        if self._ownership is not None:
            self._ownership.require(self.path)
            self._ownership.require(destination)
        with destination.open('xb'):
            pass
        with closing(sqlite3.connect(destination)) as target:
            def progress(status, remaining, total):
                if status in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                    raise sqlite3.OperationalError('backup_busy')
            self._require_connection().backup(target, pages=-1, sleep=0, progress=progress)
            with target:
                target.execute('DELETE FROM r2_pending')
                target.execute("UPDATE memory_metadata SET value='unbound' WHERE key='r2_authority'")
            target.execute('PRAGMA journal_mode=DELETE')
