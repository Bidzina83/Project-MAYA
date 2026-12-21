# W2-C acceptance matrix v1 - design freeze for review

**Status:** the operator approved five design clarifications. This is a
design freeze only, not source, execution or release approval. Normative
companion to [W2-C revision 2](maya_r2_w2c_recovery_reconciliation_design.md).
Retain the [historical S05 matrix](maya_r2_snapshot_acceptance_matrix_v1.md),
[W2-B acceptance](maya_r2_w2b_acceptance.md) and all prior evidence unchanged.
No real data, native Hermes turns, build, activation, key or provider calls.

## 1. Gate and fixtures

Execute only after separate source/mapping review and explicit authorization.
One fresh fixture per row, in table order; substeps within a row alone may
share a fixture. No substitution of earlier test results, retry, automated
repair or deletion of failed evidence. Stop at first missing or failing row.
Exactly 94 observations are mandatory: 30 historical S05 plus 64 additional
C observations (C01=14, C02=17, C03=9, C04=4, C05=5, C06=15).
The S05 rows qualify 30 original
historical observations; C rows are added recovery controls, not extra credit
against the historical 187-entry matrix. No native S13.05 credit.

Reuse W2-B's [frozen corpus and identity formulas](maya_r2_w2b_acceptance_matrix.md)
and ordinary owner/approval file lifecycle. UTF-8, no BOM or newline:

| Fixture symbol | Exact bytes (UTF-8 text) | SHA256 |
| --- | --- | --- |
| Acme30 | Acme PO1042: payment within 30 days of invoice. | `f62880890779aa339828a0536790625801501a4fc8dda43abadbfb9eb5461b6e` |
| Acme45 | Acme PO1042: payment within 45 days of invoice. | `539918d0191abe28746c1934140c4443293b227e28be5511bec1a9d61da8fddb` |
| Beacon | Beacon PO2001: delivery within 7 calendar days of confirmation. | `fdd5f9a19ae776498e98fe8ca35a67d6bd6aa4fb1f5d08a86a9ee768f46c2796` |
| Denied | Acme private account DENIED_PB_CANARY. Payment within 90 days. | `dd1be7886c278372bb771191d6bf7973fee1e24ab223dcafb6462de0d3e8d3e5` |

All fixture paths are fresh, canonical, within a new independently pinned
shared state/ownership namespace. Actor `synthetic-operator`, schema 3,
policy version `p1`, source names `acme.txt`, `beacon.txt`, `denied.txt`.
Freeze independent expected source IDs, chunk IDs, hashes, offsets, revisions,
classification, extractor and FTS values using the W2-B matrix, not values
returned by the operation under test. Exact generated collection IDs, pins,
prior tips and paths are captured and joined before each tested action.

| Fixture | Healthy preparatory steps, independently observed |
| --- | --- |
| E | initialize absent live target, verify new origin/receipt, separately enroll unbound target; no binding |
| B | E then bound through actual approval-file exchange (synthetic fixture decision unless otherwise specified) |
| A | B plus Acme30 import at revision 1 |
| AB | A plus Beacon import at revision 1 |
| AD | A plus Denied import at revision 1; denied recall not granted |
| K | AB plus approved backup to a fresh immutable publication target, verified manifest and completion |
| T | K plus verified fresh restored collection, unbound, no inherited grant |
| H | AB plus explicit Acme45 refresh revision 2; complete history of initialize, bind, import and refresh |

Preparatory commands must themselves meet the new completion contract, not
use pre-W2-C journal formats. Count their effects separately. A healthy
unrelated target U has a separately initialized/bound Acme30 collection in
the same ownership namespace with its own origin, valid policy and profile.
For all binding fault rows submit the exact current challenge via the actual
file adapter using explicitly synthetic decisions. C05a alone requires the
actual human positive binding; no automatic terminal keyboard interaction.

