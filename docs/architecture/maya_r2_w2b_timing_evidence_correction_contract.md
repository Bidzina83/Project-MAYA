# W2-B focused timing and evidence correction contract

**Status:** approved direction, design-only contract for review. The operator
approved reusing the qualified W2-A timing and evidence mechanisms after the
review of W2-B mapping revision 2 identified three remaining gaps. No source
implementation, standalone qualification execution or W2-B gate execution is
authorized by this document.

## 1. Scope and decision

Retain the [W2-B lifecycle design](maya_r2_w2b_lifecycle_ownership_design.md),
[38-observation matrix](maya_r2_w2b_acceptance_matrix.md), and all five previous
corrections in the [revision 2 handoff](maya_r2_w2b_correction_review_handoff.md).
The previous correction batch is complete but not accepted as sufficient for
execution. Do not reopen its architecture or reinterpret the remaining gaps as
a demonstrated Hermes or Windows integration failure.

The operator deliberately approved a bounded reuse decision after the earlier
correction limit was reached. This is not permission for successive fixes. The
only new work proposed is the timing and evidence correction below, with one
source freeze and review before any execution. Keep 38 counted observations in
the original order and all existing acceptance criteria; the explicit expiry
substep below is preparatory evidence within S04.02, not a 39th passed case.

The trusted-runtime limitation remains: these are supported-path checks on
ordinary Windows processes, not containment, independent security attestation,
or proof against hostile same-user code. No new policy engine, database,
supervisor, IPC, console automation, model invocation or provider path.

## 2. Qualified reuse baseline

Use the exact accepted W2-A source snapshot and evidence, not an unreviewed
variant of that harness. See [W2-A acceptance](maya_r2_w2a_acceptance.md).
W2-A passed 48 observations and 57 host commands; its three expiry observations
record notification/cleanup at 30.039/30.083, 30.026/30.092 and
30.416/30.481 seconds after opening, respectively. Those are historical results,
not predicted W2-B performance.

| Mechanism | Qualified source to reuse | Application in W2-B |
| --- | --- | --- |
| Exact approval exchange | `scripts/r2_w1_approval_file.py`: `current`, `display_receipt`, `await_decision`, `submit` | Keep canonical challenge/decision, monotonic expiry, fresh nonce and one-time consumption. Use the separate W2-B run root. |
| Expiry notice | `scripts/r2_w2a_authority.py`: `answer`, after durable terminal publication | Same flushed operator notice and exclusive `expiry-notified.json` with deadline and monotonic timestamp. |
| Parent timing | `scripts/check_r2_w2a.py`: `run`, challenge observation, deadline clipping, final capture drain and timed closure | Apply to every W2-B bind and the explicit no-input control. Use exact `Popen` process handle, not console-window inference. |
| Process and state evidence | `scripts/r2_w1_manual_input.py`: `release_process_handle`; W2-A independent lock/readback and audit joins | Reuse lifecycle and before/after evidence; retain W2-B's stronger connection IDs, full lock sets and receipts. |
| Protected reads | `scripts/r2_w2a_authority.py`: instrumentation of `R2Store._execute`, tied to real owner/store | Reuse store-level observation and join to the W2-B connection trace. W2-A's keyword matcher alone is insufficient to qualify W2-B. |

Read the archived W2-A source under `.codex-build/r2-w2b-w2a-source-before`
and retain its 77 inputs unchanged. Adapt only the necessary W2-B runner and
host adapter portions. Avoid refactoring the accepted W1/W2-A scripts or
changing the existing approval-file protocol.

## 3. Correction T: approval timing and closure

### Required behavior

Let `t0` be the actual challenge opening time emitted by the host on the
shared monotonic clock; `tc` is the parent command-start timestamp taken
before process launch. The original bounds are unchanged:

