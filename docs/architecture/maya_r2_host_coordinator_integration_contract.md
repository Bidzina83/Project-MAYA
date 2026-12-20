# R2 Host Coordinator Integration Contract

**Proposed for review, design only.** The operator accepted the 109 bounded
central-enforcement tests but the review independently confirmed that a
manufactured exact bind grant and caller-computed digest can bind a restored
collection without an independent approval issuer. The existing lease also
intentionally rejects foreign threads; actual Hermes handler handoff is not
implemented. The operator approved preparing this integrated contract under
the stop rule. Do not implement, ingest real data, build, create a key,
activate, or make API calls without a separate decision. Batch B is not yet
authorized. All nine spent R1 campaigns remain preserved.

## 1. Decision and boundaries

Resolve independent policy-binding approval and collection ownership at the
same host coordinator that will run the future R2 native Hermes turn. Do not
add another standalone memory facade, governance engine or agent loop.
Retain `GovernedMemoryRetriever`, the existing gateway, R2 SQLite store,
`R2BusinessMemory`, the accepted Hermes plugin protocol and the R1 approval,
audit, transport, response and cancellation contracts. Preserve the reviewed
Hermes pin and all R1 runtime/artifact bytes. Original 109 results remain
bounded historical evidence. This contract explicitly amends the earlier
isolated central-boundary test gate by moving actual host approval provenance
and handler handoff into one coordinated integration gate, not waiving them.

Recommended ownership choice: **one memory-owner thread with a bounded
command queue**, not transferring live SQLite handles or collection leases
to individual HTTP handler threads. This replaces the proposed registered
handler sharing in the earlier contract with a narrower registered-command
handoff. The host registers its actual server handler entry points, binds
their messages to the active session/turn, and delegates only immutable
validated commands. Handler threads never own the store. The owner thread
is not another agent runtime; it performs bounded existing memory and
governance operations on behalf of the same Hermes turn. No external
network beyond disposable loopback TLS and dummy fixture credentials in
the proposed implementation gate.

Trusted-runtime limitation is unchanged: OS, host process, local account,
Hermes and dependencies are trusted. This design prevents a supported
request/operation from manufacturing its own authority, not malicious
Python in the same process or same-user modification of local state.
Neither a private function, an opaque object nor a local digest is an
independent security boundary against compromised code.

## 2. Independent operator approval

One host-owned composition root loads the intended collection, a versioned
local administrative policy and the operator identity from reviewed local
configuration. For the bounded offline test, use a frozen synthetic
configuration pinned by the host fixture. Host policy is initialized from
that separately approved source, not request content or backup metadata.
Production provisioning of this configuration is deferred. Pin the exact
configuration digest/version and actor identity to the host session. Missing,
invalid, changed or ambiguous configuration fails closed. No caller-selectable
alternate administrative gateway. Retain one existing policy engine; the
administrative policy and prospective collection rules differ in purpose,
not in their enforcement implementation.

The host's bind command accepts a collection identifier and a proposed
collection policy to review. It does not accept `trusted_gateway`,
`approved_destination`, a precomputed approval digest, arbitrary callbacks,
or an approval Boolean as authority. Remove/retire the current public
caller-supplied binding API; do not leave an older convenience route which
still persists authority. The prospective rules cannot grant `bind_policy`
to themselves. Require the host's exact actor/collection/bind_policy grant
under the reviewed administrative policy; wildcard-only grants are not
sufficient. The host validates the prospective policy schema, rejects
unexpected capabilities or wildcard source/record disclosure rules for
the bounded corpus, and displays the actual requested rights and scope.

Both fresh initialization and restored policy binding use the same explicit
review path. Restore produces an unbound database and inert backup metadata;
no old credential, approval, session or policy authority transfers.

Binding sequence:

1. Owner obtains the collection lease in exclusive maintenance mode. Validate
   destination canonical identity/path, schema, unbound marker, absence of
   pending operations, exact policy bytes/rules, and current administrative
   identity/rights. Compute a collection identity from persistent random ID
   (new on restore) plus canonical destination and data digest. Never reuse
   the source collection's identity for a new restored collection. Version
   the fresh schema explicitly; no migration or relabeling of R1/V1 or prior
   disposable schemas in this gate.
2. Host creates an immutable review object: operation ID, collection ID and
   destination, data/provenance digest, actor, administrative policy digest,
   prospective policy/version/digest, affected source/record permissions,
   nonce and monotonic expiry. Show these meaningful rights to the operator
   on the local console before approval. Use the existing fresh-code review
   pattern with a 30-second window, deny default, no prebuffered approval
   reuse. This is a policy-binding decision, not model-egress approval.