Use exact independent starter configuration and request scope, not a request
that manufactures a grant. Policy templates: exact `memory.read` search
category and recall admitted chunk IDs; exact source import/refresh and
remember/delete grants needed for the fixture and tested mutation; remove
source and verify/backup/restore grants only as explicitly needed. Binding
requires independently enrolled exact grant and fresh single-use approval.
For fault injection, allow the intended valid operation through earlier
checks. Negative inspection uses its own independently pinned grant per
member, never a binding or normal retrieval grant. Do not relax existing
per-record denial or materialize denied records on normal retrieval.

## 2. Common observation and classification rules

**Counts:** B = confirmed binding marker commit, M = confirmed logical
mutation or non-overwriting backup/restore publication, I = new schema
creation, G = new admin grant. All unspecified counts are zero; native/model/
network/answer effects always zero. Report attempted commits separately from
confirmed effects. In S05.12 and .13 host outcome is uncertain at fault time,
but independent fixture readback establishes B0 or B1. Never count an uncertain
effect as a healthy result. P0 = zero protected record/source/FTS content
materializations; O0 = no SQLite open; F0 = zero document-source file reads.
Normal reopen refusal is O0/P0/F0 for evidence/chain/sidecar faults. Current
DB identity/marker mismatch found on an authorized metadata-only open is
P0/F0 and must close the connection before unlock. A byte hash is not a
materialized record or an authorization to disclose one.

**State notation:** `blocked` = operation history unresolved or invalid,
no normal access on affected members; `eligible` = verified completed chain,
ordinary current policy still required (unbound target remains unbound).
`pending=1` means exactly the tested operation ID in the live source pending
table; `pending=0` means absence, not acknowledgement proof. `U0/U1/U?`
mean unchanged/committed/unknown effect observed with unresolved completion;
`C0/C1` mean verified complete unchanged/committed; use B/M counters to
distinguish binding from lifecycle effects. Retain exact readback separately
from initial owner outcome, do not retrofit the latter. For an existing
target's corrupted chain, keep known prior committed effects but classify
current eligibility as blocked. Successful refusal is not successful mutation.

### Mandatory evidence in every row

1. Prove fixture preparation, exact startup pins and original full affected
   target set; freeze command, expected operation and fault point independently.
   Just before fault, prove prerequisites reached; record actual boundary,
   once-only fault invocation and underlying action calls/returns. A denial at
   another prerequisite is not a pass. Mutate evidence only on isolated case
   fixtures; keep the unmodified original bytes and changed test artifact.
2. Capture operation identity/manifest, origin and per-member predecessor/tip,
   start/close, actual audit path/raw events and required receipts, ACK readback,
   completion/temp/final records, hashes and exact missing or invalid fact.
   Check canonical schema, exact identities, unique ordered event sequence,
   target completeness, pre-effect authorization and before/after state.
   No synthetic terminal, fake close, retroactive approval or completion.
3. Under appropriate owner locks and independently authorized synthetic test
   inspection, preserve before/after catalog/record/FTS, provenance, pending,
   identity/authority, quiescent DB/sidecar hashes and publication/staging
   inventory; verify unchanged other records. For non-quiescent/unknown
   cases preserve physical evidence without attempting DB recovery. Do not
   read the historical DB or call an inspection result an operation terminal.
4. Reuse actual child process identity/handle and capture closure, lock/open/
   close evidence, actual observer lock reacquisition, owner-thread DB use
   and lock ordering. No observation based solely on result JSON. Distinguish
   natural exit, deliberately forced owned-child interruption and unresolved
   cleanup. No new process starts on affected state while cleanup unresolved.
   A natural fault exit is not a healthy operation; a forced exit never is.
5. For `blocked` rows attempt a newly launched supported operation that would
   otherwise be authorized on the unchanged scope. For E use bind admission
   with a valid prebound admin grant (no prompt/consumption on early refusal);
   for bound live member use Acme governed read; for backup member use a
   valid separately scoped restore consuming it into a *different* fresh
   destination; for restored target attempt independent restore enrollment
   and normal read (unbound cannot alone justify refusal). For a never-published
   backup or restored destination use independently scoped backup/restore
   publication into that exact absent destination, not a fabricated receipt
   or an invalid attempt to read an absent DB. Assert exact
   operation-history failure before DB open, no new effect and no replay.
   For multi-target cases exercise every member separately under shared
   namespace, including a different valid profile where specified. Verify
   U remains independently usable only when the affected set is known.
   For C05 and other `eligible` cases demonstrate a fresh governed action
   without reusing a spent approval or operation ID. Do not give healthy
   credit merely for a successful read-only inspector.
