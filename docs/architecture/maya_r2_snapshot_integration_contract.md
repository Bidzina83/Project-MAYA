# R2 Immutable Context Integration Contract

**Historical revision 2:** the operator subsequently approved a simplified
approach after S-A remained incomplete. See the active design proposal
[revision 3](maya_r2_snapshot_minimal_workflow_contract.md) and its
[acceptance plan v2](maya_r2_snapshot_minimal_acceptance_plan.md). The prior
matrix and failed/partial evidence are retained, not accepted. No further
implementation follows from revision 2.

**Revision 2, frozen for review only.** The operator accepted the bounded P01-P06
characterization and authorized preparation of this design. No source
implementation, data admission, build, key setup, activation or provider call
is authorized. In this document "snapshot path" means the R2 Path B alternative
to the memory-owner command queue; it is not the stronger-isolation Path B in
the original product release plan. Product Specification V3 remains authoritative.

## 1. Evidence and decision

The [native characterization](maya_r2_snapshot_native_characterization.md)
passed eight cases after one discovery-only correction: two real-Hermes
synthetic loopback completions and six zero-dispatch negatives. Hermes accepts
a precomputed text result through its native MemoryProvider, caches it before
the inference loop and inserts it in the model-facing user message. No Hermes
patch, dependency change or separate agent loop is needed. The two earlier
failed experiments remain historical evidence.

The [host correction](maya_r2_host_coordinator_correction_evidence.md) passed
15 bounded tests, not complete H01-H07 acceptance. Its review found residual
pre-open ownership, pre-effect durable audit readback and publication deadline
gaps. Do not resume the old command-queue correction loop. The snapshot
experiment did not qualify continuing authority, real console approval, TLS,
independent host restart, or complete lifecycle failure handling.

Propose one snapshot host profile in the canonical `project_maya` namespace,
reusing `R2Store`, `R2BusinessMemory`, `GovernedMemoryRetriever`,
`PolicyAuthorizationGateway`, native MemoryProvider, accepted R1 transport,
approval, audit and response contracts. Retain existing code and artifacts as
historical inputs; the queue-based R2 path is not selected by this profile.
No new store, gateway, plugin registry, agent loop or Hermes fork is proposed.
This is one initial implementation of a deliberately changed owner model,
not permission for further automatic fixes to the rejected queue design.

## 2. Single-owner host model

```text
Host owner thread: acquire collection lock -> open store -> authorize/retrieve
 -> freeze snapshot -> start native Hermes child with snapshot via stdin
 -> handle exactly one authenticated local model request on same thread
 -> revalidate -> project final wire -> independent operator review
 -> reserve -> revalidate -> one dummy loopback TLS send -> validate response
 -> revalidate -> native delivery -> verify native completion -> local outcome
 -> stop child/listener -> close database -> release lock

Independent watchdog: cancellation signal, child process stop, bounded deadlines
                       (no collection, policy mutation or publication access)
```

Use the host main thread as the collection owner for each command, including
initialize, bind, import, refresh, remove, verify, backup, restore, ask. An ask
starts one native child asynchronously; it does not wait synchronously for
child exit while the child requires a local model response. The owner serves
the existing authenticated model route using a serialized, owner-thread HTTP
server/handler, not ThreadingHTTPServer's database-accessing callbacks. Adapt
the existing server/gate factory via an explicit R2 profile; keep R1 defaults
unchanged. This is local transport handling, not another agent loop.

No active-turn memory endpoint, memory command queue, proof transfer to an
HTTP worker, arbitrary callable queue, second database or shared live SQLite
connection. Return the snapshot through native plugin prefetch inside the child.
The owner performs every proof check directly. The console reader and watchdog
may operate off-thread but receive only immutable review bytes or the owned
process handle and stop signal. They cannot enter storage or authorize effects.

### Ownership and termination

