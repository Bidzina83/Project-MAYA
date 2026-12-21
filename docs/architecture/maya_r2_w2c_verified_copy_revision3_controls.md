# W2-C Revision 3: Standalone verified-copy qualification

**Status:** ten design observations frozen for review, not executable mappings
or execution authorization. Companion to the [Revision 3 contract](maya_r2_w2c_verified_copy_revision3_contract.md).
The original Q01-Q04 mapping, failed Q01 and unexecuted Q02-Q04 are retained.
Identifiers below are revision-qualified (`R3-Q01` through `R3-Q10`); no
previous result counts toward this gate.

## 1. Common setup and observation rules

- Use the exact extracted Python/SQLite runtime from the Revision 2 freeze,
  including executable, extension, SQLite/Python DLL, `_pth` and Python
  archive hashes. Verify the new source freeze, all ten reviewed mappings,
  prior evidence and nine spent R1 campaigns before execution. Use a new
  output root (proposed `.codex-build/r2-w2c-copy-qualification-1`) and a
  fresh isolated synthetic collection/ownership namespace per row. Do not
  open, copy, repair or mutate any retained historical database.
- Initialize each original with the real existing `R2Store` WAL-mode
  lifecycle and schema 3; record actual initialization identity, unbound
  authority, empty business tables and absence of pending IDs independently
  from the inspected result. Observe real writer close and lock release.
  Record immediate post-close inventory (main file plus exact sidecars).
  An unexpected original sidecar at this point is a failed prerequisite;
  retain it and stop. Do not force a checkpoint or remove files to make a
  fixture clean. For intended sidecar fault rows only, create the specified
  synthetic artifact after observing a clean baseline.
- Under the actual owner locks, qualify the same copy lifecycle used by the
  corrected runtime, with separately pinned test authority. No actual
  provider, document import, customer data or operator approval reuse.
  Independently trace original/copy file identity, byte I/O, copy creation,
  actual SQLite connection attempt/open/close, SQL mode/query-only, and
  cleanup operations. Setup writes and designated fault injections are
  separately labeled, not charged as inspection writes. Observe actual
  connection close and lock ownership, not a mocked close flag.
- Compare before/after original identity, lengths, SHA256 and sidecar
  inventories, plus protected journal/publication inventory. Check all
  inspected original paths (including any forbidden SQLite URI attempts),
  no original SQLite opens, no inspection-caused original writes and no
  unapproved source-file reads, model, mutation, network or provider effects.
  Negative preflight means zero copy creation, zero SQL attempts and zero
  protected logical reads. Raw physical inventory after authorization is
  distinct from SQL access; an unauthorized row may use independent fixture
  evidence only outside the denied invocation.
- All normal/negative rows require verified connection/file-handle closure,
  lock release and absence of temporary residue *unless explicitly specified
  otherwise*. Retain sidecars on an original and unexpected inspection
  residue as required by the contract, not as a success cleanup exception.
  No row may modify an original to remove a recovery artifact or claim
  completed mutation from a copy. Expected refusals are passes only when
  the exact intended boundary was reached, all assertions hold, and no
  inappropriate effect or success classification occurred.

## 2. Ten observations (fixed order)