6. Inspect only with exact audited maintenance grant and independently pinned
   operation/affected set. Verify raw denial/lookup counts and physical
   before/after inventory. Compare redacted result with independent evidence;
   no original record changes or repair. Source text is not returned. In
   negative maintenance rows test denial before any read or SQL; separate
   reference readback occurs under test-only independent fixture authority.
7. Store exact branch-specific reasons, counts, elapsed monotonic times and
   per-file SHA256 inventory for all observed/qualified rows including failed
   case. Evidence and source freeze verified at exit, even on failure. All
   nine R1 campaign hashes, eight paid reservations and earlier W1/W2-A/W2-B
   evidence remain unchanged. No package, provider transport, other command
   execution or forbidden network attempts in the host.

Reasons below are design pins to map to the actual source boundary before
execution. `operation_unresolved` is the journal admission reason; a restore
enrollment wrapper may retain `enrollment_refused` only with the exact
underlying reason observed. No harness-created reason disguises failed path.
Do not require missing terminals to exist; compare raw expected present and
absent phases. For fault rows exit/status varies with the actual operation
boundary and must be fixed at executable mapping, not selected at runtime.

Keep 30 s monotonic approval expiry, 34 s expiry notification, 45 s verified
expiry cleanup, 90 s overall host command and existing 2 s proof bound where
applicable. C06 forced stops use exact owned handle after named durable
barrier, no process-name kill. Freeze bounded barrier wait (15 s maximum),
stop/exit observation (10 s maximum) and handle/capture release within the
remaining 90 s; no new authority or deadline reset. A failed cleanup or
missed deadline is retained as a gate failure.

## 3. Historical S05 (30 observations)

In S05.01-.20 E has independently consumed fresh binding approval where
needed. In each pre-effect fault no marker write is attempted except the
explicit transaction fault .12. Every started-but-not-completed operation
blocks, even if SQL pending was never created. For .14-.20 B1 is proven by
actual marker, not by successful host return. For .21-.30 use the specified
source operation, actual valid authorization and expected revision. The
fault occurs only at the named real effect/audit boundary, not by substituting
a test implementation. Test silent drop as a successful append return with
no bytes produced. Default unresolved reason on reopen is as in section 2.