| Event | Required bound |
| --- | --- |
| Review deadline | exactly `t0 + 30s`; expiration at the boundary, no grace period |
| Expiry notification observed by parent | `deadline <= t_notice <= min(t0 + 34s, tc + 90s)` |
| Exact-process, output capture and cleanup verification | `t_cleanup <= min(t0 + 45s, tc + 90s)` |
| Absolute command watchdog | `tc + 90s`, including barrier waits and cleanup |

The host uses the existing approval adapter; once it returns for an expired
challenge, publish the notice only after the durable review terminal is
available. Retain the actual terminal outcome (including expired-or-cancelled
distinctions) and prohibit binding or any other effect at or after expiry.
Do not synthesize a successful operator decision or write an expiry notice on
an unrelated error. Keep the current 30-second human approval procedure.

At challenge discovery the parent verifies the exact challenge and displayed
review, then clips its effective deadline to the earlier applicable bound.
The parent must check for expiry on every polling iteration and drain the
remaining capture at exit, recording when it actually observed the notice.
Use W2-A's `runner.json`, `capture-closed.json`, `expiry-notified.json` and
review-terminal evidence pattern. Record host exit, exact handle close,
stdout/stderr close, final capture marker and independent lock reacquisition.
Include the actual timestamps and their bounds, rather than just booleans.
Clip waits to the applicable deadline. A forced stop is cleanup evidence only,
never a healthy observation; stop further commands on unresolved cleanup.

Successful approvals must retain all current consumed/terminal/audit/binding
receipt joins, and independently show actual binding commit occurred before
the original deadline. No new review after the deadline, no extending the
deadline after capture or human input. Non-approved reviews have zero binding,
mutation or publication effects. Check source, record, FTS, metadata, pending
and journal state before/after refusal; the preliminary authorized binding
review may read the synthetic collection, so do not assert P0 for that review.

### Exact qualification mapping

Add an explicitly synthetic **S04.02-expire** preparatory substep on its fresh
unbound collection after initialization/enrollment and before the existing
human S04.02 binding. In this substep display a genuine challenge with normal
30-second expiry and instruct the operator to enter nothing. There must be no
decision or consumed file; the review terminal is `expired` with null decision
hash. Join the same challenge/terminal/notice, actual independent timing and
unchanged store/journal state. Verify no committed binding, no new business
operation and no pending mutation. The refusal outcome remains
`approval_expired`. If cleanup is healthy, the original S04.02 human approval
then opens a different challenge with a fresh random nonce, distinct command
identity and its own unchanged deadline. No prior authorization is reused.
Do not count the expiry substep as an additional observation or substitute it
for the required actual human bind. S13.05-host and B12 human approval moments
are unchanged. Every preparatory synthetic bind uses the same timing checks.
The manual runbook must make the no-input window explicit and keep synthetic
and human submission labels distinct.

## 4. Correction P: protected-content evidence

Current W2-B `Connection.execute` tracing relies on selected SQL text patterns,
and the parent checks whether recorded arguments contain denied IDs. That can
miss wildcard projections, aliases, other access forms and unexpected SQL;
it is not proof of zero materialization. Reuse W2-A's supported store boundary
observation, retaining W2-B's actual connection/open/close/lock trace, but make
coverage and classification explicit.

Use one host-local test observer, composed at the existing W2-B host boundary.
It must not implement authorization or alter query results. For each real
connection (including metadata, source, backup, stage and read-only restore
connections), use a finite inventory of exact observed SQL operations derived
from the reviewed `R2Store`/`LocalSQLiteVectorRetriever` source. Normalize
whitespace only; classify the complete statement and typed parameter shape,
not a substring. Record connection identity, path, owner thread, statement ID,
ordered sequence, phase, parameter identifiers (not contents), outcome, and
returned-row count when materialized. Classify control/metadata, candidate-ID,
protected-source, protected-record, protected-FTS, explicit maintenance and
write operations separately. `SELECT * ... LIMIT 0` schema probes and FTS
candidate ID ranking are permitted metadata operations only for their reviewed
exact shape; they must not become blanket exemptions for those tables.

