# R2 W2: Local memory lifecycle and authority hardening

**Status:** W2-A accepted as a bounded 48/48 success; see the
[acceptance record](maya_r2_w2a_acceptance.md). W2-B Revision 4 accepted as a
bounded 38/38 success with ten standalone controls; see the
[W2-B acceptance record](maya_r2_w2b_acceptance.md). W2-C design only is authorized:
[interrupted operations, recovery and reconciliation](maya_r2_w2c_recovery_reconciliation_design.md).
No W2-A/W2-B rerun, W2-C implementation or execution, real data, package build,
key setup, activation or provider calls authorized. W1, W2-A and W2-B evidence are
frozen and preserved. Product remains trusted-runtime
Maya Standard, not AppContainer, same-user isolation or tamper-proof audit.

## 1. Outcome and boundaries

Demonstrate that an ordinary Windows owner can explicitly maintain a durable
business collection without losing provenance, widening permissions or
silently reopening uncertain state. Reuse the accepted Revision 6 approval
file, `SnapshotHost`, `Ownership`, `AdmissionJournal`, `R2BusinessMemory`,
`R2Store` and existing authorization gateway. No new runtime, policy engine,
database, supervisor, console reader or queue. Do not modify Hermes, its pin,
the W1 runner/artifacts/state or paid R1 history. Use fresh synthetic state
and the existing ordinary process lifecycle. Host-only tests, no model child,
receiver or provider transport for W2; a host-only ask means governed snapshot
retrieval and ownership observation, not inference. W3 qualifies restored
native turns and transport; W4 qualifies broad regressions and traceability.

## 2. Product workflow and authority

| Operation | Required contract |
| --- | --- |
| Initialize/enroll/bind | Fresh schema-3 unbound collection, independent pinned provisioning/administrative configuration, exact human-approved binding and consumed challenge; no request-made grant |
| Import | Explicit selected UTF-8 source, exact logical name, source hash/revision and per-chunk permissions; one atomic catalog/content/FTS transaction |
| Refresh | Explicit source and expected revision; no implicit reindex; replace relevant records atomically, invalidate old proofs; unchanged bytes are idempotent and do not advance revision |
| Remove | Explicit source and expected revision; tombstone with next revision, remove content/FTS from active retrieval; no secure-erasure claim, backups remain separate |
| Verify | Authorized maintenance read under owner lease; bounded redacted health/provenance and index consistency, no business alteration |
| Backup | Explicit approved target; consistent SQLite snapshot, integrity/provenance/manifest checks, unbound copy, no credentials or active approvals; atomic non-overwriting publication |
| Restore | Explicit approved backup and separate fresh target; verify exact manifest/DB and logical contents before publication; new collection ID, unbound, no inherited authority; separate enrollment and fresh binding before access |

Use exact grants for the requested actor, collection and operation; policy
creation/binding remains an independent host responsibility. Source import,
refresh, remove, backup and restore are explicit operator-authorized commands
under the bound policy, not inferred from document text or model output.
Show exact operation/source/expected revision/target in the reviewed fixture
command; do not invent an interactive approval requirement for every maintenance
operation beyond the existing contract. Binding and restored binding require
the actual human approval-file path. Negative approval tests use explicit
synthetic submissions to the existing adapter, never fabricate a human's
approval. Human product-path positive bind checks use the accepted two-window
procedure; clearly distinguish those from deterministic fault fixtures.

No V1/V2 relabeling, automatic migration, silent repair, overwrite, delete of
failed staging evidence or restart replay. Restore must not simply copy a
bound marker, owner identity or operation history into new authority. Restore
enrollment needs independent evidence of the exact published target, its new
ID, unbound marker, validated content and source backup identity; review
how to reuse the provisioning enrollment mechanism without pretending a
restore is an initialize receipt. Keep local administrative policy separate
from backup content and bind the new grant to the exact restored target.

## 3. Three implementation checkpoints (proposed)