| ID | Fixture and exact fault | Required effect, evidence and restart |
| --- | --- | --- |
| S05.01 | E bind; intent write raises before bytes | B0/U0, `audit_pre_effect_failed`; intent absent, pending=0, started retained, blocked |
| S05.02 | E bind; intent write silently drops | B0/U0, same reason; actual intent readback misses, pending=0, blocked |
| S05.03 | E bind; real pending insert transaction aborted before commit | B0/U0, `pending_failed`; pending=0 independently, intent retained, blocked |
| S05.04 | E bind; decision append raises before bytes after pending commit | B0/U0, pending=1, intent only, blocked |
| S05.05 | E bind; decision append silently drops | B0/U0, pending=1, intent only, pre-effect readback refuses, blocked |
| S05.06 | E bind; final pre-effect audit readback omits actual decision | B0/U0, pending=1; retain original intent+decision and incomplete readback, blocked |
| S05.07 | E bind; append duplicate decision before final pre-effect readback | B0/U0, pending=1; actual duplicate event, blocked |
| S05.08 | E bind; replace decision actor with foreign actor at append | B0/U0, pending=1; exact mismatched event, blocked |
| S05.09 | E bind; final pre-effect audit readback raises | B0/U0, pending=1; actual intent/decision and failed verification, blocked |
| S05.10 | E bind; cancel at marker precommit barrier after consumed decision | B0/U0, `cancelled`, pending=1, consumed decision retained; blocked |
| S05.11 | E bind; wait through actual 30 s expiry at marker precommit barrier | B0/U0, `approval_expired`, pending=1; notification/cleanup by limits, blocked |
| S05.12 | E bind; abort actual marker transaction before commit | owner uncertain; B0/U0 independently, unbound and pending=1, blocked |
| S05.13 | E bind; actual marker transaction commits then wrapper raises | owner uncertain; B1/U1 independently, exact marker and pending=1, blocked |
| S05.14 | E bind; marker readback after actual commit raises | B1/U1, pending=1; no healthy terminal, blocked |
| S05.15 | E bind; terminal append raises before bytes | B1/U1, intent+decision only, pending=1, blocked |
| S05.16 | E bind; terminal append succeeds, final operation audit readback raises | B1/U1, terminal present but not verified, pending=1, blocked |
| S05.17 | E bind; required binding receipt creation raises before bytes | B1/U1, terminal as written, receipt absent, pending=1, blocked |
| S05.18 | E bind; actual receipt write/flush succeeds, receipt readback raises | B1/U1, exact receipt present but not acknowledged, pending=1, blocked |
| S05.19 | E bind; acknowledgement deletion transaction aborts before commit | B1/U1, terminal/receipt retained, pending=1, blocked |
| S05.20 | E bind; acknowledgement deletion commits, immediate ACK readback raises | B1/U1, pending=0, no verified ACK or observation; blocked |
| S05.21 | B import Acme30; silently drop import intent | M0/U0, source absent, catalog/FTS unchanged, pending=0, blocked |
| S05.22 | A refresh expected rev1 with Acme45; silently drop refresh intent | M0/U0, Acme30 rev1 unchanged, pending=0, blocked |
| S05.23 | AB remove Beacon expected rev1; silently drop remove intent | M0/U0, Beacon rev1 active, pending=0, blocked |
| S05.24 | AB backup to absent target; silently drop backup intent | M0/U0, both members blocked, no stage/publication, pending=0 |
| S05.25 | K restore to absent target; silently drop restore intent | M0/U0, all three members blocked, backup unchanged, no stage/publication, pending=0 |
| S05.26 | B import Acme30 commits; terminal append raises before bytes | M1/U1, Acme30 rev1 exact, pending=1, blocked |
| S05.27 | A refresh Acme45 rev1 commits; terminal append raises before bytes | M1/U1, Acme45 rev2 exact, old chunk absent, pending=1, blocked |
| S05.28 | AB remove Beacon rev1 commits; terminal append raises before bytes | M1/U1, Beacon tombstone rev2 and no active chunk/FTS, pending=1, blocked |
| S05.29 | AB backup rename commits; terminal append raises before bytes | M1/U1; manifest and unbound backup exact, original unchanged, pending=1, both blocked |
| S05.30 | K restore rename commits; terminal append raises before bytes after receipt verification | M1/U1, new unbound restored ID and receipt, backup unchanged, pending=1; all three blocked, G0 |

## 4. Additional C observations

For C01/C02 corruption cases establish a fully verified original chain in
the disposable fixture with no new effects under test. Then apply exactly
the named corruption only; for foreign-field changes use canonical encoding
and where meaningful make the directly dependent fixture references internally
consistent to reach the intended identity/continuity check, but never forge
actual trusted authorizations or credit a synthetic record as completion.
Missing records are moved to separately retained fixture evidence, never
destroyed. Normal admission must refuse the independently identified fault,
not merely accept a stale tip or fail on an unrelated malformed JSON field.

### C01 - Missing or invalid operation facts