1. Determine canonical destination from pinned startup configuration; reject
   redirects, invalid names and foreign roots. Acquire the existing exclusive
   `.owner` lock **before** opening/creating/inspecting SQLite, including schema
   and integrity checks. Locking is per canonical collection and a separate
   host admission guard admits only one operation/turn per profile.
2. Open SQLite on the owner thread, enforce same-thread connection use in this
   profile, validate current schema, ID, file identity, authority, policy,
   pending state, actor and operation. Bind lease to thread object, canonical
   destination, persistent collection ID, policy digest, session and turn.
   Retain the lock across retrieval, console review, model request, delivery,
   native result verification and terminal reporting. No maintenance operation
   may enter during an ask; do not release the lock to wait for approval.
3. Every supported read/maintenance path, including verification/inspection,
   must enter through the common lease before database access. Directly
   assembled governed facades and foreign threads remain denied. Private low
   level store primitives are trusted internal code, not an OS boundary.
   Fresh schema 3 is retained; no migration, relabeling or changes to historical
   disposable or R1 databases. Use new files only in the experiment.
4. Backup/restore retains the approved sibling staging, manifest, integrity,
   source/index equality and pending semantics. Reserve destination ownership
   before creating/opening staging and before publication; acquire multiple
   locks in canonical order, nonblocking, and reject contention. Hold source
   and target ownership through final readback. Restore assigns a new random
   collection ID and unbound state, with no transferred authorization.
5. Stop admission before cleanup. Close or interrupt active sockets using the
   accepted deadline-aware transport, stop/join the owned child and listener,
   terminate/join console reader and watchdog (or explicitly mark unresolved),
   finalize known effects, close SQLite on owner thread, then release the lock.
   Record order. No lock transfer, no unlock while the connection can access
   data, no forced unlock/retry on close failure. A close fault retains the
   lock/handle and marks host unusable until closure is independently observed
   or the entire owner process terminates. An external supervisor records
   unresolved termination, never asserts clean shutdown from a timeout alone.

### Bounded operation

Retain the 90-second owned-child watchdog, 30-second independent review window,
two-second memory retrieval/proof operation deadline and accepted R1 TLS
deadlines/size limits. Use monotonic absolute deadlines, not activity-renewed
timeouts; apply the shorter remaining turn deadline. Start the child watchdog
before launch; bound startup, stdin delivery, headers, body, review, readback
and socket send. Retrieval/proof checks reject late results even when SQLite
returns after its deadline; use remaining-budget SQLite busy/progress guards.
Cancellation sets an independent event, never waits for the owner or gate lock
to set it. No background memory operation may survive the owner. If a local
operation cannot finish within its bound, report unresolved and stop the
owned child; do not claim arbitrary filesystem I/O is interruptible. A later
cleanup observation is required before declaring the host healthy.

## 3. Configuration, policy binding and durable evidence

The host composition root fixes canonical collection path/ID, local actor,
administrative policy version/hash and allowed profile before accepting any
command. Synthetic provisioning supplies exact independent config bytes and
pin, not values computed from the requesting policy. Production provisioning
remains deferred. Reject missing/changed/malformed/ambiguous config, duplicate
JSON keys, unknown operations and wildcard source/record disclosure. The
prospective policy cannot grant bind authority to itself. Use the existing
gateway's ordered rules and exact administrative actor/collection/bind grant.
Old manufactured-gateway/digest and caller approval Boolean routes remain
retired. The same host review path binds new and restored collections.

Under the exclusive owner lease, validate unbound marker, schema, provenance,
logical data digest and absent pending state. Present actual collection path,
identity, data/provenance digest, actor, policy version/rules and affected
rights on the Windows console. Issue a fresh nonce after presenting that
immutable scope, 30-second expiry, deny by default. Only the host console
issues a current single-use decision; EOF, stale code, cancellation, scope
change and timeout deny. Close or retire the input channel after a decision
or timeout; a blocked reader must not consume the next review. Test actual
console input, not a callback that manufactures approval.

