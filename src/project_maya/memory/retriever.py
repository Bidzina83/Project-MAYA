"""Stable adapter over Project MAYA's canonical retrieval contract."""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from ..audit import AuditRecord, AuditSink, NullAuditSink
from ..governance import (
    ActionAuthorizationGateway,
    ActionDeniedError,
    ActionRequest,
)


@runtime_checkable
class Retriever(Protocol):
    def upsert(self, doc: dict[str, Any]) -> None: ...

    def bulk_upsert(self, docs: list[dict[str, Any]]) -> None: ...

    def get(self, id: str) -> dict[str, Any] | None: ...

    def query_vector(
        self,
        vector: list[float],
        top_k: int = 10,
        metric: str = "cosine",
    ) -> list[dict[str, Any]]: ...

    def search(
        self,
        query: str,
        category: str | None = None,
        limit: int = 10,
    ) -> list[dict[str, Any]]: ...

    def probe(
        self, entity: str, category: str | None = None, limit: int = 10
    ) -> list[dict[str, Any]]: ...

    def related(
        self, entity: str, category: str | None = None, limit: int = 10
    ) -> list[dict[str, Any]]: ...

    def reason(
        self,
        entities: list[str],
        category: str | None = None,
        limit: int = 10,
    ) -> list[dict[str, Any]]: ...

    def contradict(
        self,
        category: str | None = None,
        threshold: float = 0.3,
        limit: int = 10,
    ) -> list[dict[str, Any]]: ...

    def stats(self) -> dict[str, Any]: ...


