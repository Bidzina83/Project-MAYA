# W2-C: Interrupted operations, recovery and reconciliation

**Status:** revision 2, five design clarifications approved by the operator;
[94-observation acceptance matrix](maya_r2_w2c_acceptance_matrix.md) frozen for
review only. W2-A (48/48), W2-B
(38/38) and the ten W2-B standalone controls are accepted bounded evidence.
See [W2-B acceptance](maya_r2_w2b_acceptance.md) and the
[W2 plan](maya_r2_w2_memory_lifecycle_design.md). No implementation, gate
execution, real data, builds, credentials, activation or provider API calls.
Trusted-runtime Standard and the production block remain unchanged.

## 1. Product outcome

When an import, refresh, removal, policy binding, backup or restore is
interrupted, the operator needs an honest answer to three questions:

1. Did Maya actually change the collection or publish a target?
2. Was that effect fully authorized and recorded, or is its outcome unresolved?
3. Can Maya safely use the collection again after a restart?

A failed report does not mean a failed write. A released Windows lock does
not mean a completed operation. A missing SQLite pending row does not mean
that the terminal audit or receipt was verified. The bounded product shall
return to normal service only after independently verified complete evidence.
If evidence is missing or contradictory, preserve the state, explain the
observed facts, refuse further supported operations on affected targets and
never replay automatically. Recovery in this batch means safe restart of
complete operations and read-only reconciliation of incomplete operations;
it does not mean automatic repair of an uncertain collection.

## 2. Source-grounded design decisions

| Existing capability | Gap to address |
| --- | --- |
| `AdmissionJournal` retains started/closed records apart from SQLite pending rows | Ordinary `require_supervisor=False` currently accepts matching identities and a syntactically valid terminal digest without reopening the actual terminal or checking a separate observation. |
| `SnapshotHost.bind` verifies current scope, expiry, marker, terminal and binding receipt | Closure/readback or reporting can fail after the marker/pending transaction committed. Preserve the actual binding and consumed approval; do not confer reusable authority. |
| `R2BusinessMemory._begin_mutation`, `_finish_mutation`, `mutate`, `_publication` | An intent, pending row, commit, receipt, acknowledgement and per-target closure are distinct steps. A multi-target operation can stop between individual started/closed records. A committed rename can precede a terminal failure. |
| `Ownership`, ordinary process runner, W2-B observation and restore-enrollment checks | These already provide stable locks, owner-only SQLite, natural exit/capture observation and independent receipts. Reuse them rather than resuming the failed supervisor, queue or Job Object experiment. |
| `DurablePilotAudit`, per-command audit paths | Reopen needs the exact audit belonging to the operation, not the current command's audit file or a caller-supplied digest. Existing enrollment-specific audit checks alone do not cover all normal reopen paths. |

Keep the existing one gateway, one database, one admission journal and the
ordinary owner lifecycle. No Hermes changes, generic event store, replacement
policy engine, background daemon, network channel or new supervisor. Use fresh
synthetic state; never upgrade or alter W1, W2-A, W2-B or spent R1 evidence.
Before any later source adaptation archive the exact accepted inputs; version
new journal records explicitly. Legacy or unknown operation formats must not be
silently accepted, upgraded or relabeled; supported migration remains a later
separately approved design. Keep historical modes and evidence separate from
the new qualification path, not selectable by a new-profile request.

## 3. One operation, one durable completion boundary

Use the existing ownership directory and operation ID. Extend the existing
journal's canonical identity, not its authority: bind operation kind, profile,
actor, independently pinned configuration, source/target tuple (canonical
paths or exact keys), collection identity where established, policy digest,
the exact command/scope digest, and the audit location beneath the pinned
local evidence root. Initialize/restore create a new identity only through
their existing receipts. The owner derives all of these from independently
validated configuration and explicit command; none is granted by a document,
model output, old receipt or request-selected path.

### Owner transaction and observer

1. Acquire the existing ordered profile and affected-target locks before
   any collection access. Validate journal admission, grants and exact scope.
2. Retain the complete affected-target set in a durable operation-start fact
   before admitting any effect; persist and read back each required per-target
   started record. Make any partial start discoverable by *every* member of
   that set, including a member without its own started record. Reuse the
   existing ownership directory and profile lock; a missing or invalid set
   fails closed (including profile-wide refusal if scope cannot be determined).
3. Retain verified intent, pending and, for binding, decision evidence, then
   recheck current authority and cancellation immediately before the effect.
   The single-use approval file and 30-second expiry remain unchanged.