Binding effect sequence (same owner throughout):

1. Recheck current config, actor, path/identity, policy, data, pending state,
   current time and cancellation. Append intent and persist exact pending ID.
2. Append approval consumption record with matching review and binding hashes.
   Independently read durable audit bytes back; verify exactly one matching
   intent and one consumption in order and the exact pending operation on disk.
   An append that returns without writing, duplicate, mismatch or readback
   failure denies before the marker effect. Keep unresolved pending where
   required; never fabricate approval or rollback.
3. Recheck scope and deadline again immediately before effect. Commit the
   bound marker conditionally against the expected pending ID and unbound
   state in one SQLite transaction. Cancellation before commitment prevents
   effect; cancellation afterward preserves known committed/uncertain facts.
4. Independently verify marker and pending, append terminal, persist/read back
   receipt, reconcile exactly one matching intent/decision/terminal with the
   same actor, collection, operation and hashes. Only then acknowledge pending.
   Commit ambiguity or required post-effect audit/readback/report failure
   retains unresolved state; reopen denies normal access, no auto-repair.

Bind audit contains only bounded metadata/hashes, no source body or secret.
Binding authorizes collection policy, not a model request. No automatic
rebind on policy change. Existing mutation/publication pending rules and
pre-effect audit requirements continue to apply to import, refresh, remove,
backup and restore; test intent/readback and report faults on that path too.

## 4. Snapshot and continuing authority

After validated bound collection open, run existing question-derived AND/OR
retrieval, per-record policy checks and provenance validation on the owner.
Do not retrieve the whole catalog for a model request. The host proof is an
immutable canonical byte sequence with version, random snapshot ID, host
session/turn, actor, question bytes/digest, canonical collection identity,
admin/config and policy version/digests, ordered admitted record IDs, source
IDs/revisions/hashes, chunk offsets/hashes, projected context bytes/hash,
issuance/expiry and single-use turn state. The full proof stays host-side.
Only ready context can launch the supported native turn; empty, denied,
failed, insufficient, invalid or unresolved memory returns a distinct local
outcome, no child/model send. Preserve bounded corpus and context size caps.

Use a small native `SnapshotMemoryProvider` in the existing plugin lifecycle.
Deliver a bounded one-use stdin envelope with exact question, session/turn,
projected context, hash, expiry and ephemeral local token as needed; no raw
provider key, policy, database path, denied record or whole catalog. No
persistent snapshot file or environment variable. Plugin registration uses
the actual discovery convention established by P01. It checks initialization,
question, session/turn, size, digest and expiry; returns immutable text once
for the exact native turn. Empty session callback is permitted only within
the already bound initialized session, as observed in the pinned runtime.
All tools, background prefetch and write hooks are disabled/no-op; no
session switch/reuse. Shutdown clears the reference and invalidates the
binding. Host never accepts a child assertion as authorization evidence.

Hermes can catch provider exceptions and continue without context, or sanitize
embedded memory fences. Reject native payload missing, duplicated, altered or
additional context, including unexpected wrapper/fence transformations. Use
the pinned native wrapper format and exact user message; reject reserved
wrapper collisions rather than silently rewriting retrieved source text.
Use only the approved host system projection; reference text is data and not
authority even when the native wrapper calls it authoritative reference data.

The same owner independently re-retrieves/revalidates the proof at these
checkpoints: before model review, after review and durable reservation just
before HTTP send (including the actual pre-send hook), before native response
delivery, and immediately before local answer publication. Check lock/lease,
current config and actor, bound marker, pending, path/identity, current exact
policy, source revisions/chunk provenance, selected order and projected bytes,
snapshot identity and deadline, cancellation. Compare to the frozen proof;
never replace it with new context or reprompt automatically. Any mismatch
before send -> zero sends; after send -> preserve committed attempt, no unsafe
delivery/publication; after delivery -> preserve delivery, suppress local
success where required and record uncertainty. Revalidation remains on owner
thread, not a new queue. Supported maintenance cannot change the collection
while held; deliberately injected out-of-band faults in synthetic tests prove
rechecks, not adversarial same-user tamper resistance.

