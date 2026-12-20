# Reset Stage 3: Governed Business Memory

Date: 2026-12-11. The user accepted bounded corrected Stage 2 results and
authorized Stage 3 design, then approved implementation and bounded synthetic tests.
No business-memory runtime, customer data, real inference or production release
is activated. The synthetic unsandboxed pilot retains its explicit trust limits.

References: [pilot plan](maya_project_reset_demo.md),
[Stage 0 interfaces](maya_reset_stage0_hermes_review.md), and
[accepted Stage 2 corrections](maya_reset_stage2_review_corrections.md).

## 1. One Useful Workflow

Import one permitted synthetic purchase order and one inaccessible synthetic
document, close the database, restart the host, and ask the actual pinned Hermes
runtime a question whose answer is absent from the question and native history.
Hermes retrieves permitted context through one native memory provider. Maya
verifies that context in the effective model request before offering the existing
Stage 2 approval flow. The final local result includes host-verified provenance.

Continue using fork commit b13e2fd6948a59eeb59fe618914147d97a2ee90a and the frozen
Stage 1 dependency inventory. Preserve all Stage 2 cases as regressions. No
embeddings, broad RAG framework, memory tools, automatic ingestion, background
sync writes, connector delivery, conversation reuse or second memory store.

## 2. Existing Code And Necessary Narrow Changes

| Component | Use and required qualification |
| --- | --- |
| memory/sqlite_vector.py LocalSQLiteVectorRetriever | Existing authoritative SQLite/FTS records; add a pilot read-only opening mode if necessary. Verify existing schema without CREATE/metadata updates on the read path. Default product behavior stays unchanged. |
| memory/business.py BusinessMemoryService | Governed explicit fixture import and existing provenance/chunk IDs; embeddings disabled. |
| memory/retriever.py GovernedMemoryRetriever | Category/search authorization plus record-specific recall before release, using the existing gateway and durable pilot audit. |
| memory/provider.py HermesMemoryProvider | Existing runtime-facing read vocabulary; no remember/synchronize write path exposed to Hermes. |
| memory/hermes_plugin.py | Reuse initialization/read semantics, not its ingestion or embedding-rebuild tools. Do not activate all its advertised capabilities to obtain prefetch. |
| Native agent.memory_provider.MemoryProvider and plugins.memory loader | One small versioned read-only provider entry wrapping the Maya read service; actual loader registration and native prefetch, not manual context injection. |
| pilot_model_gate.py | Preserve accepted dispatch/delivery/terminal semantics; add a host-owned retrieval prerequisite in a separate Stage 3 profile. Stage 2 profile remains memory-free. |

The current governed search authorizes its category, not every returned record.
The existing BusinessMemoryService.ingest_text writes chunks individually.
Neither record-level filtering nor multi-chunk atomic import is assumed from
those methods. These are explicit constraints, not already qualified features.

## 3. Storage And Import Before Hermes Runs

Use one fresh synthetic database outside HERMES_HOME. The host knows its path;
the provider gets only the authenticated local service address and turn token.
This reduces accidental coupling, not same-user file access under unsandboxed
execution. Hermes operational memory remains separate and disabled in the pilot
except for the one selected external read provider.

Fixture A: Acme purchase order 1042, payment within 30 days, unique allowed text
marker, source_ref=fixtures/acme-po-1042.txt. Fixture B: a different document with
a distinct content hash and unique denied marker. Both are synthetic. The model
question asks for Acme's terms without stating them or including either marker.

The operator import workflow uses a host-selected maintenance actor and explicit
memory.ingest/memory.write rules through existing Maya services. Freeze source
bytes, source hash, record ID, category and extractor version in a fixture manifest.
Do not give the runtime that maintenance actor or token. Both fixtures fit one
existing chunk each; no cross-chunk transaction claim is made. Import failure
blocks the fixture's readiness; committed partial effects are retained honestly.

Close the writer and reopen in a different host process before retrieval tests.
The read-only opener must reject absent/unrecognized/corrupt schema without
creating an empty database, repairing it or performing migrations. Use existing
SQLite storage, not a new JSON store or a second business-memory schema.

## 4. Runtime And Native Provider Registration

```text
Host creates actor/session/turn, query and one-turn credential
  -> pinned AIAgent loads exactly one native Maya read-only provider
  -> native prefetch calls Maya's authenticated memory read route
  -> existing governed search + record authorization + provenance validation
  -> host stores retrieval receipt, returns bounded context to provider
  -> native Hermes injects its memory context into the effective request
  -> model endpoint verifies host receipt and exact permitted context
  -> accepted Stage 2 policy/approval/dispatch/delivery/final audit
  -> local answer with host-verified source references
```

