# Stage 3 Governed Business-Memory Pilot: Implementation And Evidence

Date: 2026-12-11. User approved Stage 3 design, implementation and bounded
synthetic tests. This report is not Stage 3 result acceptance or production
activation. Stage 2 acceptance and all prior evidence remain intact.

The user subsequently accepted these bounded results and authorized the legacy
inspection repair and Stage 4 preparation. The original three baseline failures
below are historical evidence; their repaired current results are in the
[Stage 4 preparation record](maya_reset_stage4_preparation.md).

## Implemented Path

- Existing LocalSQLiteVectorRetriever now has an opt-in read_only mode using a
  read-only SQLite URI, query_only and a 250 ms busy timeout. It verifies the
  existing schema and quick_check without creating a database or updating schema.
  Default writable product behavior is unchanged.
- pilot_business_memory.py imports two one-chunk synthetic documents through
  existing BusinessMemoryService and governed maintenance reads/writes. The
  seeder runs in a separate process and closes its writer before the host opens
  copies of that persisted database for each case. No new business-memory store.
- The same module wraps existing HermesMemoryProvider, GovernedMemoryRetriever
  and MemoryRetriever. Category search precedes per-record governed recall;
  denied candidates are excluded and permitted content/provenance is compared
  with the fixture manifest. Missing, empty, denied and failed receipts cannot
  authorize inference. Rechecks also run before dispatch commitment.
- pilot_memory_provider.py subclasses the pinned native MemoryProvider. A tiny
  generated profile entry is discovered by Hermes's actual user plugin loader.
  It retrieves context over authenticated loopback HTTP; no manual prompt
  injection. Its memory tools list is empty. Built-in memory/profile context is
  disabled independently of external-provider loading.
- The experimental gate adds a scoped memory-prefetch route and no-op base
  prerequisite seam. Stage 2's normal profile remains memory-free. The Stage 3
  subclass requires the host-owned receipt and exact native memory block before
  model approval and at the dispatch boundary. It uses accepted Stage 2 audit,
  cancellation, retry, delivery commitment and terminal-outcome handling.
- Host sources are derived from validated records, not model-supplied citation
  authority. The actual fixture source_ref is acme-po-1042.txt, relative to the
  synthetic documents root; no absolute path is exposed to the provider.

## Freeze And Real-Process Cases

Harness: scripts/accept_maya_reset_stage3.py.
Evidence: .codex-build/reset-stage3-20261211/ including freeze.json, results.json,
import manifest/audit/base database and per-case native/audit/database artifacts.

The harness checks original Hermes source hashes and Stage 1 installed dependency
inventory before execution. Runtime remains the user's fork commit
b13e2fd6948a59eeb59fe618914147d97a2ee90a, with no runtime changes or dependency
installation. New Maya/provider/SQLite/harness sources are hashed separately.

Every case asserted real native discovery/initialization, exactly one provider
prefetch invocation, zero model tools, disabled built-in memory, SDK retries zero,
application attempt budget one, natural child exit, exact failure/success reason,
one healthy terminal record and independent receiver evidence. The receiver
validates permitted context before returning an answer; it does not blindly
return the answer to a request without that context. The question itself does
not contain the payment terms.

| Actual native case | Host read attempts | Upstream receipts | Exact outcome reason |
| --- | --- | --- | --- |
| Approve permitted memory | 1 | 1 | completed |
| Operator denies model request | 1 | 0 | operator_denied |
| Read scope denied | 1 | 0 | memory_denied |
| Permitted search empty | 1 | 0 | memory_empty |
| Read store closed/unavailable | 1 | 0 | memory_failed |
| Provider fails before contacting Maya | 0 | 0 | memory_pending |
| Source changes after retrieval | 1 | 0 | memory_changed |
| Fixture returns unknown citation | 1 | 1 | response_invalid |

All eight passed on the first native Stage 3 run. The source-change case
intentionally mutates one fixture using a controlled host writer; every other
case leaves logical business records unchanged. Independent post-run inspection
compared each actual SQLite record set to the seeded database, verified source
hashes and native module paths, checked terminal reasons, and confirmed the
denied marker was absent from native result artifacts. The approved result has
one permitted source reference/hash and the expected payment-terms answer.

Freeze SHA256:
`2040a123c67b5c41f5613fd451672310002eacee9c78781ab26aa28300ae3897`.
Results SHA256:
`41fc278f67885929dc717a9cea6aed3d01979a9f5e42897d540ba7305fbfc286`.

## Focused Tests And Baseline Failures

58 tests passed: 16 new memory-focused cases and all 42 prior Stage 2/public
Agent API regressions. They cover read-only writes, absent/corrupt/unknown schema,
exact context, scope/query/session binding, pending/empty/denied/failed closure,
source mutation, memory-audit failure, wrong-token/late reads, cross-turn cache
refusal, provenance and logical no-write evidence. One pytest cache_dir warning
remains with the cache plugin disabled; no skips in this focused run.

A broader legacy selection (test_phase1_sqlite_vector_memory.py plus
test_memory_interface.py) returned 11 passes and three failures. All three
also reproduced in a separate test process with the committed SQLite module
substituted in memory, without changing repository files. Two fail in the
unchanged inspect_local_vector_store read-only URI path (unable to open database
file); the third is the associated doctor health assertion. This comparison is
not a clean-install test or a full independent historical checkout qualification.

Those legacy failures are retained, not skipped, fixed opportunistically or
reported green. The new read-only opening path passed its tests and actual
native retrieval, but the installed health/inspection path remains unqualified.

## Limits And Next Gate

This demonstrates one useful synthetic business-memory workflow, not general
retrieval quality, citation semantics, prompt-injection resistance or bypass
prevention. The unknown-citation test uses fixed fixture-response validation;
there is no general citation parser or factuality engine.

Read-audit faults, missing/corrupt schema, replay/binding errors and some stale
receipt cases were focused tests, not additional real-agent cases. The native
storage-failure case closes an already-open read store; it is not power-loss
recovery. Automatic learning, embeddings, multi-chunk atomic ingestion, tools,
customer data, arbitrary concurrency, cooperative native cancellation and
installed artifact qualification remain out of scope. The fixed query is bound
by equality to the host constant; a separate query-digest field is not yet
persisted in the audit, whose receipt binding uses turn/session/context digest.

Next is consolidated Stage 3 source/evidence review and a bounded acceptance
decision. No Stage 4 package or production activation follows automatically.