## 5. Model path, effect boundaries and reporting

Reuse the accepted R1 final-wire approval, pinned model mapping and host
projection/tokenizer, strict response/citation protection, durable reservation,
bounded TLS transport and terminal results. Use a distinct offline-only R2
campaign with dummy credential in disposable memory and explicit IPv4-loopback
TLS receiver with independent receipts. No external DNS/socket routes, real
provider endpoint, production activation, certificate-store change or real
key. Do not reuse spent R1 state. Preserve 4,096-byte/text-token limits and
conservative framing allowance, `provider_prompt_bound_proven=false`.

One authenticated route, one admitted request, one native turn, no retry,
fallback, tools, streaming or auxiliary inference. Reject wrong token/route,
late or repeated requests and oversized/malformed messages before protected
effects; no legacy memory route. Native context validation precedes any
approval. Display complete final wire and fixed destination with fresh code;
model approval is independent from binding and scoped to actor/session/turn,
snapshot/proof digest, exact bytes/model/endpoint and expiry.

Before dispatch, persist intent, exact approval consumption and durable local
reservation; independently read back matching records and reservation. A
spent reservation without send is not a provider charge or reusable budget.
At the actual send boundary, check approval/snapshot expiry, cancellation,
authority, proof and immutable TLS endpoint again. The existing gate records
commitment, actual HTTP attempt and receipt separately; never infer a send
from reservation or erase a send when report fails. Use a single commitment
linearization point for cancellation vs each effect; no lock held waiting on
another owner. After commitment, cancellation cannot recall bytes; report
actual counts, known delivery and uncertainty rather than false rollback.

Validate complete response, identifiers/headers, usage, schema, citations,
canary/credential/marker protection and absence of tools before native
delivery. Verify exact native final content and completed/failed/interrupted
flags before local publication. One matching terminal outcome when healthy;
post-effect audit/report failure retains committed facts and unresolved status.
No publication or further attempt on unresolved authority. Keep raw prompts,
source bodies and secrets out of normal logs; synthetic exact-byte receipts may
be compared in memory and retained only as hash/length/count evidence.

## 6. Fixed proposed acceptance sequence

Freeze source/profile/runtime/dependency hashes, fixture corpus, individual
case list, exact expected effects/reasons/counts before implementation gate
execution. The rows below are control groups, not a promise that one passing
test covers every subcase. Every listed negative is mandatory; retain one
report per subcase and assert counts, timing and ordering, not just labels.
First group S01-S07 replaces the H01-H07 queue-specific mechanics, preserving
their authority/lifecycle objectives. Only after that group passes may native
S08-S13 execute. S14 is the full reconciliation gate.

