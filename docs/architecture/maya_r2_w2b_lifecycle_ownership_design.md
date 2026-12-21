# W2-B: Business memory lifecycle and independent ownership

**Status:** design only; four review clarifications approved and the
[38-observation acceptance matrix](maya_r2_w2b_acceptance_matrix.md) frozen
for review. W2-A is accepted (48/48);
[acceptance record](maya_r2_w2a_acceptance.md). DP-A permits this design,
not implementation or execution. W2-C, W3, W4 and production remain blocked.
No real data, native Hermes launches, provider transport, package builds,
credentials or activation. Preserve all previous evidence and nine spent R1
campaigns/eight reservations. This is trusted-runtime Standard, not same-user
isolation, tamper-proof audit, secure erasure or crash-recovery qualification.

## 1. Objective and reuse

Establish the complete local lifecycle of a deliberately selected business
document: initialize, independently enroll and bind, explicitly import,
retrieve, refresh, remove, verify, back up, restore to a different collection,
independently enroll and freshly bind it, then retrieve after restart. Add
independent ownership and negative cases without starting a native model turn.
The product retains one canonical SQLite store and authorization gateway.

Reuse the W2-A ordinary process and approval-file lifecycle, `SnapshotHost`,
`Ownership`, `AdmissionJournal`, `R2BusinessMemory`, `R2Store`, `FrozenContext`,
`GovernedMemoryRetriever` and `DurablePilotAudit`. Do not clone their semantics
into a test implementation, change the accepted W2-A runner or source freeze,
restart the old supervisor/queue experiment, introduce a new database or
qualify a mock. A new W2-B harness and narrowly scoped source changes require
review; historical source bytes and artifacts stay preserved. The host-only
read path exercises governed persisted records and proof verification.

## 2. Implementation contracts to establish

| Component | Current relevant behavior | W2-B requirement |
| --- | --- | --- |
| `R2BusinessMemory.mutate` | source authorization, revision check, explicit read, per-record delete/remember, atomic replacement | Prove exact granted operation, unchanged versus committed results and independent logical/FTS equality. Preserve existing revision semantics. |
| `SnapshotHost.collection` / `Ownership.acquire` | sorted profile and target locks, one owner, close before unlock | One ordinary host process per command; use same canonical lock identities for independent contenders; observe actual lock/open/close order and foreign lease rejection. |
| `R2BusinessMemory.backup` / `restore` | staged snapshot, manifest, unbound copy, new restored ID, publication journal | Verify exact source/backup/destination and staged handles under the correct held locks. Read-only reopened snapshot and explicitly fresh destination. |
| `enroll_collection` | requires initialize receipt and audit | Add a reviewed restore-specific receipt/enrollment route within existing authority mechanism; do not accept an initialize/source receipt for restored data. |
| `AdmissionJournal` | ordinary mode checks started/closed shape; pre-effect and terminal readback | Verify healthy operation/target joins here; retain unresolved close evidence. Broader uncertain-effect recovery and durable reopen validation belong to W2-C. |

Existing methods are implementation inputs, not qualifications. In particular,
backup/restore currently open staging/backup databases directly with `R2Store`;
design the smallest owner-aware adaptation to cover their physical handles
without introducing another lock authority. Restore must not silently rely on
legacy standalone service ownership. The test for foreign verify/backup must
exercise the supported path, reject before protected access, and not acquire a
different sidecar lock to manufacture authority.

### Identity and explicit operation authority

Prepare independent pinned admin and prospective policy outside command bytes,
as in W2-A. Startup carries actor, profile, allowed parent, canonical collection
path/ID and reviewed policy pin; constrain approved document names and exact
backup/restore destinations in host-owned command authority. Command supplies
only operation, logical name, expected revision and target from that inventory.
Treat `collection` maintenance policy target as collection-scoped by the
existing binding (path/ID/actor/rules/version), not a global wildcard.
Require exact named import/refresh/remove, exact old-chunk delete and exact
new-chunk remember, exact recall IDs, category search, and only the named
verify/backup/restore grants for each fixture. First-match deny cases omit or
deny exactly one intended grant; other prerequisites remain valid. Review
complete binding scope with actual human approval; deterministic fixture-only
binding setup must be labeled synthetic and use the same approved file adapter.
No automatic grants from restored contents, model output or command input.

### State transitions and proofs

| Operation | Expected effect |
| --- | --- |
| Import absent Acme / Beacon | revision 1, one commit each; exact source and record IDs, raw and normalized hashes, FTS and provenance |
| Import identical active source | unchanged, no new business commit, no revision advancement |
| Refresh active source | matching expected revision; changed bytes replace old chunks atomically and advance once; identical bytes unchanged |
| Import changed active content | refused `refresh_required`; no hidden replacement |
| Remove active source | matching revision; tombstone with revision +1, active text absent, no active records or FTS entries; no secure-erasure claim |
| Reimport tombstone | only matching tombstone revision, next revision, same logical source ID and content-derived chunk IDs; old proof rejected even if identical text recreates an ID |
| Verify/retrieve | no business commit or marker write; restart observes identical source/chunk state and source-specific policy |