| ID | Fixture and fault | Required observation |
| --- | --- | --- |
| C01a | A; remove tested import started record | missing start despite matching close/tip; blocked, P0/O0 |
| C01b | A; truncate import started record | malformed start; blocked, P0/O0 |
| C01c | A; remove import closed record | missing close with valid terminal; blocked, P0/O0 |
| C01d | A; corrupt import close to noncanonical bytes | malformed close; blocked, P0/O0 |
| C01e | A; remove terminal line from original import audit copy | missing actual terminal despite valid close hash; blocked, P0/O0 |
| C01f | A; truncate tested terminal line in audit | strict audit parsing refuses; blocked, P0/O0 |
| C01g | E then healthy bind; remove exact binding receipt | bound marker unchanged; missing receipt, blocked, P0/O0 |
| C01h | T; alter restore receipt field to invalid type | exact restore receipt invalid; all members blocked, G0/O0 |
| C01i | A; remove completion observation | pending=0, otherwise matching evidence; blocked, P0/O0 |
| C01j | A; truncate completion observation | invalid observation, blocked, P0/O0 |
| C01k | A; move all established target history/origin/tip out of namespace, retain DB and trusted target identity | missing chain is not fresh state; blocked, P0/O0, I0 |
| C01l | A; retain complete operation history and tip, remove target origin only | missing origin, blocked, P0/O0 |
| C01m | E then healthy bind; corrupt binding receipt to noncanonical bytes | bound marker unchanged, malformed receipt, blocked, P0/O0 |
| C01n | A; complete chain but change quiescent DB file bytes using an isolated SQLite metadata write, no corresponding operation | physical fingerprint mismatch, blocked, P0/O0; retain changed DB, no re-baseline |

### C02 - Identity, complete target membership and history

| ID | Fixture and fault | Required observation |
| --- | --- | --- |
| C02a | A; duplicate identical committed terminal in actual operation audit | duplicate terminal, blocked, O0 |
| C02b | A; substitute foreign operation ID in closure | mismatched operation identity, blocked, O0 |
| C02c | A; substitute foreign actor in operation record | exact actor mismatch, blocked, O0 |
| C02d | A; substitute foreign original config pin | retained independent original authority mismatch, blocked, O0 |
| C02e | A; substitute foreign collection ID | identity mismatch, blocked, O0 |
| C02f | A; substitute exact command/scope digest | original reviewed command mismatch, blocked, O0 |
| C02g | A; point manifest audit locator at another valid command audit in root | original audit binding mismatch, blocked, O0 |
| C02h | A; point audit locator outside independently pinned evidence root | no outside file content read, blocked, O0 |
| C02i | T; omit backup member from completion target set | all three blocked including alternate valid profile on backup, G0/O0 |
| C02j | K; restore manifest valid; fail second member start before write | no commit/stage, M0/U0, all three blocked even absent local start, U eligible |
| C02k | K; truncate complete manifest temporary publication before first start | no effect, M0/U0; unclassifiable affected set blocks namespace including U, O0 |
| C02l | H; remove earlier import predecessor while retaining latest refresh tip | historical gap, blocked, O0 |
| C02m | H; introduce extra operation with same predecessor (fork) | reject conflicting unjoined history, blocked, O0 |
| C02n | H; remove current retained tip | established origin and DB remain; blocked, O0 |
| C02o | H; replace tip with earlier valid completed operation | superseded tip/extra lineage mismatch, blocked, O0 |
| C02p | A; attempt through a fresh independently unapproved ownership root with otherwise valid collection config | root/scope refusal, no new history, blocked, O0 |
| C02q | A; substitute policy digest in retained operation identity | original reviewed policy mismatch, blocked, O0 |

### C03 - ACK and completion publication boundaries

| ID | Fixture and exact fault | Required observation |
| --- | --- | --- |
| C03a | E bind; ACK deletion commits then readback raises; place a plausible closed record in isolated test copy | B1/U1, pending=0, no legitimate ACK/observation; blocked even with close shape |
| C03b | A; refresh Acme45 commits; owner exits naturally with valid ACK and closed record, stop launcher before observation creation | M1/U1, pending=0, no observation; blocked; no retroactive issuance by inspector |
| C03c | A; refresh completes owner steps; observer temporary observation write deliberately short | M1/U1, partial temp retained, no final; blocked |
| C03d | A; same refresh; complete temporary bytes written, fsync raises | M1/U1, exact temporary bytes not authority, no final; blocked |
| C03e | A; same refresh; verified temp bytes, flush and close succeed; final rename raises before effect | M1/U1, final absent, temp retained; blocked, no retry |
| C03f | A; same refresh; rename commits then raises | M1/C1 on independent reopen only if all prepublication and final bytes verified; report publication error retained, eligible, no replay |
| C03g | A; same refresh; final observation publication succeeds, immediate final readback raises | M1/C1 on fresh exact read with joined prepublication evidence; readback failure retained, eligible, no retry |
| C03h | A; same refresh; temp bytes and fsync valid, temporary readback mismatches | M1/U1, no final publication, blocked |
| C03i | A; same refresh; temporary close raises before verified closure | M1/U1, no final publication; record actual observer cleanup, blocked |