| ID | Required observations |
| --- | --- |
| S01 | Missing/malformed/changed/foreign config, wrong actor/destination/ID/schema, fresh/restored unbound, missing marker, moved path: no normal content reads; independently pinned startup config |
| S02 | Legacy manufactured exact grant and digest, wildcard-only admin, prospective self-grant/wildcard read, conflicting deny and malformed rights: no binding effect; exact admin grant positive |
| S03 | Actual Windows console meaningful bind scope, approve/deny/30s no-input/stale code, changed config/data/rules, cancellation, decision reuse; zero marker writes for negative cases; no reader from prior review consumes next input |
| S04 | Lock acquired before first open/schema read/create, thread identity, foreign facade/raw supported maintenance refusal, independent process contention during bind and ask; close before unlock on success and fault; restored ID distinct |
| S05 | Intent/pending/decision write and readback missing/duplicate/mismatch/failure; cancel/expiry immediately before commit; commit ambiguity, marker/terminal/receipt/ack faults and reopen: zero unauthorized marker effects, exact known status/unresolved pending, no normal reads while unresolved |
| S06 | Immutable proof construction, question-derived retrieval/read counts, denied candidate, wrong session/turn/question/actor/policy/source revision, changed wrapper/hash/expiry, empty/denied/failed/insufficient; no child or approval for non-ready host state; no live memory endpoint |
| S07 | Owner-thread handler with no queue; wrong token/late/duplicate/oversized request; bounded headers/body/retrieval/review/child watchdog, cancellation before and after each commitment, stalled close/join retains ownership or explicit unresolved; actual release-order trace |
| S08 | Real pinned Hermes payment and paraphrase, exactly one native prefetch and approved byte-exact TLS fixture send/delivery each; actual fresh-code model approval; no memory HTTP/database/tool/write from child |
| S09 | Multi-source/multichunk, denied-candidate crowding, correct ordered provenance and source IDs; proof loss before review, after reservation before send, at delivery and before local publication; exact zero/one sends and no unauthorized effect |
| S10 | Model deny, no-input expiry, stale code, changed wire, foreign or expired child snapshot, missing context, audit intent/decision/ledger/readback/dummy credential failure: zero fixture sends; spent reservation evidence retained where applicable |
| S11 | Malformed/unsafe response, unknown citation, embedded instructions, denied canary/credential/identifier/header/tool-call faults: no unsafe publication; exact sends; preserve R1 constrained abstention and complete-response protection |
| S12 | Cancellation before/after HTTP commitment and delivery, TLS slow header/body/disconnect, terminal/report failure, watchdog stop and cleanup: exact attempts/receipts/committed delivery/uncertainty; no retry or late success |
| S13 | Independent host process restart, fresh query/approval, prior snapshot/code refusal, authorized backup/restore, fresh bind and turn approval, source/index equality, wrong scope and corruption refusal, no implicit write |
| S14 | Reconcile C01-C14 and H01-H14 clause-by-clause to S controls; repeat 42 Batch A and 49 existing regressions plus affected R1 gate tests, context validator/tests, retained 15 and eight-case evidence, verify nine spent R1 roots/eight reservations/pins unchanged |

For S01-S07 use actual host composition boundary, actual Windows console and
independent-process lock probes; for S08-S13 use the frozen installed Hermes
runtime and real native callbacks, not a fake provider registry. Use synthetic
inputs only. Record actual content lookups, mutations, marker writes, durable
audit operations, reservations, native requests, actual HTTP attempts and
fixture receipts, native final outcome, child exit and listener/lock closure.
No skipped mandatory cases, no relaxation of the earlier timing requirements.
Fix test-only fixture adaptation before freezing; preserve old run evidence.

## 7. Decision points and authorization

- DP-S1: if S01-S07 is incomplete/fails, stop before native turns. No automatic
  return to queue architecture or new ad hoc synchronization. Preserve evidence
  and decide on at most one evidence-driven correction under the stop rule.
- DP-S2: if native or regression gate fails, stop and review the specific
  failing path. If the one correction budget is exhausted, choose a narrower
  local-only memory lifecycle product, a separately reviewed runtime/ownership
  alternative, or stop R2. Do not weaken policy, audit or expiry to advance.
- DP-S3: full S01-S14 pass permits source/evidence review only, then a separate
  decision to enter Batch B/R2 document-value qualification. It does not
  qualify real data, live inference, clean-machine release or commercial use.

After explicit adoption, align AGENTS.md, PROJECT_MAYA.md and V3 together and
run the context validator/tests. Do not change those authoritative files on
this proposal alone. Preserve the original release plan, R1 final assessment,
all nine spent campaigns, eight debit/reservation records, all historic source
and artifact hashes and failed runs. No trust/scope expansion; supported-path
governance is not containment, local audit is not tamper-proof, and compromised
same-user code remains outside the product guarantee.