4. Execute the existing atomic SQLite commit or non-overwriting publication
   once. Retain independent before/after facts. Validate the exact terminal
   and operation-specific receipt when required; acknowledge the pending row
   only at the existing valid boundary. Check deletion and retain the
   per-target closed records. Any missing step remains unresolved.
5. Preserve the original result and audit/receipt evidence even if report
   publication or closure fails. Close owned stores before releasing locks;
   retain unresolved closure until the exact owner has exited. No report is
   accepted as sole evidence of its own process exit or cleanup.
6. The ordinary launching process observes exact process handle, natural exit,
   capture closure and complete owner cleanup as already qualified in W2-B.
   Under newly acquired ordered locks, it independently reads the actual
   start/close, terminal and required receipt bytes, verifies exact tuples,
   pending absence and operation-specific postconditions, and publishes one
   non-overwriting completion observation in the same journal. This reuses
   the existing `observe_closed` concept; no new long-lived supervisor or
   cross-thread database consumer. The observation must cover the *whole*
   target set, not be a per-target grant that can partially succeed.
7. A later ordinary owner verifies that durable observation against the retained
   records before opening a collection for normal service. Missing, malformed,
   mismatched, duplicate, partial or foreign evidence blocks admission. Empty
   history is valid only in the explicitly provisioned fresh-target path;
   established collections must retain their original provisioning/restore
   chain. Do not use a new configuration pin, different path or a fresh
   journal directory to bypass unresolved history.

The last observation is an attestation of earlier verified facts, not of its
own reporting success. Define the final boundary as the independently read
canonical complete record; an absent/invalid record blocks. If the observation
writer reports failure, retain both that failure and any actual bytes; a new
read may establish the record exists but may not invent missing earlier
acknowledgement, close, audit or process evidence. A normal owner may not
manufacture an observation based solely on a valid-looking closed filename.
The detailed matrix must freeze fault behavior at publication/write/flush/
readback and explicitly test the no-observation window. This contract covers
bounded local interruption on the tested filesystem, not arbitrary power-loss
durability or adversarial deletion of every history file.

For import/refresh/remove, verify revision, active/tombstone state, exact source
and chunk hashes, logical/catalog/index equality. For bind, verify consumed
challenge, review/binding hashes, terminal, binding receipt and marker. For
backup/restore, verify manifest, published content, original source equality,
new ID/unbound marker where applicable and the full affected-target closure.
An unresolved restore cannot be enrolled/bound. Never reapply a previous
operation's post-state digest to a collection changed by later valid operations;
validate its retained commit evidence and ordered identity continuity, then
validate current logical/provenance state for the latest completed operation.
Physical bytes may differ after valid SQLite operations; do not equate file
hash equality with logical equality or replay old state to obtain equality.

## 4. Explicit maintenance reconciliation

Provide a narrow local maintenance inspection contract, using the existing
authorization gateway with an independently pinned, exact actor/target/
operation grant. This is not ordinary verify, ask or a policy override. Hold
all affected locks; if a live owner still holds them, return busy without open.
Scope and grant checks precede any inspection. Use read-only SQLite under the
owner lease only when needed, with redacted metadata and no source/materialized
denied content returned to the operator. Use independently generated synthetic
expected snapshots in qualification, not in runtime admission. Do not mutate,
acknowledge, checkpoint, migrate, restore, reopen writable, consume approval,
publish to business targets or change original terminal/journal records.
Record inspection separately as an authorized read, not a replacement terminal.

| Effect fact | Completion fact | Operator result and admission |
| --- | --- | --- |
| No effect verified | Complete clean chain (or no operation started) | Unchanged/refused as appropriate; normally eligible for a new independently authorized command. |
| No effect verified | Pending or incomplete record | No effect observed; unresolved; blocked, no retry or reused approval. |
| Committed verified | Complete chain and independent observation | Committed; normal admission may resume under current policy. Report failure remains visible separately. |
| Committed verified | Missing terminal/receipt/ack/close/observation | Committed, audit/cleanup unresolved; blocked even if the pending row is absent. |
| Effect unknown/conflicting | Any incomplete/conflicting evidence | Uncertain; blocked; no fabricated rollback, completion or republication. |

The inspection may establish known effects not present in a failed report, but
cannot clear an unresolved operation or mint authority. If no trusted observer
record exists, do not create one retrospectively merely because an owner is
absent. For the initial product, keep the affected targets blocked and retain
the operator's evidence. Any destructive repair, journal repair, migration,
or recovery using a separate previously verified backup requires a subsequent
explicit design and operator authorization. Unrelated targets may continue
only when their scope and complete history can actually be established; no
global bypass switch. No claim that local audit resists compromised same-user
code or dependencies.

