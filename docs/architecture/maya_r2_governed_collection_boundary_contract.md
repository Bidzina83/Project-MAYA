# R2: Central Governed Collection Boundary

**Proposed for review.** The operator accepted the 42 bounded corrected Batch A
tests, but a separate synthetic review probe demonstrated that an unbound
restored collection denied `R2BusinessMemory.retrieve` while
`service.governed.recall` returned its content. The operator approved the
central-enforcement direction and requested this contract only. This is an
explicit architectural decision under the stop rule, not permission for
another implementation iteration. No real data, build, key, activation or
provider call is authorized. Batch B remains blocked.

## Ownership and scope

Retain the existing `GovernedMemoryRetriever`, `MemoryRetriever`,
`PolicyAuthorizationGateway`, `R2Store`, native Hermes memory provider and
SQLite business database. No new independent gateway, public memory facade,
database, agent loop or Hermes patch. Product Specification V3 remains
authoritative: one trusted local runtime, no OS containment, same-user code
may bypass the supported path, and the local audit is not tamper-proof.

The canonical governed retriever is the mandatory application authority
boundary for R2 reads and writes. Raw storage (`R2Store`, SQLite connections,
and ungoverned `MemoryRetriever`) is host-internal, not a permitted alternate
application route. No raw store, catalog, unrestricted record enumeration,
or maintenance handle is passed to Hermes or an application caller. This
contract does not pretend to prevent arbitrary same-user Python or SQL access.

`R2BusinessMemory` remains the maintenance/retrieval coordinator; it owns
operation orchestration but must not be the sole enforcement point. All
R2 service reads, including future Batch B, pass through the same governed
boundary. No special bypass for the old Hermes-facing `prefetch` or `recall`.

## Mandatory R2 binding

Extend the existing adapter contract narrowly so the governed retriever can
identify a versioned R2 backend and enforce its collection readiness. Use a
backend-declared, non-optional requirement, not a constructor callback which
callers may omit. The canonical `MemoryRetriever(R2Store(...))` adapter
preserves backend identity. Missing binding or incompatible metadata prevents
operation; legacy V1 backends retain their tested behavior. No silently
defaulting an R2 backend to legacy mode. The R2 authority check is host-owned,
not derived from a prompt, document, model response, or caller-selected flag.

For each consequential normal operation, the central boundary checks:

1. Identified R2 collection, canonical path and supported schema. Require
   the current host-owned collection lease, active actor and approved policy
   context; no stale, foreign, or caller-forged lease. Raw mutable store state
   or a policy supplied to a constructor does not constitute authority.
2. Persistent authority marker: fresh local collections require their explicit
   initialization policy; restored collections start `unbound`. The bound
   restore marker joins destination identity/path, actor, policy version and
   canonical digest of reviewed policy rules. Recompute from the current
   policy, not an old cached Boolean. Missing/malformed/mismatched markers
   fail closed. A restored backup never automatically inherits authority.
3. No unresolved operation (`r2_pending`) and no incompatible active operation.
   Recheck on use, not only when opening the store. A durable pending receipt
   is not authorization to resume, replay or read via another method.
4. Existing gateway permits the specific category/source/record operation;
   required authorization audit succeeds before content lookup or mutation.
   R2 must not use the default null audit sink. A required audit error is
   a failed operation, not a denial or empty result.

The collection lease belongs to one host coordinator and one operation/turn,
is bound to the store and actor, and is invalid after release. Allow only
the host's explicitly registered turn-handler threads to use the same lease
under serialized access. Do not treat arbitrary thread identity or the
current R2 service `_owned` flag as a transferable capability. Batch A tests
must cover a second facade, foreign thread/lease and restart. Batch B must
qualify the actual callback handoff across the host/loopback boundary later.
No lock acquisition per chunk that conflicts with a complete-turn owner.

## Supported operations

| Operation | Required behavior at the common boundary |
| --- | --- |
| `recall(id)` | Collection readiness, exact record authorization and source/chunk proof before returning content; no content lookup when denied |
| `search`, `search_hybrid`, Hermes `prefetch` | Same readiness; R2 uses bounded question-derived ID-only candidate ranking, per-record admission and proof; never call V1 raw content search for R2; reject unsupported vector inputs |
| candidate search | Same readiness and category authorization; candidate IDs remain host-only, denied IDs do not consume the admitted limit |
| `remember`, synchronize/write hooks, embedding rebuild | Deny generic R2 writes through these paths, even with a broad allow rule; source transactions alone are supported |
| import, refresh, removal, record write/delete authorization | Same readiness and explicit operation-specific policy; all affected records authorized before intent/commit |
| backup/restore | Same readiness, explicit maintenance authorization, strict manifest and publication contract preserved |
| health/verification | Redacted status/counts only on application interfaces; full content verification is host-internal maintenance, no content result exposed |