| ID | Frozen stimulus | Required observations |
| --- | --- | --- |
| R3-Q01 | Normal initialized, naturally closed, sidecar-free WAL original; authorized owner calls actual copy inspector | Exactly one created/verified copy and one copy `mode=ro` attempt/open/close; query-only confirmed before schema SQL; original identity/digest matches verified copied bytes before open and after close; unbound, empty, no pending, integrity `ok`, exact initialized ID and independently expected logical digest; `physical` is original digest; record actual copy sidecar inventory whether present or absent; cleanup verified; original sidecars remain absent. |
| R3-Q02 | After clean closure, create an empty original `-wal` using isolated fixture authority | `sidecar_unresolved` before any copy or SQL, including for zero-length WAL; original and WAL remain present with exact original identity/digest/length; no checkpoint, cleanup or deletion. |
| R3-Q03 | After clean closure, create original `-shm` containing ASCII `W2-C isolated synthetic sidecar` (no newline) | Exact `sidecar_unresolved`, zero copy and SQL; all original and sidecar hashes unchanged; no deletion. |
| R3-Q04 | Two separately initialized and naturally closed originals in one authorized inspection set; create original `-journal` on the second member in canonical lock order with the same exact nonempty synthetic bytes | Same refusal before any copy or SQL for either member; both originals and original journal unchanged, no automatic rollback or partial inspection. |
| R3-Q05 | Copy is created and closed; test-only hook changes one copied byte at offset zero before the first equality verification, preserving copy size | Actual copied bytes differ from independently retained original digest; exact `inspection_copy_mismatch`, zero SQL attempts, no accepted state; original unchanged, verified cleanup of only the invocation-owned copy files. No fallback to original. |
| R3-Q06 | Clean copy verified and successfully read/closed; test-only hook creates original `-wal` with the R3-Q03 bytes after copy close, before final original verification | Trace proves one real read-only copy open/close and actual fault boundary; classify `inspection_changed`, discard new state facts, no completed observation or retry; original main unchanged, newly introduced sidecar preserved and attributable to the test hook; subsequent inspection refuses before SQL/copy; copy cleanup verified. This intentionally changed fixture is not a claim of unchanged inventory. |
| R3-Q07 | Real read-only copy opens with query-only enabled; inject one readback failure at entry to the full logical validator, before classification | Actual one open and same connection close; `inspection_readback`, no accepted facts or successful completion; original bytes/sidecars and journal unchanged; verified copy cleanup; no original SQL or retry. |
| R3-Q08 | Real copy readback and close succeed; inject a failure immediately before removal of the invocation-owned copied main file (after recording its identity/digest and sidecars) | Exact `inspection_cleanup_unresolved`; no accepted state or completion; retain scratch directory and copy, record actual residue; original unchanged; no automatic cleanup. After normal process exit, a fresh cooperating owner with an independently valid other profile and exact maintenance scope must refuse inspection and a separately authorized normal admission attempt before SQL/copy/new effect because of the residue. For the unbound fixture use otherwise valid bind/enrollment admission prerequisites, not a query already forbidden by unbound state. Use actual admission guard and exact residue refusal, not a fabricated owner-close record or a failure due to missing history. |
| R3-Q09 | Independent synthetic reference reader invoked on a fresh closed, clean WAL original under its separately pinned fixture authority | One verified copy and one actual copy read-only open/close; independent raw SQL checks metadata, source/record/FTS emptiness, pending and integrity against frozen expectations, not product `facts` or returned product digest; original unchanged, copy sidecar inventory captured and exact cleanup verified. |
| R3-Q10 | Clean original; invoke the internal copy inspector without the required held original-target lock (valid fixture scope but owner has no lease) | Exact `lease_required`, zero original content read by this invocation, zero copy, zero SQL, no scratch allocation; independent before/after fixture inventory confirms no effect. Check no alternate owner or lock is silently created. |

The sidecar bytes in R3-Q02-Q04/Q06 are controlled filesystem stimuli,
not a claim that they are valid recoverable SQLite files. The actual
forced-stop WAL controls remain C06c/d of the full gate. R3-Q02 explicitly
covers empty sidecar refusal without weakening the original nonempty-WAL
C06l test. R3-Q06 intentionally observes two inspection invocations within
the single row; only the first may open SQL. R3-Q08 likewise uses a new
admission attempt within one row, not a retry of the failed inspection.

The exact reason names above are requirements for the new internal
inspection outcomes. When exposed through a higher-level command that
already uses a bounded public refusal reason, retain the internal reason
and exact reached boundary separately; do not accept a generic failure at
another prerequisite. Reconciliation remains observational and must not
clear a pending or unresolved operation. Full-gate C06g-k still independently
test maintenance authorization, complete affected-set grants, wrong scope,
audit failure and busy lock; no standalone pass substitutes for those rows.

## 3. Evidence, execution gate and decision point

Each observation must publish a separate redacted record even when it fails.
Capture at least:

1. Revision/run/control identity, runtime and freeze hashes, fixture
   authority, actual lock and ownership lifecycle, original initialization
   mode and natural closure, before-copy original/sidecar inventory.
2. Ordered named checkpoints, including intended and observed fault
   invocation with count, copy create/close/identity/length/hash proof,
   pre-open and final original inventories, trace of exact SQLite URI,
   read-only/query-only and actual connection identities through close.
3. Redacted SQL observations or bounded refusal reason (no returned
   business text), copy inventory prior to disposal, per-file cleanup
   action/result, residual inventory and actual unlock/exit evidence.
4. Exact assertion names and observed versus required values at failure,
   including stage and safe exception type. Preserve all already captured
   observations in the failure record instead of emitting a blank assertion
   message. Record unavailable observations as unavailable, not zero.

Publish the ordered passed/not-passed set, first failed ID/checkpoint,
complete flag, runtime/freeze/mapping identities and per-file hashes of
retained evidence. Evidence itself is not a claim of tamper-proof logging.
Verify its inventory and the original Revision 2 freeze/archive, Q01 artifacts,
earlier W1/W2-A/W2-B evidence and nine spent R1 campaigns at both entry and
exit, including on failure. A passing copy that is intentionally disposed
of has its observed hashes/identity retained in the result record, not a
fictitious surviving file in the evidence inventory.

Execution requires a new approval bound to the exact Revision 3 source and
ten executable mappings after source review. The previous four-control
approval is spent and cannot authorize the new gate. Run once, in order,
stopping at the first unexpected failure. R3-Q01 is the feasibility decision:
if a healthy original already has sidecars or a verified copy cannot be
inspected safely, stop; do not diagnose by repeated runs. Any later control
failure also stops this qualification.

Acceptance requires 10/10, all actual evidence and integrity comparisons,
correctly retained expected-failure artifacts, and independent review. The
full 94-case W2-C gate stays disabled until its own revised executable
mappings, runtime/freeze binding and qualification evidence are reviewed
and separately authorized. No automatic W3, build, real data, key setup,
activation or API calls.