3. Only the owning host console review can issue the single-use in-memory
   decision object. The owner rechecks the exact current scope, policy,
   destination, data and deadline. Deny changed, expired, cancelled, absent,
   reused or foreign decisions. Persist intent and pending operation before
   consuming approval/committing binding. Recheck current authority and
   cancellation immediately before the effect. A denial creates no bound
   marker; do not grant read rights while waiting for approval.
4. Persist the binding and join operation/approval/terminal receipts using
   the existing durable audit. Store only bounded metadata and hashes in
   audit, never raw credentials or source text. On commit uncertainty or
   required audit/readback/report failure retain pending (with known effect
   status), block all normal access after reopen. No automatic replay, pending
   reset or repair. Successful bind verifies current marker and one matching
   completed terminal before acknowledging pending. Policy/source changes
   after bind invalidate old turn proofs; policy changes require a separately
   specified rebind workflow, not covered by this implementation.

For a new turn, the model-egress approval is independently required even
after policy binding. Collection approval only authorizes the specific
collection operation. It cannot grant permission to disclose text, launch
arbitrary tools, or reuse a model approval.

## 3. Owner, handler and cancellation contract

Host main coordinator owns child process, server lifecycle, audit, approval
and cancellation. One dedicated owner thread opens the R2 store and acquires
the existing cross-process `.owner` lock before maintenance or an ask turn.
Use a bounded startup handshake confirming actual schema/policy/lease identity.
The lease binds actual owner thread object, collection ID, canonical path,
actor, policy digest, operation kind, session and turn. No arbitrary
thread registration or caller-controlled transfer. The owner serializes
memory operations; store connection and mutable proof never leave it.

During a turn, the authenticated existing loopback handlers may enqueue only
fixed commands: `prefetch(question, session, turn)`, `verify_proof(proof_id,
session, turn)` and a redacted status request. Register the handler dispatch
function at server construction; bind authentication to the ephemeral token,
session, turn, route and bounded request bytes. Reject wrong/expired/foreign
tokens, duplicate/different questions, late requests and maintenance commands
before queue or store access. No generic callable, SQL, raw file path, arbitrary
record lookup or mutable service/store object can be enqueued. The owner
returns only a validated projected context or a bounded fixed status; proof
ID is opaque to Hermes and held by the host. Governed direct facade calls
from foreign threads remain denied. Context and proof are immutable per turn;
normal repeat of the exact authorized prefetch can return the same verified
receipt, never a fresh write or another inference authority.

Queue capacity one outstanding memory command, command wait deadline two
seconds or remaining turn deadline, whichever is shorter; no automatic
retry. Use bounded result futures and monotonic clock. Owner checks cancel
and deadline before entering storage, before publishing its result and on
proof revalidation. A timed-out request cannot publish context later. The
host owns cancellation independently of the memory queue; no cancellation
command needs to acquire the collection lock or wait for a blocked handler.
If a memory operation cannot be joined within its deadline, fail closed,
stop the native child and close the loopback listener, retain lock ownership
until the owner actually exits, and classify cleanup unresolved if necessary.
Never release ownership while the worker can still access the collection.
The host watchdog bounds the owned child to 90 seconds. Memory lock, gate
state lock and server shutdown must not have a cyclic dependency: handlers
never wait on the owner while holding a lock required by the owner, and the
owner never waits for a handler that is waiting for its result. Explicitly
test actual callback order; don't assume R1 single-thread behavior transfers.

## 4. Native offline turn integration

Use the real pinned Hermes child and existing `PilotMemoryProvider` native
lifecycle, with a new scoped R2 host profile. Reuse the existing logical model
mapping, host system projection, tokenizer/operational envelope, immutable
wire binding, durable attempt reservation, before-send approval expiry and
cancellation checks, TLS deadlines, strict response validation and committed
effect reporting. Do not expand the R1 fixture allowlist or enable any live
transport. R2 requires a distinct dummy-only offline campaign/credential
binding and explicit injected IPv4-loopback receiver; external DNS/socket
paths must be prohibited by the test harness. No real provider capability
or new production entry point is authorized.