## 5. Acceptance design (not a frozen executable matrix)

Retain all 30 historical S05 observations, no substitutions or credit from
W2-B. Each suffix represents an independent isolated fixture and named fault.
Use the W2-B Acme 30/45-day and Beacon 7-day corpus, exact denied synthetic
marker, schema 3, explicit independent policy and approval-file procedure.
Test-controlled adverse submissions are synthetic; at least one healthy binding
in the independent-restart positive workflow uses actual operator approval.

| Historical IDs | Required distinct stimuli | Expected core observation |
| --- | --- | --- |
| S05.01-.03 | intent raise/drop; pending insertion precommit | B=0; `audit_pre_effect_failed` / `pending_failed`; absent vs unresolved established |
| S05.04-.09 | decision raise/drop; missing/duplicate/mismatched/raising pre-effect readback | B=0; pending/unresolved; no later grant |
| S05.10-.11 | cancellation and expiry at marker precommit | B=0; consumed decision cannot be reused; no replay |
| S05.12-.13 | marker failure before commit and commit-then-raise | B=0 / B=1 independently observed; retain uncertainty and pending |
| S05.14-.18 | marker readback, terminal append/readback, binding receipt publication/readback faults | B=1; unresolved, restart refusal |
| S05.19-.20 | acknowledgement fails before deletion; deletion commits then readback fails | B=1; pending present/absent separately verified, both unresolved |
| S05.21-.25 | silent intent drop for import, refresh, remove, backup, restore respectively | M=0 each; preserve catalog, index and publication targets |
| S05.26-.30 | each of the same five commits followed by terminal/report fault | M=1 each; retain effect, unresolved, no replay or unintended enrollment |

Six additional control families derive directly from the W2 plan. Expand
variants into explicit individually executable observations at the next
matrix review; do not count one combined assertion as multiple passes.

| Family | Required controls and evidence |
| --- | --- |
| C01 | Missing/malformed started, closed, terminal, required receipt or observation; missing history on established target; pre-open refusal and unchanged evidence. |
| C02 | Duplicate, foreign or inconsistent operation, audit location, target set, actor, pin, collection or scope; refuse without protected content access. Test multi-target partial start explicitly. |
| C03 | Pending deletion committed, acknowledgement readback fails; independent restart refuses even with a plausible closed record; also stop after owner close before observation and exercise observation publication/readback fault distinctions. |
| C04 | Backup and restore published but one or more target closures incomplete, including interruption after first closed record; all affected members refuse normal access, original state/target retained, no enrollment. |
| C05 | Healthy bind plus acknowledged import/refresh/remove and backup/restore under separate natural owner exits; exact terminal/receipt/observation joins, later permitted opens and independent current-state equality; no use of stale approval or proof. |
| C06 | Report failure after committed effect, and interruption of the exact owned process at bounded pre-effect/post-effect barriers; independently classify known/unknown effects, prove no automatic replay and no unauthorized maintenance inspection. Forced interruption is not natural cleanup or a pass of a healthy operation. |

For each failed operation independently inspect only the allowed disposable
fixture and demonstrate fresh-process normal refusal, zero unintended effects,
and unchanged retained failure evidence. For C05 show independently authorized
fresh success on complete state without replaying the earlier command. Scope
the test runner to exact processes and fixture paths; provide a finite number
of human approvals, synthetic fault setup with no simulated human claims, and
the established two-window local approval-file method. No interactive console
automation, native child, HTTP listener or provider transport.

Evidence requirements: exact independently frozen command and corpus hashes,
fault boundary reached once, process identity/exit and capture closure, lock
and database open/close traces, audit sequence and bytes, started/closed and
completion observation identity, pending readback, logical/FTS plus physical
publication proof, decision consumption, replay and restart refusal, read-only
inspection authorization and result. Use independent effect counters B and M
from actual committed facts, not a report status; unknown effects remain `?`.
Separate preparatory effects. Check zero model effects, denied materialization,
unintended writes and forbidden process/network attempts. Preserve first failure.
Keep the approved 30-second approval window, 34-second expiry notification,
45-second expiry cleanup and 90-second overall command bounds. The existing
2-second proof bound remains unchanged wherever applicable. Do not treat forced
process exit as successful normal closure or extend authority during cleanup.