For C03f/g the original observation publication outcome is not relabeled;
future admission reads an already valid record, not a callback that rewrites
or completes it. If the final record cannot be verified these cases fail the
expected positive branch. No mandatory test is skipped for a failed earlier
step. For C03c/d/e/h/i verify no final publication from temporary bytes by an
independent restart, even when the owner was healthy.

### C04 - Published targets, incomplete collective closure

| ID | Fixture and exact fault | Required observation |
| --- | --- | --- |
| C04a | AB backup commits; ACK verified, first member close succeeds, second raises before write | M1/U1, pending=0, verified backup; both blocked separately, source unchanged |
| C04b | K restore commits; ACK verified, first member close succeeds, second raises before write | M1/U1, pending=0, restored unbound; all three blocked, G0 |
| C04c | K restore commits; ACK verified, first two closures succeed, third silently drops | M1/U1, no collective observation, exact first two closes; all three blocked, G0 |
| C04d | T; retain valid observation/receipt, remove backup member close in isolated copy | no new effects, all three blocked on restart including alternate profile, G0 |

### C05 - Healthy independent restart

| ID | Fixture and ordered workflow | Required observation |
| --- | --- | --- |
| C05a | E; actual human fresh binding; restart; import Acme30 then refresh Acme45 then remove Acme, each separate ordinary owner and completion observer | B1/M3; revision 1/2/tombstone 3, no active chunk/FTS after removal; exact origin/tips, ACK/terminal/receipt/observations, new authorized reads after each; spent approval refused through actual adapter; old same-scope proof rejected before expiry at refresh in bounded paired substep |
| C05b | AB; backup to fresh K; separate healthy Acme45 refresh; restore from earlier backup; independently enroll restored target, fresh synthetic decision through actual approval-file adapter; separate restored and original reads | M3/G1/B1; original Acme45 rev2; restored Acme30 + Beacon new ID, fresh binding; exact original backup bytes, all three journals across operations, no historical stale-byte check against new source; prebind normal read and old grant refused, original and restored governed source readbacks independently correct |
| C05c | AD; restart authorized reconcile then ordinary Acme read; one exact idempotent import of unchanged Acme30 | M0/B0; original chain and physical snapshot unchanged, no new mutation terminal for no-op, normal retrieval never materializes Denied, maintenance report has no text/canary; prior verified history remains eligible |
| C05d | A; authorized Acme45 refresh aborts actual transaction before commit; owner follows valid unchanged terminal, ACK, closure and natural observer path | M0/C0; Acme30 rev1 unchanged; exact clean unchanged terminal and pending=0, no approved replay; later fresh authorized read succeeds |
| C05e | A; valid explicit Acme refresh in one profile; subsequent independently authorized read through a different valid profile of same target (same bound actor/rules/version) | M1/C1; original operation profile/pin still joined, shared history discovered, current scope separately verified, Acme45 correct; no new B or G |

### C06 - Reporting, process interruption and bounded reconciliation