Observe `R2Store._execute` as in W2-A and correlate it to the actual connection
execution and row-use evidence. Cover the actual inherited `get`/`documents`,
`source` and FTS paths as well as direct SQLite statements in initialization,
snapshot and restore. Any alternative execution surface used by supported
code (`cursor`, `executemany`, `executescript`, `backup`) must be covered by the
finite inventory and traced or explicitly fail qualification as unclassified.
For bulk SQL and backup record the reviewed statement/transfer operation and
its actual success, not invented per-row observations. A missing observation,
unknown statement, uncovered connection or uncorrelated protected read is a
gate failure, not zero. Do not change SQLite production semantics solely to
make instrumentation easier. If an observation-only wrapper cannot cover the
reviewed supported operations, stop and report before execution.

In normal governed retrieval require zero denied record/source content attempts
and returned rows; correlate each admitted exact record/source lookup with
the existing `authorization.memory` allow decision and the previously frozen
expected ID/provenance. Parameter lists alone do not prove returned identity;
compare the materialized row ID or source ID at the actual store read boundary,
without serializing protected text into the trace. An allowed candidate-ID
lookup or denied recall audit does not count as protected content return.
Where the matrix requires P0/F0, require zero protected-content/file access
attempts and results in the relevant phase, including fault/refusal and
contender paths. Where import/refresh/verify/backup/restore/binding is expressly
authorized, permit only its scoped maintenance reads, not normal recall
credit. Preserve physical source-open checks and add bounded source-read
size evidence for B07a/b; log only path/size and identity, never source bytes.
Independent synthetic database inspection by the parent remains separate
from supported host evidence and is never counted as governed retrieval.

**Mapping impact:** all 38 observations share the closed observation inventory.
S04.01, .03-.10, .12-.13, S13.06, B07c-e, B08c, B10-B12 retain their specific
P0/F0 or denied-lookup requirements. S04.11, S13.04/.05-host/.07/.08 and
B01-B09/B11/B12 retain their scoped maintenance or mutation-read distinctions.
No change in any permitted action or case outcome. Preserve exact previous
receipt, audit, journal, contention and lifecycle assertions; do not replace
them with an instrumentation result.

## 5. Correction V: two-second proof evaluation evidence

The existing `FrozenContext.retrieve` uses a two-second runtime deadline for
the retrieval evaluation and preserves the absolute proof expiry. The W2-B
runner currently checks only ordered timestamps and the absolute expiry, not
the two-second duration. Do not use whole-process startup or lock acquisition
time as the proof measurement; the 90-second command watchdog covers those.

Measure the actual `FrozenContext.retrieve` or `FrozenContext.verify` call
inside the held owner lease, after collection/config/identity admission and
before release. Start immediately before the call and end in a `finally`
observer so success and refusal both have evidence. For ordinary read
observations using `service.retrieve` directly, measure that evaluation
inside the same lease. Keep the runtime's existing deadline check and record
the evaluation reason, owner/connection and exact proof/question/session/turn
identity, original expiry (where applicable), monotonic start/end and elapsed
time. An observer exception, missing end or invalid timestamps fails the case.

Require `0 <= end - start < 2.000s` for every tested read/proof evaluation,
and `start <= end < original_expiry` for actual proof issue/revalidation.
Retain the existing original 90-second absolute proof deadline for
B03/B05/B06; never reset it after mutation, removal or reimport. The old proof
must be verified before mutation and rejected for the frozen reason after it,
while unexpired, not because of timeout, session mismatch or a changed policy.
Retain the real returned context and exact record IDs/revisions. Fresh proofs
after changes remain distinct and separately labeled. Outer command cleanup
and timing remain checked regardless of evaluation result.

**Mapping impact:** S04.01/.03/.05/.07-.09/.12/.13, S13.05-host, B01, B03,
B04b, B05/B06, B09a/b, B10-B12 and every preparatory/normal read or proof call.
Pre-admission refusals such as `collection_busy`/`collection_not_ready` must
show *no* evaluation start rather than invent a zero-duration result. Retain
foreign-thread refusal and actual owner recovery controls. A timing overrun is
a failure, not justification to relax the two-second criterion.