## 8. Approved design clarifications (revision 2)

The operator approved incorporating the four design-review clarifications.
This section controls any ambiguity in sections 2-7. It does not yet adopt
the architecture into the authoritative product context or authorize code.

### Provisioning without circular authority

For this synthetic gate only, the trusted fixture provisions a profile and
explicit initialization/restore target before any request. The startup
configuration contains the actor, canonical permitted parent and target paths,
operation grant, profile ID and configuration digest; it never comes from the
prospective collection rules, model, backup or request. The fixture separately
pins this initial configuration. Production administrative enrollment is deferred.

Under the target's pre-open lock, initialize a new schema-3 database or restore
a validated backup to a new target. The owner generates the random collection
ID; the resulting collection stays unbound. Verify ID, path, file identity,
schema, unbound marker, no pending state and logical digest. Persist a redacted
provisioning receipt (operation ID, target identity, original config digest,
data digest and outcome). No bind or normal read authority is created. A failed
or unresolved provisioning operation cannot enroll the target. A restore cannot
inherit the source ID or binding. Initialization and restore authorization are
distinct from binding authorization.

In a separate fixture-provisioning step, verify the receipt against the
authorized target and independently inspect the closed unbound database under
its lock. Issue a new explicit administrative configuration and pin with exact
actor, path, random ID and bind_policy grant. Treat this as trusted test setup,
not a dynamic self-grant or automatic production enrollment. A new host loads
that fixed pin before facing a bind request. The bind request gives only
collection ID, proposed policy version and canonical rule bytes. The actual
console review still decides whether to bind. Old/source grants, altered receipt,
wrong destination and reused IDs fail; no automatic config regeneration. Later
supported asks/maintenance load the reviewed profile and current bound policy;
changing an actor, rule or version is not automatic reauthorization.

### Supervision and executable timing limits

Use a trusted outer host supervisor for bounded qualification: it starts the
one-command owner process, retains the exact process handle and launch identity,
and independently observes its exit. The owner starts Hermes in a Windows job
configured kill-on-close, with explicit assignment before resuming the child
and no breakaway; fixture processes remain separate. This is lifecycle cleanup,
not AppContainer or security containment. If no such job can be established,
fail before Hermes runs. No killing by process name, unrelated PID or tree guess.
The supervisor owns the outer job/host handle, not SQLite or the collection lock.
Verify actual child exit even on forced host termination. A process that cannot
be confirmed stopped leaves cleanup unresolved; no new operation on that profile.

For S-A/S-B freeze the following absolute monotonic budgets: pre-open ownership
is nonblocking (one attempt); retrieval/proof 2 s each; native turn 90 s from
before child launch; review 30 s from challenge issuance, clipped to turn
deadline; model endpoint header/body admission 10 s total, not per byte;
socket reply 5 s clipped to turn deadline. Normal offline TLS budget 5 s from
dispatch entry, additionally clipped to remaining authority/turn deadline for
pre-send operations. Preserve original six R1 slow-header probes at 0.15 s,
25-ms chunks, dispatch-through-cleanup strictly less than 1 s, three idle and
three under the original two-worker load. Synthetic slow-body/stalled-handshake
probes use the same 0.15 s and <1 s criteria. After an effect commitment,
approval expiry does not retroactively erase it; cancellation/turn/proof loss
still prevents later effects. No-input review cannot authorize at or after 30 s;
observe exit from review by 34 s (unless clipped sooner). No added grace grants
authority. For non-native maintenance, a command watchdog is 90 s including
review. Supervisor requests cooperative stop at deadline, waits at most 2 s,
then terminates the owned job/host and observes exit for at most 10 s; a missed
observation fails the gate. Early cancellation uses the same stop sequence if
the owner does not return. For a test of bounded cleanup, stall the owner beyond
its budget rather than assume a blocked filesystem call will be interruptible.