The owner retrieves using the accepted question-derived AND/OR ranking and
per-record authorization. Bind exact question, actor, session, turn, ordered
active source revisions/chunk hashes, policy digest and context bytes.
Verify proof before model review, after reservation immediately before send,
and at delivery; each check delegates to the same owner. No host paths,
denied candidates, private metadata, expected answer rubrics or entire
source catalog are emitted. No tools, auxiliary inference, fallback,
automatic retry or memory writes by a turn. A ready response is not a valid
answer until schema and citation checks and final native content match.
Empty/denied/failed/insufficient states remain distinct; no false abstention
success. Semantic review is later R2 value work, not a fixture answer claim.

At completion, close/stop native child and listener, stop admission, cancel
or drain queued commands, join owner and close store, then release the lease.
Record matching terminal/dispatch/delivery and cleanup evidence; report
committed effects even if terminal audit/report fails. No history or
operation proof is returned as authority in a new turn/restart.

## 5. Fixed integrated offline gate

Freeze exact cases, source/test hashes, and count/expected outcomes before
execution. Run one integrated sequence, not unrelated launcher iterations.
Synthetic inputs and dummy loopback only. Preserve the earlier 109 results
and review findings. Two bounded groups within the same authorized gate:
first host authority/owner integration, then native turns only on pass.

| ID | Required observation |
| --- | --- |
| H01 | New/unbound/restored collection, no host config or malformed config: zero normal content reads; exact pin/actor scope enforced |
| H02 | Original manufactured separate exact gateway + computed digest path refused; obsolete API absent/refuses; prospective self-grant and wildcard-only admin grant denied |
| H03 | Actual local console shows destination, actor, data and policy rights before fresh code; approval binds once; denial, timeout, stale/queued input and modified scope all zero binding writes |
| H04 | Explicit approved bind commits exactly once; matching durable intent, decision, pending/terminal, receipt; restart validates same policy, moved path/missing marker/new actor/changed rules refused |
| H05 | Bind pre-effect audit/intent and post-effect commit/readback/terminal/report faults, reopen: no false rollback/success or authority while unresolved |
| H06 | Actual registered handler enqueues bounded immutable command with correct identity; owner executes on its thread; foreign facade/thread/token/turn/late/duplicate-changed command and maintenance during turn refused before content/write |
| H07 | Queue full, owner stall, cancellation during request and deadline: no late context/dispatch, no deadlock, no early lock release, bounded cleanup or explicit unresolved |
| H08 | Native Hermes positive payment and separately phrased question use actual question retrieval, correct admitted source, one approved byte-exact loopback send and one native delivery; no tools/writes |
| H09 | Native multi-source/multichunk context, denied-candidate crowding and source-proof loss before send/delivery; per-record lookup counts and correct provenance/zero unauthorized effects |
| H10 | Native deny, no-input expiry, stale approval, changed wire, missing/denied/failed/insufficient memory and pre-effect audit/ledger/dummy credential faults: zero fixture sends |
| H11 | Native malformed/unsafe response, bad citation, embedded instruction/canary/credential/provider-ID/tool-call faults: no unsafe delivery or publication; one send where applicable |
| H12 | Native cancellation before/after send, TLS delay/disconnect, report and terminal audit failure: exact fixture counts, committed/uncertain facts, resource closure |
| H13 | Independent host restart and backup/restore through host-owned flow, fresh bind and fresh turn approval; logical source/index equality, no implicit write/authority reuse |
| H14 | Reconcile every C01-C14 clause against retained tests and added host probes, repeat 42 Batch A and 49 existing regressions, validate context, verify all nine spent R1 roots/eight debit pins unchanged |

Count actual content reads, attempted writes, receiver sends/bytes, reservations,
matching audit events, native completion, child exits, listener closure,
owner termination and lock-release ordering. Require no skipped mandatory
cases; record test fixtures separately from paid evidence. H14 includes the
missing-marker/moved-path cases, joined bind terminal/fault evidence and
registered handler handoff missing from the prior 109-test review. Do not
substitute a direct helper test for the actual console or native callback.

## 6. Stop or advance decision

Recommend approval of this integrated source and bounded synthetic offline
gate only. If H01-H07 fail, stop before native turns. If any native or
regression gate fails, retain evidence and stop for a scope/architecture
decision; no automatic diagnostic patch/retry. A successful gate allows
source/evidence review, not packaging, real document admission or calls.
If the single-owner handoff proves incompatible with the existing native
runtime, deliberately consider a smaller local-only memory lifecycle product
or another reviewed owner model; do not silently weaken the approval or
collection boundary. R2 real-data utility, clean Windows qualification and
commercial readiness remain separate decisions.