Canonical facade search must either route to the same approved R2 candidate
and per-record proof path or refuse an unsupported mode; it must never
return raw R2 contents based on category permission alone. Prefer using one
existing retrieval path rather than implementing a second lexical ranker.
Preserve the current AND then OR rule, context bounds, deterministic ordering
and denied/empty/failed/insufficient distinctions. When returning selected
records to the R2 coordinator, keep the same question/session/turn proof and
revalidate before approval, send and delivery in Batch B. No semantic quality
claim from this boundary correction alone.

## Explicit maintenance exceptions (not normal reads)

Unbound initialization/restore verification must be possible without giving
the destination normal read authority. Separate named, host-internal paths:

- **Restore validation**: already authorized restore operation, exclusive
  source ownership and new destination, strict bounded manifest, hash check,
  catalog/chunk/FTS logical verification on the staging snapshot. The result
  is a pass/fail receipt and digest, not document contents returned to a
  caller. Keep destination `unbound`, no active approval/session/key.
- **Bind restored policy**: explicit host/operator decision identifying the
  exact destination and reviewed prospective actor/rules/version. A separate
  operation-specific authorization under the current host's trusted policy
  permits binding; the prospective policy must not authorize its own
  installation. Use the existing gateway for that action, not a duplicate
  policy engine. A wildcard `memory.write` permission alone is insufficient
  for this exceptional operation; require an exact `collection/bind_policy`
  grant for the actor and destination-bound approval. The host owns the
  approval input; do not accept a user/model-supplied digest as proof.
  Re-read the persisted binding and join its terminal audit; if interrupted,
  keep pending and deny normal access after reopen. No implicit rebind or
  reactivation from backup metadata. Fresh local initialization must similarly
  establish an explicit trusted policy without inheriting restore authority.
- **Reconciliation**: unresolved operations permit only separately authorized,
  bounded read-only inspection of operation evidence, not ordinary retrieval
  or another mutation. No recovery UI, automatic acknowledgement, retry,
  destructive cleanup or pending-row reset in this correction.

Preserve the 42-test correction behavior for strict manifests, staging
publication, pending operation receipts, audit/report failure and uncertain
mutation readback. The operation owner may internally verify its just-written
state and durably complete its own terminal record while its own pending ID
exists; this is never a generic read exemption. Pending state must not be
cleared in order to perform verification. Do not expose full source text via
`verify_collection` or a maintenance status/report interface. Keep all nine
spent R1 campaigns untouched and verify their existing pins afterward.

## Fixed offline acceptance matrix

Use disposable synthetic R2 stores and existing SQLite/host components only.
Freeze case inventory before executing; no native Hermes turn, package, real
documents or provider transport in this correction.

| ID | Test and required result |
| --- | --- |
| C01 | Reproduce original independent probe: R2 retrieve and direct canonical governed recall on unbound restored store deny, zero content reads |
| C02 | Construct another facade directly over `MemoryRetriever(R2Store)` without R2 readiness binding: deny recall/search/hybrid/write before storage |
| C03 | Same restored data via existing `HermesMemoryProvider.prefetch`/`recall`: deny; synchronize/remember cannot write |
| C04 | Wrong/absent/malformed marker, wrong actor/rules/version/path, changed policy after bind and reopened unbound store: deny all normal paths |
| C05 | Missing, released, foreign or wrong-thread lease and second facade during maintenance: deny before content read or write |
| C06 | Unresolved pending operation before and after reopen: deny recall/search/hybrid/candidate search/import/refresh/remove/backup/restore and ordinary binding; no marker clearing |
| C07 | Unbound restore inspection returns only authorized redacted digest/status; normal application health/verification does not return records |
| C08 | Denied bind, prospective self-grant, wildcard-only grant, mismatched destination or policy approval: no bound marker and no readable content |
| C09 | Valid explicit host-authorized policy bind: one durable terminal; authorized recall/search works, denied record never fetched; reopen requires same reviewed binding |
| C10 | Bind intent/commit/readback/terminal/report fault: deny or retain committed/uncertain facts and durable pending; no normal reads while unresolved |
| C11 | R2 search and hybrid facade on bound collection avoid raw content search, denied candidates do not crowd, deterministic order/three-excerpt limits and proof retained |
| C12 | Generic write hooks and embeddings denied on bound collection; governed source-level import/refresh/remove still work atomically |
| C13 | Required audit failure in central readiness, recall or candidate authorization: no content/false successful status; preserve existing mutation/report fault semantics |
| C14 | Repeat original 42 bounded Batch A cases (adapt only to explicit lease/bind contracts), existing memory/context regressions, read-only V1 refusal, R1 historical debit pins and preservation |