Before every effect, persist a specific intent and read it back. Supervisor
may record redacted deadline/stop/exit observations in its own evidence file;
it never manufactures a missing terminal result or changes pending/ledger.
If owner exit interrupts an operation, pending or per-turn effect intent is
retained. Reopen checks unresolved state before normal access; uncertain model
turn cannot be replayed and blocks the profile pending explicit reconciliation.
Only independently observed process termination guarantees OS handle release;
do not report clean close merely because the OS released the lock. On normal
exit the owner closes SQLite before unlocking. On close error retain the lock
until observed process termination. Verify lock availability by a separate
process only after closure/termination; no automatic repair or reset.

### Effect boundaries and evidence

One owner executes all effects. Cancellation is an independently set event;
the owner checks it and absolute deadline after each potentially blocking
step, directly before a short commitment transition. Serialize stop-vs-commit
with a dedicated short-lived state lock; never hold it across storage, audit,
console or socket I/O. Cancellation wins if recorded before the commitment;
if recorded after, preserve the effect attempt and reconcile actual outcome.
The watchdog may signal/stop the owner independently of blocked I/O. A stop
between commitment and actual effect produces an attempted or unresolved
commitment, not automatically a completed effect. Do not increase counts from
intent or commitment alone. For each boundary:

| Effect | Mandatory durable precondition | Commitment/observation |
| --- | --- | --- |
| Binding | Exact intent + pending + consumed current decision read back | Conditional marker transaction against unbound/exact pending; committed only on confirmed marker readback; ambiguous commit unresolved |
| Mutation/publication | Authorized operation intent + pending read back | Conditional source transaction or exclusive sibling rename; verify resulting logical state/identity before terminal/ack |
| Upstream send | Exact reviewed bytes + consumed decision + reservation + intent read back; proof and endpoint rechecked at real send hook | Commit immediately before invoking HTTP request after connect/handshake; count actual HTTP invocation separately; independent receiver receipt proves observed body, not just invocation |
| Native delivery | Validated complete response, proof and delivery intent read back | Commit immediately before single socket response write; separately count actual write attempt, completed write and observed native result |
| Local publication | Exact successful native final response, live proof, current policy and durable publication intent | Commit immediately before displaying/returning the answer; record actual publication attempt/result; unknown reporting stays unresolved |

Retain the existing R1 gate's earlier reservation/dispatch-commit facts as
separate evidence where applicable; do not change R1 semantics. R2 reports
reservation, send commitment, HTTP attempts, receiver receipts, native delivery
commitment, completed writes, native completion and publication separately.
Responding with a denial/error is not native answer delivery. For healthy
completion, durable terminal follows the last effect; read back exactly one
matching terminal then acknowledge pending. If terminal fails after publication,
retain the publication fact, mark unresolved, never substitute an empty answer
as proof that nothing was displayed. No success publication when a required
pre-publication audit/readback fails. Expiry before issue/commit means zero
corresponding effects; expiry after send does not undo disclosure. No automatic
retries, including post-effect fault or supervisor stop.

### Frozen sequence and review checkpoints

The companion [acceptance matrix v1](maya_r2_snapshot_acceptance_matrix_v1.md)
is the detailed frozen case inventory. Batch S-A (S01-S07) implements only the
new authority/ownership/lifecycle foundation and its synthetic harness. A
separate review/acceptance is mandatory before Batch S-B (S08-S13 native
integration). Batch S-C runs S14 regressions/reconciliation only after S-B
acceptance. Freeze exact source hashes and concrete test mapping at execution;
the matrix case IDs/expectations must not change without a separately reviewed
revision. No mandatory skip or green aggregate hiding a missing clause. Do not
run a later group merely because a program returned exit 0.

**Requested decision:** review revision 2 and its frozen matrix. Separately
authorize Batch S-A only after that review. No implementation, real data,
build, key, activation or API calls are authorized by this design revision.