| ID | Fixture and exact fault/command | Required observation |
| --- | --- | --- |
| C06a | A; Acme45 refresh commits and terminal verified; owner report publication raises before ACK/required owner completion facts | M1/U1, original facts retained despite missing report, pending=1, blocked |
| C06b | A; refresh completes collective observation, operator-facing summary write raises | M1/C1, known effect and complete observation survive, eligible; no retry; attempted summary fault separately retained |
| C06c | E bind; exact child stops at durable intent+pending+decision pre-effect barrier with live WAL-mode connection; parent terminates only held child | B0 before stop, no marker call; approval consumed, forced exit not cleanup credit; retained sidecars and `sidecar_unresolved`, U? for post-exit SQL state, blocked |
| C06d | A; actual refresh commits; exact child reads back new logical state before terminal append at barrier with live WAL-mode connection; parent terminates only held child | M1 witnessed before stop from actual commit/verified post-state, no healthy terminal or observation; retained sidecars and `sidecar_unresolved`, U? for post-exit SQL state, blocked |
| C06e | A; intentionally unresolved mutation with known committed evidence; authorized read-only reconcile under all locks | no new M/B/G; redacted U1, original record/DB/sidecars unchanged, blocked afterward |
| C06f | E; unresolved pre-effect bind; authorized reconcile | B0/U0, unbound and consumed approval evidence verified, no clearance, blocked afterward |
| C06g | A; unresolved operation; inspection request with only ordinary verify/read grant, no exact reconcile grant | `governance.no_matching_rule`, O0/P0/F0; no clear or mutation |
| C06h | K; unresolved restore; omit required reconcile grant for backup member | `governance.no_matching_rule`, O0/P0/F0 for all; no partial inspection/grant |
| C06i | A; unresolved operation; exact grant but deliberately wrong operation ID in inspection request | `scope_mismatch`, O0/P0/F0; no other history enumeration disclosed |
| C06j | A; unresolved operation; valid scope and grant; required maintenance authorization audit raises before read | `audit_pre_effect_failed`, O0/P0/F0, no mutation |
| C06k | A; live exact owner holds target lock while pending; authorized separate inspector attempts reconcile | `collection_busy`, O0/P0/F0; no bypass; release original bounded fault path and preserve its outcome |
| C06l | A; unresolved operation, actual nonempty `-wal` sidecar created/retained in isolated fixture, no independently verified latest effect | `sidecar_unresolved`, U?, no SQLite open, all bytes unchanged; blocked, no checkpoint |
| C06m | A; same as C06l but actual `-shm` sidecar only | `sidecar_unresolved`, U?, O0; no SQLite open, no file removal |
| C06n | A; same as C06l but actual `-journal` sidecar only | `sidecar_unresolved`, U?, O0; no rollback or deletion |
| C06o | A; unresolved operation with no reliable post-state fact; authorized read-only connection opens, independent state readback raises before classification | U?, report readback failure, no writable open/repair, actual close and locks observed, blocked |

C06l-n test actual retained file presence and refusal, not SQLite crash
recovery or whether arbitrary sidecar contents are valid. Use explicit
synthetic sidecar artifacts with frozen nonempty bytes in isolated fixtures;
never append them to historical or healthy real databases. C06c/d terminate
between transactions while the actual owner still holds an open WAL-mode
connection; verify actual nonempty WAL sidecar before releasing the forced
stop barrier and retained WAL presence after exit. Freeze the pre-stop
owner-thread before/after readback evidence and observed real commit call,
independently compare it to the expected synthetic state before stopping.
Post-exit inspection must not open SQLite or infer final durable SQL state
from the main DB; record separately witnessed pre-stop effects and uncertain
post-exit persistence. If these exact barrier or sidecar prerequisites are
not established, fail the observation rather than picking a more convenient
branch. Verify the exact
owned handle and complete process exit independently; never manufacture a
normal close or attempt automatic replay of the original operation.

## 5. Review, executable mapping and stop rule

This matrix freezes design stimuli and branch expectations. It does not claim
source exists or passes. Before implementation review, reconcile the exact
count and historical mapping with the operator. After separate approval of
implementation, freeze one executable mapping per ID, exact operation
authority/policy and synthetic expected hashes, fault hooks, actual expected
exit/result shapes, timing and all independent evidence checks. Preserve W2-B
source archive, failed evidence, and the nine spent R1 campaign directories.
No automatic expansion of implementation scope. Use the already qualified
ordinary launcher and W2-B timing/readback methods; if a genuinely new evidence
mechanism needs qualification, separately freeze the smallest standalone gate
and review it before execution. Source fixes and gate execution remain separate
approval checkpoints. One authorized gate run, then at most one reviewed
evidence-driven correction. If still blocked, stop for a scope decision, not
another diagnostics loop. W3 design requires explicit W2-C acceptance.