| Batch | Mandatory historical mappings | Additional W2 controls |
| --- | --- | --- |
| W2-A Authority | S01.01-.19, S02.01-.07, S03.01-.11 (37) | A01-A06: file approval binding, duplicate, foreign, early, expiry/closure race and required consumption failure |
| W2-B Lifecycle/ownership | S04.01-.13 (13); S13.04, S13.06-.08 (4); host binding portion S13.05 | B01-B12 explicit lifecycle controls below |
| W2-C Durability/recovery | S05.01-.30 (30) | C01-C06 journal/reopen controls below |

This maps 84 complete original entries to W2 (37+17+30); S13.05 is split,
not counted as a passed original entry until W3 native restored turn passes.
The original 187-entry matrix remains historical obligations; W2-A and W2-B
now qualify 54 complete original entries, plus the host-only portion of
S13.05. Before each remaining batch
implementation, freeze the exact
executable mapping and expected branch-specific reason/effect/fixture hashes,
then review it separately. Preserve all accepted earlier results. Run only
the approved batch once, in order, stop first missing/failed observation.
Do not attempt all 84 in a new monolithic launcher. Positive/negative fault
fixtures remain isolated; earlier W1 state is read-only evidence.

### W2-A: authority and approval

The detailed frozen matrix has 37 original and six added logical controls,
expanded to 48 observations. Restored-unbound authority is tested using a
verified isolated fixture, not early restore implementation. Exact independent
actor/target/collection checks precede content access. The detailed matrix
governs variant order and evidence; the one executed mapping is accepted
and preserved. No further W2-A execution is authorized.

S01-S03 retain all original configuration, schema, scope, grant and approval
requirements. Replace console-specific stimuli with equivalent file-decision
stimuli: S03.01 actual human current challenge; .02 deny; .03 absent until
expiry; .04 submission before display; .05 previous nonce; .06-.09 changed
config/data/policy/cancel; .10 consumed replay; .11 independent fresh review
after expiry without old-file authority. No change to expected zero effects.
Retain 30-second binding window and bounded 90-second overall command;
the W09 notification/cleanup bounds apply to no-input model turns in W3.

Freeze distinct A controls: A01 exact challenge/display/decision digest join;
A02 duplicate concurrent submission, at most one publication/consumption;
A03 foreign run/command/target and rejected path redirection (each variant
separate in final matrix); A04 submission before display; A05 deadline or
cancel at publication boundary, no accepted late authority; A06 required
consumption or terminal persistence failure, zero binding. Use existing
approved source controls, but do not count unit-only passes as integrated
host evidence. Actual human binding may be limited to the positive workflow;
deterministic test-controlled negative submissions must be labeled synthetic.

### W2-B: lifecycle and independent ownership

Use ordered stable source/target/profile locks before any open/schema/read,
one owner thread through command, close before unlock, actual competing
ordinary processes for contention at named barriers. SQL is owner-only.
Observe lock and file handles, no API send or native inference. Retain S04
all lifecycle/foreign-lease/lock contention/open/close fault controls. S04.13
unresolved close blocks subsequent operation, do not qualify forced cleanup.
Do not introduce a Job Object or supervisor-issued authority token.

| ID | Synthetic stimulus and expected effect |
| --- | --- |
| B01 | Import Acme and Beacon: two distinct logical IDs, hashes, revision 1, exact FTS and contents |
| B02 | Identical import: no new logical commit or revision |
| B03 | Refresh Acme from 30 to 45 days with correct expected revision: one commit, revision 2, old chunks/proof absent or rejected |
| B04 | Stale refresh and changed-content import: zero commits, unchanged prior snapshot |
| B05 | Remove Beacon at current revision: one tombstone commit, no active text/record/FTS recall |
| B06 | Correct reimport after tombstone: next revision and new active proof; stale expected revision refused |
| B07 | Invalid UTF-8, oversize, traversal/redirected path and unapproved source: no mutation (separate variants) |
| B08 | Unauthorized old-chunk deletion/new-chunk remember and source operation: no mutation (separate variants) |
| B09 | Distinct names with identical text, and multichunk source: exact independent IDs and offsets, no collisions |
| B10 | Authorized verify and snapshot readback after restart: no logical writes, equality and no implicit learning |
| B11 | Backup/restore to fresh target: original unchanged, manifest/hash/FTS equality, distinct restored ID and unbound state; old granting scope refused |
| B12 | Separate restore enrollment and actual fresh human bind; governed host-only read proves restored bytes, then close; W3 must qualify native turn |