Use pre/post independent catalog, records, FTS, metadata, pending and
source-file hashes. Audit permitted/denied reads and exact mutation terminal
with operation ID. Prove denied record content lookup count zero; permitted
maintenance verification deliberately sees the synthetic logical collection
after authorization, so is not a normal retrieval claim. Record proof identity
including collection ID, revision, policy/actor, question, session, turn and
expiry. Old proofs are rejected after refresh/removal/reimport even if content
hash or record ID happens to recur. No implicit imports, reindex or learning.

### Ownership and bounded contention

Use one independently pinned shared ownership directory across every synthetic
profile that can address the same collection tree, stable canonical
target identity including targets not yet created, and deterministic sorted
profile/source/backup/destination lock set. Require all before any DB
open/create/schema or content access. Staging DBs are uniquely derived from
the operation identity and protected by the held exact publication target;
their handles must close before publication and target unlock. Record real
connection open/close, thread identity, owner lock acquire/release and scope
keys, not only call-level intentions. No lock across a native child, no new
supervisor. Ordinary independent contender processes share the same lock root
and exact valid fixture config; for restore-target contention use a valid
distinct source/profile command sharing the exact target lock rather than
getting refused by an unrelated profile lock. Retain evidence of the key
that refused acquisition. Contender must exit without DB open/content/effects.

Use named barriers after owner acquires all required locks and before bind
approval, governed retrieval or restore preparation respectively. Parent
observes owner-ready and contender natural exit, then releases the barrier.
No sleeps as proof of contention; use bounded ready/release files with exact
process/command identity and deadlines. Separate thread/assembled-facade tests
exercise the existing owner-thread and lease checks; instrument actual
protected SQL, writes and backup publication; no direct SQLite bypass as a
test success. Acquisition failure must release partial lock set. Open failure
injected after actual connection acquisition must close partial handles before
unlock. Close failure with live connection must retain lock while owner is
alive; contender refused, then observe controlled owner exit and process-handle
closure. Report `cleanup_unresolved`, not clean success or an automatically
safe retry. Only isolated fault state is used; no continuation on that state.
No fabricated durable recovery; W2-C separately tests unresolved restart.

### Backup, restore and independent enrollment

Use fresh, explicitly authorized sibling destinations inside allowed parent;
no overwrite, merge, repair or traversal. Backup contains only `business.sqlite3`
and `manifest.json`, consistent SQLite snapshot plus current manifest schema,
database and logical digest, and non-authoritative policy-version metadata.
Independent read-only inspection verifies integrity, complete catalog/content/
FTS/provenance, unbound marker, no pending operation, and exact two-file
inventory. No keys, live approvals, audit/ownership histories or active
authority copied. Freeze original logical catalog/records/FTS and authority,
and backup manifest/database file hashes. Source physical SQLite bytes can
change through legitimate pending/acknowledgement bookkeeping; verify logical
equality across backup/restore rather than require identical source file bytes.
Published backup physical bytes must remain unchanged through restore/enrollment.
Validate backup manifest and database bytes and logical contents before creating
the restore staging copy; reject corruption without destination publication.
Restored target has new collection ID, unbound marker, empty pending, equal
logical data/FTS, and separate canonical path. Preserve original identity.

Use a restore-specific, locally durable receipt tied to the existing publication
operation ID, actor, source collection ID/path, pinned authority/config, backup
path and manifest/database/logical digests, exact restored target/path/new ID,
verified post-publication DB digest, unbound marker and no pending rows. Bind
receipt hash to the existing terminal audit and matching source/target journal
records, preserving committed-but-unresolved distinctions; no side database.
Source and backup logical digests are separately verified (backup may represent
an earlier valid snapshot). Independent enrollment after ordinary owner exit
requires exact retained receipt and terminal/audit hash, healthy publication
closure, the shared sorted source/backup/target lock set, exact read-only
target identity/content/digest and
independent pinned restore-enrollment authority, not just caller-supplied
metadata. If any fact is missing/mismatched/uncertain refuse enrollment; never
repair it. A new exact admin grant is for restored ID only, still unbound.
Old admin scope and source initialize receipt rejected. Only fresh actual human
binding through the W2-A approval mechanism makes restored data eligible for
normal reads. This does not claim comprehensive post-crash recovery.

## 3. Proposed acceptance inventory

Retain 17 complete historical entries (S04.01-.13, S13.04, .06-.08),
one host-only part of S13.05 (not counted as a complete historical entry),
and 20 added B observations (12 logical controls expanded below): **38 total**.
The [detailed design matrix](maya_r2_w2b_acceptance_matrix.md) now freezes the
expected effects, fixture identities, barriers, sequence and intended branch
codes. The executable mapping must still be reviewed after source work.
This table is design, not executable mapping or new qualification.