## 6. Decision points and implementation sequence

| Checkpoint | Required action and decision |
| --- | --- |
| DC1 Design | Review this contract, particularly the fail-closed recovery limitation, affected-set completion and audit location. If accepted, freeze a detailed observation matrix, exact fault boundaries, independent expected effects and evidence requirements. No code yet. |
| DC2 Source | After matrix review and separate implementation approval, archive accepted source, implement only scoped journal/admission and reconciliation changes, reuse the qualified host lifecycle, freeze source and executable mappings. Review before execution. |
| DC3 Evidence | Qualify the smallest necessary standalone mechanism only if not already covered by W2-B; freeze it before execution. Then authorize one complete ordered W2-C gate, stop first failure. A test-only mechanism is not runtime evidence. |
| DP-C | All 30 historical entries and additional frozen variants must pass; prior W1/W2-A/W2-B and nine spent R1 campaigns remain preserved. On acceptance proceed to W3 design (native restored turn and transport). W2-C failure: preserve evidence; allow only one separately approved evidence-driven correction. If still blocked, stop for scope decision: defer affected maintenance capability or define a narrower separately approved recovery contract without claiming unsafe recovery. |

W2-C is not real-document approval, full R2 acceptance, production readiness
or a release. Neither W3 nor a subsequent live provider trial is authorized.

## 7. Five approved clarifications (normative for the matrix)

These rules resolve the design review. Where an earlier paragraph leaves a
choice open, this section and the frozen matrix determine the expected result.

### 7.1 Completion publication, not merely record existence

Use an exclusively created temporary record in the existing ownership
directory. Write canonical bytes, check the complete write, flush and fsync,
read back exact bytes, and close it successfully before making a final
non-overwriting same-directory publication. No final-name publication after
an earlier failure. Retain temporary/partial records on failure and reject
any conflicting or unexpected record. A temporary record is never authority.
The observer completion record contains hashes of the full operation identity,
all start/close and terminal/receipt bytes, positive acknowledgement readback,
owner exit/cleanup evidence and checked postconditions. There is exactly one
completion record for the entire operation. A final file is admissible only
with valid canonical bytes, matching evidence and the required successful
pre-publication steps. A known failed write/flush/verification cannot be
overruled by reading the temporary bytes. No publication retry.

If publication itself succeeds but returns an error, or its final readback
fails, retain that observation and independently distinguish absent final
from exact final record. Only an exact final that came from the verified,
flushed, closed temporary record and has all other evidence joined may
permit admission by a fresh read; missing evidence or conflicting files
remain blocked. Record the reporting/publication uncertainty separately.
This is not a guarantee of power-loss persistence. S05.20 is different:
failure of the *owner's acknowledgement readback* leaves no valid completion
observation, even if pending disappeared and a plausible close file exists.

### 7.2 Shared affected-set admission

Keep W2-B's common independently pinned ownership namespace across profiles.
An initialize, bind or mutation affects the one collection; backup affects
live source and exact backup DB destination; restore affects live collection,
exact backup DB and exact fresh restored DB. Retain original profile/actor
and original configuration pin for the operation; a later profile or valid
restored enrollment does not erase that identity. The complete manifest is
published and verified before per-target preparation or business effects.
All members discover it under their ordinary target lock (including across
profiles using the same namespace), before SQLite open and regardless of
their individual started/closed file presence. Reject unclassifiable partial
manifest evidence conservatively across the affected namespace if its target
set cannot be safely determined. Do not infer completion of any member from
another member's close. Do not need a new global lock: no operation may change
a set member or publish its manifest/completion without the existing complete
ordered set of locks. An unrelated target can be used only if discovery proves
no unresolved intersecting or unclassifiable operation. For restore enrollment,
normal retrieval, mutation, verify, backup, restore and bind, use the same
admission rule; no mode, profile or destination override bypasses it.

### 7.3 Retained origin and history continuity

Within the existing journal retain an independently established target origin
(canonical target key, role, collection ID when available and the original
initialize/backup/restore operation identity) and a per-target retained tip
reference. Operation identity includes each member's previous tip and its exact
digest, or an explicitly new target origin; bind that identity into its terminal
and completion. Update/reserve each member tip to the new operation under the
complete lock set before the first business effect, with exclusive staging,
flush/fsync and checked readback. Tip replacement, if needed, never deletes or
overwrites original operation evidence. The manifest is discoverable before
these updates, so incomplete updates remain unresolved. A tip pointing at a
started rather than observed operation blocks, even if its SQL row is absent.
The observer checks all tips still name that operation, all predecessors match,
and the complete target closure before completion. Inspect the chain back to
the origin and compare the retained tip on restart; reject gaps, forks, missing
origin/tip on an established target, superseded or foreign references and extra
unjoined records. Missing history on an existing target is not fresh state.
No silent reset of the tip or history after an interruption; preserve all facts.
This is a local continuity check, not protection against coordinated deletion
or rewriting of the whole journal and its anchors by compromised code.