B fixture exact contents: Acme `Acme PO1042: payment within 30 days of invoice.`
and Beacon `Beacon PO2001: delivery within 7 calendar days of confirmation.`
with replacement Acme `Acme PO1042: payment within 45 days of invoice.`
and a dedicated denied synthetic marker from the original matrix. UTF-8,
no newline. Freeze exact revision transitions, IDs, source/chunk hashes,
offsets and expected catalog/FTS before execution; independently generate
expected values from the frozen extractor contract. Negative cases use
isolated state, not an already failed collection. B07/B08 variants and
multichunk corpus sizes must be frozen in the detailed executable matrix.

### W2-C: durable operation facts and recovery

The detailed [W2-C revision 2 design](maya_r2_w2c_recovery_reconciliation_design.md)
includes the five approved clarifications. The [94-observation matrix](maya_r2_w2c_acceptance_matrix.md)
is frozen for review, not approval of code or execution.

Retain S05.01-.30 exactly by effect and named fault boundary. Reuse existing
started/closed records and SQLite pending row; no separate parallel journal.
Current ordinary-mode admission checks started/closed shape, not an external
supervisor receipt: review the post-close readback ambiguity explicitly.
Required outcome is fail-closed on missing/mismatched terminal evidence or
uncertain acknowledgement even when the pending row disappeared. Design a
local durable completion/readback protocol within the existing journal, with
independent reopen validation of matching terminal, receipt (when required),
operation ID and affected target set. Do not treat a mere closed filename or
SQL row deletion as proof of successful completion. No automated repair.

Additional C controls: C01 missing/malformed started/closed or terminal
record; C02 duplicate or foreign operation/target/actor/pin record; C03
committed pending deletion followed by readback failure, independent reopen
refused; C04 target publication committed but source/target journal closure
incomplete, both affected targets refuse access; C05 independent reopen after
healthy acknowledged mutation and exact terminal readback; C06 preserve known
commit despite report failure and refuse replay. Freeze separate fault variants
and actual observations (including when fault deliberately leaves facts
uncertain). These extend, not waive, S05 controls.

## 4. Evidence, timing and decisions

For every operation record exact permitted effect counts, independent logical
catalog/content/FTS and provenance readback, pending state, authority marker,
operation/terminal/receipt joins, process/lock/DB lifecycle. For denied cases
prove no protected content lookup before authorization and zero unintended
writes or publications. For faults distinguish no effect, observed committed
effect and uncertain effect; retain evidence even if final report fails.
Do not infer rollback or repeat mutation. No raw prompts, secrets or denied
content in ordinary logs; synthetic inspection evidence separately identified.
Use existing bounded proof/approval/overall authority deadlines. Freeze
fault-specific timing in each reviewed batch; no relaxation of existing
30-second review or 90-second host watchdog. No qualification of indefinitely
blocked I/O or compromised same-user processes.

Decision points: DP-A authority must pass before B; DP-B healthy lifecycle and
ownership must pass before C; DP-C reopen/fault evidence must pass before W3
design. Each requires explicit review/acceptance. One initial implementation
and one reviewed corrective cycle per obstacle; otherwise stop for scope
decision. Do not repeat historical diagnostic loops. If recovery semantics
cannot be reliably established, defer that maintenance capability explicitly
with product-scope approval rather than advertise unsafe recovery. W2 success
is not R2 acceptance; no real documents, API calls, packaging or commercial
release until their separate gates.