## 6. Source review and bounded evidence qualification

Upon separate approval of implementation, touch only scoped W2-B adapters,
the executable mapping (revision 3), a new correction record and freeze. A
production source change is outside this proposal unless needed to preserve an
already required supported-path contract and separately reviewed first. Use
source parsing and executable inventory review without exercising the gate.

Freeze the following small standalone qualification controls as source mappings
for later explicit execution approval. They are not W2-B acceptance cases or
replacement evidence. Use isolated synthetic temporary fixtures, the same
ordinary interpreter and observer, no real data. No standalone run is
authorized now.

| ID | Control and required result |
| --- | --- |
| T01 | Construct valid opening/terminal/notice/close evidence with exact time joins; accept. |
| T02 | Missing/late notice, late cleanup, missing natural exit or capture, or forced stop: reject each independently. |
| T03 | Approved decision with late commit, stale challenge, or missing terminal: reject each; no authority grant. |
| P01 | Actual metadata and candidate-ID statements classified without protected-return credit. |
| P02 | Actual admitted source/record content access counted and correlated to exact policy and returned identity. |
| P03 | Unclassified SQL projection, alternative execution path or missing correlation: reject, never report P0. |
| P04 | Maintenance/database-copy and zero-row schema probes are distinguished from normal retrieval; denied and unknown IDs cannot receive admitted-lookup credit. |
| V01 | Exact in-budget proof evaluation and genuine unexpired result accepted. |
| V02 | Two-second boundary/overrun, missing end and mismatched expiry/identity rejected individually. |
| V03 | Real pre-admission refusal has no evaluation; a genuine evaluated rejection has joined start/end and unchanged old expiry. |

Freeze concrete stimuli and expected assertions before running any of these
controls. Pure synthetic timing-evidence edge tests may use fixed observation
values, but actual S04.02 and proof gate times must be real monotonic samples;
no simulated clock qualifies runtime timing. Do not re-execute W2-A.

## 7. Preservation and go/no-go

Current immutable review baseline:

| Item | SHA256 |
| --- | --- |
| W2-B matrix | `27d335b1ca1dd61eb26695c4530b1a78f59ee4360340df194a71564956842509` |
| Revision 2 executable mapping | `000b43258fd3288853af893e29bbc196bdb2db4475d822e55492485abbdd536c` |
| Revision 2 source freeze | `8265fbdf810cb4cea97596bd7c5c4c44b35179925edf4860ebc79da95380733b` |

Before changing shared source, archive and hash all 79 revision 2 frozen inputs
and the original freeze under a fresh historical directory. Preserve the already
archived 78 revision 1 and 77 W2-A inputs; never overwrite previous freezes.
Verify all 1,791 W2-A evidence hashes, accepted W1 evidence and nine spent R1
campaign ledgers before and after any subsequent authorized execution. Keep all
prior failed trials. No delete, reset, replay or production changes.

Decision points:

1. **Design review:** approve the scope and explicit S04.02 no-input substep;
   otherwise stop for a specific scope decision. This is the current checkpoint.
2. **Source review:** after separately approved implementation, review the new
   freeze, all 38 executable mappings, all ten standalone control mappings and
   retained hashes. If any of the three corrections is incomplete, report the
   gap and stop; no circular correction sequence.
3. **Evidence qualification:** only when separately authorized, execute the
   standalone controls once as frozen and stop on first failure. A failure
   must remain a failure; no retry or revision within that execution approval.
4. **Gate approval:** only after accepted source and qualification results,
   bind a new execution approval to the exact revised freeze and provide the
   two-window runbook. Run W2-B once, all 38 in original order, stop at first
   failure. No W2-C advance without separately accepted complete evidence.

No implementation or execution is performed as part of this contract. No
real documents, package build, key setup, activation, provider call or native
Hermes turn is authorized.