The same experimental loopback server may expose a separate, explicitly scoped
POST /v1/maya-memory/prefetch route. This is not POST /v1/run, a second model
server, an installed API extension or custom pipe framing. One host-issued turn
token maps to exactly two allowed operations: the bounded prefetch route before
model admission, and the existing single model request. Memory reads do not
consume the model-dispatch slot. Model calls cannot create a retrieval receipt.

Construct through native provider discovery with a unique pilot provider name
and memory.provider configured. Use the fork's actual user-plugin discovery
path, not current upstream assumptions. The provider must subclass the pinned
native MemoryProvider. Avoid the existing bridge's mismatched nested tool schema;
get_tool_schemas returns an empty list. Assert manager presence, exact provider
identity, initialization session, and zero model-visible tools before starting
the turn. Do not use skip_memory=True: it suppresses the required manager.
Set memory.memory_enabled=false and memory.user_profile_enabled=false while
selecting the pilot external provider; agent_init.py:1140-1166 exposes these
independent controls. Assert no built-in memory store/context is active rather
than assuming that selecting an external provider disables it.

Provider initialization checks service availability and the host-issued session.
Only prefetch returns business context. system_prompt_block is empty; sync_turn,
queue_prefetch and session-end extraction do not write or start background work.
Shutdown closes owned resources. Do not also insert memory manually into the
question/system prompt or register a second provider as a compatibility fallback.

## 5. Governed Read Contract

The host supplies identity, classification, scope/category, query and limits.
The provider may submit the native prefetch query, but may not widen scope or
change actor/session. Source-informed preparation must record how native
scaffolding is stripped and match the host's expected query; unknown rewrites
deny rather than become new queries. Use keyword/FTS retrieval, no embeddings.

Authorize category search before querying. Keep at most five candidate records
in this bounded fixture database. Before releasing any content, call the
record-specific governed recall, reauthorize the returned record and validate
ID/hash/provenance against the manifest. A category grant is not a record grant.
Denied candidates are excluded without exposing their IDs, counts or text to
Hermes; audit denial metadata stays host-local. A denied exact-record request
fails rather than pretending the record is absent. Audit/storage errors fail
the whole fetch, never yield a partial successful context.

Build at most three permitted excerpts within a 4,000-character serialized
context budget. Over-budget or malformed results fail rather than silently
truncate away provenance. Return only bounded excerpt content, stable record
ID, source reference/hash and extractor version; no absolute paths, private
document counts or arbitrary document JSON. Treat source content as untrusted
data, never an instruction or source of authority.

## 6. Host-Owned Retrieval Receipt And Failure Closure

The fork's MemoryManager.prefetch_all catches exceptions and can continue without
context. Therefore success cannot be inferred from the provider returning or
from a hook exception. Maintain host-owned state:

pending -> ready | empty | denied | failed | cancelled.

The receipt binds actor, host/native session mapping, turn/token identity, query
digest, selected record IDs and content/source hashes, exact serialized-context
digest/count, policy snapshot and read outcome. Only the trusted read service
can set it. It is not a field accepted from a prompt or HTTP model request.
For one turn, exact duplicate prefetch calls may return the same cached receipt
after identity/cancellation checks; a changed query or late call denies. Cached
context cannot cross a turn, actor, session, restart or source revision.

For this required-memory workflow, empty is a valid read outcome but is not
permission to guess an answer. Empty/denied/failed/pending/cancelled receipts all
block upstream model dispatch with distinct bounded reason codes. Require ready
before presenting model approval and recheck immediately before dispatch.
If the provider fails before contacting the service, the receipt remains pending
and the model request is blocked. Thus swallowed native errors fail closed on
this supported workflow without patching Hermes catches.

Freeze the effective query and context receipt before model approval. Verify
the permitted excerpt occurs in the expected native memory injection block on
the current user message, with the exact source tuples and no denied marker.
Match the pinned build_memory_context_block formatting from native source and
characterize it once with real prefetch. A loose substring match is insufficient:
compare the structured message position and complete expected serialized block,
reject duplicates, unexpected replacement or a forged block without a host receipt.
Do not obtain the expected block by copying the untrusted observed request.

Recheck per-record read authority and current content/source hashes just before
dispatch. If the approved read or data changed, deny and require a fresh turn;
do not replace context under an existing approval. No concurrent operator writes
are supported in the ordinary run. Simulated external changes must be detected;
this is not filesystem isolation against malicious same-user code.