class MemoryRetriever:
    """Small public vocabulary backed by the existing Retriever contract."""

    def __init__(self, retriever: Retriever) -> None:
        if not isinstance(retriever, Retriever):
            raise TypeError("retriever does not implement the Retriever contract")
        self._retriever = retriever

    def remember(self, document: dict[str, Any]) -> None:
        identifiers = ("id", "chunk_id", "embedding_id")
        if not any(document.get(key) for key in identifiers):
            raise ValueError("document requires id, chunk_id, or embedding_id")
        self._retriever.upsert(document)

    def recall(self, memory_id: str) -> dict[str, Any] | None:
        return self._retriever.get(memory_id)

    def search(
        self,
        query: str,
        *,
        category: str | None = None,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        if limit < 1:
            raise ValueError("limit must be positive")
        return self._retriever.search(query, category=category, limit=limit)

    def search_hybrid(
        self,
        query: str,
        *,
        query_vector: list[float] | None = None,
        category: str | None = None,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        method = getattr(self._retriever, "search_hybrid", None)
        if callable(method):
            return method(
                query,
                query_vector=query_vector,
                category=category,
                limit=limit,
            )
        return self.search(query, category=category, limit=limit)


class GovernedMemoryRetriever:
    """Governed public memory facade for assembled Maya products."""

    def __init__(
        self,
        memory: MemoryRetriever,
        gateway: ActionAuthorizationGateway,
        *,
        actor_id: str,
        audit_sink: AuditSink | None = None,
    ) -> None:
        if not isinstance(gateway, ActionAuthorizationGateway):
            raise TypeError("gateway does not implement ActionAuthorizationGateway")
        if audit_sink is not None and not isinstance(audit_sink, AuditSink):
            raise TypeError("audit_sink does not implement the AuditSink contract")
        self._memory = memory
        self._gateway = gateway
        self._actor_id = actor_id
        self._audit_sink = audit_sink or NullAuditSink()

    def remember(self, document: dict[str, Any]) -> None:
        memory_id = _memory_id(document)
        if self._r2_backend() is not None:
            self._check_collection('remember')
            raise ActionDeniedError('r2_generic_write_disabled')
        self._authorize(
            capability="memory.write",
            target=memory_id,
            operation="remember",
            metadata={"memory_id": memory_id},
        )
        self._memory.remember(document)

    def recall(self, memory_id: str) -> dict[str, Any] | None:
        self._authorize(
            capability="memory.read",
            target=memory_id,
            operation="recall",
            metadata={"memory_id": memory_id},
        )
        record = self._memory.recall(memory_id)
        backend = self._r2_backend()
        return backend.validate_admitted(self, record) if backend is not None else record

    def search(
        self,
        query: str,
        *,
        category: str | None = None,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        backend = self._r2_backend()
        if backend is not None:
            self._check_collection('search')
            return backend.governed_search(self, query, category, limit)
        self._authorize(
            capability="memory.read",
            target=category or "*",
            operation="search",
            metadata={"category": category or "*"},
        )
        return self._memory.search(query, category=category, limit=limit)

    def search_hybrid(
        self,
        query: str,
        *,
        query_vector: list[float] | None = None,
        category: str | None = None,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        if self._r2_backend() is not None:
            self._check_collection('hybrid_search')
            if query_vector is not None:
                raise ActionDeniedError('r2_vectors_disabled')
            return self.search(query, category=category, limit=limit)
        self._authorize(
            capability="memory.read",
            target=category or "*",
            operation="hybrid_search",
            metadata={"category": category or "*"},
        )
        return self._memory.search_hybrid(
            query,
            query_vector=query_vector,
            category=category,
            limit=limit,
        )

    def authorize_ingest(self, source_ref: str) -> None:
        self._authorize(
            capability="memory.ingest",
            target=source_ref,
            operation="read_and_ingest",
            metadata={"source_ref": source_ref},
        )

    def authorize_source_operation(self, source_ref: str, operation: str) -> None:
        self._authorize(capability="memory.ingest" if operation in {"import", "refresh"} else "memory.write",
                        target=source_ref, operation=operation, metadata={"source_ref": source_ref})

    def authorize_record_write(self, memory_id: str, operation: str) -> None:
        self._authorize(capability="memory.write", target=memory_id, operation=operation,
                        metadata={"memory_id": memory_id})

    def authorize_candidate_search(self) -> None:
        self._authorize(capability="memory.read", target="business_document", operation="search",
                        metadata={"category": "business_document"})

    def authorize_embedding_rebuild(self, memory_ids: list[str]) -> None:
        if self._r2_backend() is not None:
            self._check_collection('rebuild_embedding')
            raise ActionDeniedError('r2_embeddings_disabled')
        for memory_id in memory_ids:
            self._authorize(
                capability="memory.write",
                target=memory_id,
                operation="rebuild_embedding",
                metadata={"memory_id": memory_id},
            )

    def _authorize(
        self,
        *,
        capability: str,
        target: str,
        operation: str,
        metadata: dict[str, str],
    ) -> None:
        self._check_collection(operation)
        self._authorize_policy(capability=capability,target=target,operation=operation,metadata=metadata)

    def _r2_backend(self):
        backend = self._memory._retriever
        return backend if getattr(backend, 'requires_collection_binding', False) else None

    def _check_collection(self, operation):
        backend = self._r2_backend()
        if backend is not None:
            backend.check_governed(self, operation)

    def _authorize_policy(self, *, capability, target, operation, metadata):
        action = ActionRequest(
            actor_id=self._actor_id,
            capability=capability,
            target=target,
            operation=operation,
            data_classification="internal",
            metadata=metadata,
        )
        result = self._gateway.authorize(action)
        if result.audit_required:
            self._audit_sink.write(
                AuditRecord(
                    event_type="authorization.memory",
                    decision=result.decision.value,
                    reason_code=result.reason_code,
                    actor_id=action.actor_id,
                    capability=action.capability,
                    target=action.target,
                    operation=action.operation,
                    data_classification=action.data_classification,
                    idempotency_key=action.idempotency_key,
                    metadata=action.metadata,
                )
            )
        if not result.allowed:
            raise ActionDeniedError(result.reason_code)


def _memory_id(document: dict[str, Any]) -> str:
    for key in ("id", "chunk_id", "embedding_id"):
        value = document.get(key)
        if value:
            return str(value)
    return "*"