Keep per-member historical config and policy hashes; later valid config changes
do not invalidate earlier legitimate operations or excuse missing evidence.
For healthy later operations compare their own new state to their immediate
predecessor, not to obsolete DB bytes or an earlier backup. The authorized
completion observer validates full logical/catalog/FTS state and records each
member's latest quiescent physical fingerprint and identity/authority facts.
On normal admission validate journal history first, then the current pinned
target and latest stable fingerprint under the existing lock; validate current
identity, pending and applicable binding before protected retrieval. No full
collection text/FTS query on a normal ask just to check history. The integrity
fingerprint is a host maintenance fact, not retrieval of record content or a
replacement for per-record governance. The bounded fresh fixtures use the
existing quiescent SQLite snapshot behavior; unexplained physical drift or
sidecars is a refusal, not permission to repair or re-baseline. Subsequent
legitimate completed mutations establish new fingerprints, preserving prior
ones as historical evidence. Do not claim arbitrary Windows/SQLite recovery.

### 7.4 Independently authorized, non-mutating reconciliation

Use an independently pinned exact maintenance `memory.read / reconcile /
canonical affected DB target / actor` grant per affected member, in the
existing gateway. Validate the exact operation ID and full target set against
trusted configuration and the retained manifest; no automatic grants from
ordinary search, verify, prior binding or a receipt. Audit the maintenance
authorization before opening protected state; denied/missing/foreign grant,
bad scope, pre-read audit failure or busy lock causes zero DB opens for this
inspection. No normal retrieval facade or writable ordinary collection lease
used to bypass pending. A narrowly authorized inspection and completion
observer use owner-thread `mode=ro`/query-only access only, under all relevant
locks. Authorization for complete logical validation is explicit maintenance
authority; normal record recall permissions are not thereby widened. Report
only effect, completion, IDs/digests, counts and bounded reasons; never raw
source/FTS content, denied marker, prompt or credential. Keep synthetic
reference snapshots separate as test evidence.

If any live SQLite `-wal`, `-shm` or `-journal` sidecar is present on a member
that would be opened, retain file inventory/digests under the locks and refuse
SQL inspection in this bounded profile (`sidecar_unresolved`). Do not open
immutable mode to ignore WAL, checkpoint, recover, truncate, delete, copy only
the main DB as authoritative, or cause implicit rollback. Report effect known
only from independently verified earlier facts, otherwise uncertain. If
read-only open or readback cannot establish state, refuse and preserve the
failure. No assertion of zero writes without checking all inspected
database/sidecar files, original journal and publication inventory. A later
recovery contract may address actual SQLite crash sidecars separately.

### 7.5 Independent observer and reporting failures

The observer is the finite existing ordinary launcher, not the command owner
or a synthetic result creator. Retain actual exact child process-handle and
natural exit observation, output/capture and handle closure, owner DB close
and unlock facts, then independently reacquire every affected lock and verify
operation-specific persisted evidence. Where W2-B got cleanup facts from a
report, retain the underlying owner close/acknowledgement facts independently
of final report publication and cross-check them with the observer's actual
handles and locks; a result JSON or exit zero alone is insufficient. Persist
the separate observation only when all mandatory facts exist. Forced exit or
missing owner cleanup or acknowledgement evidence cannot qualify a completed
operation. Retain known effects independently even if a report fails; do not
read a fault-injected report as the only source of known commits. A fault in an
owner report before required completion facts is unresolved (S05.26-.30 and
C06 pre-completion). A failure in a final operator-facing summary *after* an
already independently completed operation cannot undo that completion. Neither
authorizes replay. Separate inspection reports cannot substitute for a missing
completion observation, including after process loss.

A known unchanged transaction with matching unchanged terminal, successful
acknowledgement, complete closure and independently verified no effect can
receive a completion observation even when the command naturally exits with
its expected controlled failure status. A zero exit is neither necessary nor
sufficient for that branch. A new explicitly authorized command, not replay
of the failed command/approval, may then use the unchanged state.