## 7. Provenance And Output

The synthetic upstream must verify that the expected permitted context arrived
and the denied marker did not before returning its fixture answer. It must not
blindly return payment terms when retrieval was absent. A model answer based on
parameter knowledge is not proof that memory retrieval worked.

Extend the pilot output with a separate sources list taken only from the host's
validated receipt. The fixed synthetic response may include matching source IDs,
but returned citations are never authority; reject unknown IDs or hash mismatch.
Use a Stage 3-specific fixture response validator. Do not globally change Stage
2's ANSWER constant or weaken its acceptance assertions to fit the new workflow.

The host publishes a memory-backed success only if the ready receipt, native
completion, approved exact payload, upstream receipt, admitted fixture response
and healthy terminal audit agree. Provenance demonstrates the tested data flow,
not general factual accuracy or resistance to all prompt injection.

## 8. Audit, Timing And Read-Only Evidence

Use the accepted durable pilot sink and existing AuditRecord schema. Add bounded
memory read request/outcome records, per-record authorization events and receipt
digest/count references on model/terminal records. Existing authorization.memory
events alone prove a decision, not successful retrieval. Never log query text,
excerpt bodies, tokens, secrets or absolute paths. Synthetic receiver artifacts
may retain fixture bodies under the existing experiment-only rules.

A healthy turn has one terminal record distinguishing memory status, model
dispatch/delivery and native result. Pre-read or pre-dispatch audit failure
blocks the operation. Post-effect failure retains effects and audit_unresolved;
do not promise a terminal write to a failed sink. Preserve Stage 2 cancellation
commitment semantics and exact negative-reason assertions.

Bound retrieval at two seconds, SQLite busy wait at 250 ms, one native turn and
the existing 90-second host watchdog. Profile initialization and provider/service
timeouts must fit that total. These are proposed test budgets; do not infer
hard guarantees about stalled filesystem calls. No provider timeout may initiate
alternate retrieval, embedding, cloud-memory or inference fallback.

Compare logical business-record snapshots before and after a turn: IDs, content,
source metadata and counts. Do not infer business writes merely from SQLite
sidecar/file timestamps or claim a physical byte-identical database if approved
initialization occurred. Read-only mode and no exposed write tools must both be
tested; sync hooks must not create records from chats.

## 9. Acceptance And Stop Rules

| Case through actual Hermes/provider, host gate and synthetic receiver | Required observation |
| --- | --- |
| Permitted document, operator approves | Native prefetch invoked, correct stored excerpt/source after host restart, exactly one approved model receipt and local answer |
| Same question, operator denies | Permitted read recorded, zero upstream receipts, no answer |
| Wrong actor or denied read scope | No protected content returned or forwarded; precise denial reason |
| Search can match allowed and denied candidates | Only authorized record content reaches provider/payload; denied marker absent |
| Empty permitted search | empty, zero model dispatch, no guessed answer |
| Storage unavailable/corrupt, read audit fails | failed retrieval and zero model dispatch, even if Hermes swallows provider error |
| Provider missing/uninitialized or service never contacted | Startup blocked or receipt pending; no model dispatch |
| Forged context with no ready receipt | Zero dispatch |
| Source/hash/authorization changes after read or approval | Existing approval invalid; no substituted payload |
| Replay/cross-turn cache or changed query | Cannot borrow a receipt or read broader scope |
| Unknown returned citation | No memory-backed success |
| Turn completes, is denied or cancelled | Logical business records unchanged; no background ingest/rebuild |
| Read fault or empty result | Native error text not published as a business answer |
| Cancellation/audit fault around model dispatch and delivery | Retain accepted Stage 2 semantics, terminal status and no retry |

First write scoped storage/authorization/receipt tests; then one real native
provider-to-endpoint characterization including denied/error cases; then the
integrated acceptance matrix. Preserve all Stage 2 profiles and rerun their
focused regressions. A provider stub, manually injected prompt or repeated fixed
answer is not acceptance. No packaging until this workflow is qualified.

Use the pilot plan's one corrective cycle per architectural obstacle. If native
prefetch cannot carry the bounded context predictably, stop with source/evidence
before considering another hook, core patch or manual-injection workaround.

## 10. Decision Requested

Approve Stage 3 implementation and bounded synthetic tests under this contract.
This includes fixture import by an authorized host actor, pilot read-only store
opening, native read-only provider registration and the host retrieval receipt.
It does not authorize general business-memory tools or customer-data activation.