Assert actual backend lookup/mutation counts using instrumented fixtures rather
than checking only error labels. Test both normal service and independently
assembled canonical facade. No mutation of historical stores. Preserve
retained first pass and its failed review; do not redefine the original
criteria. Record exact code/test hashes and results separately. Document
the supported-path limitation and distinguish structural controls from a
true security boundary against compromised same-user code.

## Decision

Recommend approval of one focused central-boundary implementation and the
fixed offline matrix only. If any required C01-C14 control still fails,
stop and report the loop explicitly for a new scope/architecture decision;
do not automatically patch/retest. Successful source results require review
before Batch B. No document selection/ingestion, package creation, key setup,
activation, external network or API call follows from this design.

## Source execution and evidence

The operator approved this focused implementation. The canonical governed
retriever now detects the R2 backend and invokes its mandatory collection
check before normal operations. The R2 coordinator owns the store lease;
directly constructed facades and foreign threads cannot reuse it. R2 search
and hybrid search use the same ID-only admission path, recall revalidates
provenance, generic writes are refused, and public collection verification
returns a digest/count/status rather than contents. Both fresh and restored
stores start unbound. An explicit bind operation requires a separate gateway
with an exact actor/collection/bind_policy rule and matching destination and
prospective binding digest; pending state survives faulted operations.

The once-run source suite executed tests covering C01-C13 (18 new parameterized
cases), the 42 adapted Batch A cases, and 49 existing regressions. All 109
tests and six subtests passed, zero failures/skips. C14 read-only checks
verified the nine spent R1 roots, eight reservations, pinned debit evidence
and no active approvals/credentials. Context validator passed. JUnit report:
`.codex-build/r2-central-boundary-1.xml`.

| File | SHA-256 |
| --- | --- |
| memory/retriever.py | `f3d58d4a5bc850d2b6665919ee2bb7a1afa266ae48c489cb061292b8f303821f` |
| memory/r2_store.py | `a2bca89ea565e06c92bba81ab570b7ba825b4234a12b371a11e45decba5921eb` |
| memory/r2_business.py | `0bcd74ec8dad5d70757ad3e08ca12b867c79493591c0de0276159e7372075a31` |
| tests/test_r2_batch_a.py | `3ca465e14c42e256461a5d93e4dcca50853e2ff0e3dab697ea24f29c5881b7a3` |
| tests/test_r2_collection_boundary.py | `14cef4f9ef682b9b5b27dcb18325645f93e0281c72f9b584e6ff2f1697ca961d` |
| JUnit XML | `f635b17ec9463aa478a1a305e5e953bd8baf24877b2edeb43365baa04314f909` |

Coverage limitation: the current binding API receives a separate gateway and
approval inputs from the trusted host caller; a concrete host-owned approval
issuer and non-caller-selectable authority provenance have not been established.
The test rejects prospective gateway reuse, wildcard grant and wrong digest,
but does not prove a separately manufactured exact grant cannot self-authorize.
The lease currently admits only the issuing thread; the explicit registered
handler handoff is not implemented. C04 tests wrong marker/actor/rules/version
but not all missing-marker and moved-path cases. C09/C10 do not yet independently
join every durable bind terminal and reopened fault path. Therefore passing
test cases are bounded evidence, not proof of every C01-C14 acceptance clause.
No automatic further correction; review these limitations under the stop rule
before deciding Batch B. No real data, build, activation, key or API call.

The operator accepted the 109 bounded results and authorized preparation of
the [host-coordinator integration contract](maya_r2_host_coordinator_integration_contract.md).
A subsequent synthetic review confirmed independent grant provenance was
not implemented. The integrated design proposes a single memory owner with
registered command handoff and host-owned operator approval; it requires
separate implementation approval. No isolated correction loop is authorized.