| Historical case | Required observation |
| --- | --- |
| S04.01, .02, .03 | separate initialize, bind, read; lock before DB, close before unlock; bind B=1 only, no native effect |
| S04.04, .05, .06 | independent contender during bind, read, restore target; exact busy lock and zero open/read/write for contender |
| S04.07, .08 | foreign thread, independently assembled facade; lease refusal, zero protected content/effect |
| S04.09, .10 | verify, backup with wrong lease; no access or publication |
| S04.11 | ordered backup and restore, M=2, fresh unbound ID, equality and handle closure |
| S04.12 | partial open fault after lock; no effect and partial handles closed before unlock |
| S04.13 | live close fault; lock remains held until exact owner exit; unresolved cleanup |
| S13.04 | independent authorized backup/restore, M=2, B=0, equal logical data/FTS |
| S13.05-host | independent enrollment, actual fresh binding, governed restored read; native portion reserved for W3 |
| S13.06, .07, .08 | old admin grant, corrupt manifest, corrupt DB; refused, no publication or binding |

| Added case | Required observation |
| --- | --- |
| B01 | two explicit imports, M=2, separate source IDs and exact provenance |
| B02 | identical import, M=0, revision unchanged |
| B03 | valid Acme refresh from 30 to 45 days, M=1, old chunk/proof rejected; identical refresh substep M=0 |
| B04a, B04b | stale refresh, changed-content import respectively, M=0 |
| B05 | Beacon removal, M=1, tombstone and zero active recall |
| B06 | stale tombstone import refused then independent correct reimport, M=1; old proof not reused |
| B07a-e | invalid UTF-8, over 65,536 bytes, traversal name, real redirected path, unapproved logical name; distinct fixtures and refusal causes |
| B08a-c | unauthorized old-chunk delete, unauthorized new-chunk remember, unauthorized source operation; M=0, no unauthorized content read |
| B09a, B09b | identical bytes under distinct names; multichunk fixture respectively, exact independent IDs/offsets and FTS |
| B10 | authorized verify and restart read, same snapshot, M=0 |
| B11 | explicit backup and restore, exact manifest/DB equality, separate identity, old scope refusal, unbound normal read denied |
| B12 | separate restore-enrollment receipt validation (positive and isolated altered/reused receipt refusal substeps), actual fresh bind, restored read after restart |

Do not double-credit overlapping historical and B cases: either execute their
distinct mapped observations or explicitly join independent substeps in a
reviewed matrix without reusing one result as two passed observations. Positive
operator binding moments must be enumerated in the runbook before execution;
only actual human decisions qualify the required human steps. Negative cases
are isolated; preparatory fixture commits/bindings recorded separately.

### Fixture and timing

Use the already approved W2-B corpus, UTF-8 without BOM/trailing newline:
`acme.txt` = `Acme PO1042: payment within 30 days of invoice.`; replacement
changes 30 to 45. `beacon.txt` = `Beacon PO2001: delivery within 7 calendar days of confirmation.`
`denied.txt` = `Acme private account DENIED_PB_CANARY. Payment within 90 days.`
Identical fixture: `acme-copy.txt` with exact original Acme bytes.
Multichunk fixture per historical corpus: `multi.txt` = `Acme procurement terms. `
repeated 100 times followed by `Acme purchase approval is required.`. Invalid
UTF-8 exactly `FF FE` (hex); oversize exactly 65,537 ASCII `A` bytes; traversal
`../outside.txt` confined to a disposable synthetic sentinel; redirected
approved-name path uses a disposable junction within the fresh run root;
unapproved `unapproved.txt` exists only in the disposable source directory.
Freeze independent source/chunk hashes, lengths, revisions, offsets, exact
grants, expected FTS, audit schema and diagnostics during detailed review.

Keep 30-second review, 34-second notification, 45-second cleanup, 90-second
absolute command watchdog and 2-second proof bound. Design barriers with
explicit shorter waiting allowances within the original deadlines, no deadline
extension. Actual host/contender exit and handle/capture closure required.
On first failed observation stop and retain all state, including unresolved
effects; no following cases, retry, destructive cleanup or source mutation.
One reviewed corrective cycle at most per obstacle. Use a fresh run root;
freeze W2-A evidence and prior spent campaigns by hash before/after, and do
not overwrite old source freezes. Record observed versus qualified passes and
do not report complete if final integrity fails. No real model or document.

## 4. Decisions before implementation

The operator approved the four clarifications: shared ownership namespace,
independent restore enrollment evidence under the appropriate locks, old
proof rejection before expiry with otherwise identical scope, and distinct
logical versus physical integrity requirements. The 38-observation matrix
incorporates these for consolidated review. Separate implementation and later
execution approval are still required; no test results are claimed.

DP-B requires all frozen lifecycle and ownership observations accepted before
W2-C design. W2-C remains responsible for complex crash/audit recovery and
ambiguous reopen; W3 for native restored-turn transport and approval; W4 for
broad regressions. No commercial or production qualification follows.
