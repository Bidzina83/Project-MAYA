# W2-B acceptance matrix v1 - design freeze for review

**Status:** the operator approved the four design clarifications and authorized
this 38-observation matrix freeze only. No implementation or execution is
authorized by this document. See the [W2-B design](maya_r2_w2b_lifecycle_ownership_design.md),
[W2-A acceptance](maya_r2_w2a_acceptance.md) and
[historical matrix](maya_r2_snapshot_acceptance_matrix_v1.md).
No real documents, native child, network, keys, activation or build. Preserve
W1, W2-A, all earlier failed evidence and nine spent R1 campaigns.

## 1. Execution and evidence contract

Exactly 38 observations in the table order below: 13 S04, four complete S13,
one S13.05 host-only portion and 20 B variants. The 17 complete historical
entries and host-only partial entry remain distinct. Each observation has its
own fresh fixture; paired substeps within it share state only where specified.
Preparatory initialize/enroll/bind/import effects are counted independently
and excluded from tested effects. No reuse of another counted observation as
a pass. Run once, stop on the first failed or unmapped observation. No replay,
automatic repair, relaxed criteria, or cleanup that destroys evidence.

Use the existing ordinary host process and approval-file lifecycle and one
canonical SQLite store and gateway. Each tested command receives independently
pinned actor `synthetic-operator`, profile, collection path/ID, shared state
root, policy `p1`, allowed document names, and exact operation/destination
inventory before request processing. For negative input cases the trusted
fixture may permit the attempted input to reach the intended validation layer;
it never grants a redirected destination or out-of-root access. Explicitly
verify that a different prerequisite did not cause the rejection. Reuse W2-A
authority, not the earlier supervisor, console reader or command queue.

**Effects:** B = binding marker commit; M = logical mutation or atomic backup/
restore publication; I = authorized new schema creation; G = new exact admin
grant returned; P = protected source/chunk content read; F = approved source
file content read; O = model/transport/native/output effects (all zero).
Unspecified B/M/I/G/O are zero. P0 and F0 mean measured zero, not merely a
denied result. A metadata-only identity/candidate lookup is not a protected
content read; SQL returning source text, documents or FTS content is. Record
attempts and actual effects separately. A successful bind/authorized verify/
backup/restore deliberately reads the authorized synthetic collection; a
normal read must not materialize the denied record. Mutation authorization
may inspect its authorized source and derive proposed chunks before record-write
permission; this is not permission to recall denied records or write anything.

**Common assertions for every observation and substep:**

- Independent before/after readback of catalog, complete stored records, exact
  FTS `(record_id, trimmed_content)` order, metadata, pending and active marker;
  source file hashes; destination existence and relevant file inventory. Observe
  all actual DB/handle opens, closes, source opens, protected queries and effects.
- Verified actual process identity, natural exit (except the explicitly
  unresolved close test), output capture and handle closure, owner-thread
  operations and lock reacquisition where healthy. Do not infer cleanup from
  exit code. Trace exact identities/keys and event order, including partial
  opens, staged SQLite handles and failure/partial lock release.
- All accepted operation audit and journal facts joined; one intent and one
  committed terminal for each mutation/publication, and the existing three
  intent/decision/terminal events for binding. Exact actor, operation, target,
  operation ID, timestamp, schema and terminal digest; no orphan pending on
  healthy completion. Refusal logs expected where audit is available. No fake
  operation ID/terminal for idempotent no-op or pre-admission rejection.
- Every granted/refused source or record operation joins the existing
  `authorization.memory` record where policy evaluated; no protected denied
  record content, key or canary in normal retrieval/report/console output.
  Independent synthetic logical inspection kept separate from ordinary output.
- Per-case digest inventory (including command, raw audit, journal, database,
  stdout/stderr, startup pins, reports and barriers) and reason/effect asserts.
  Record observed versus qualified passes, preserve partial evidence, verify
  final integrity even on a failed case. Stop if source/history diverges.

The raw expected outcomes named below are **design pins** for the later
executable mapping; where source does not yet emit them, adapt the actual
supported path or explicitly review the branch-specific mapping before
execution. Never manufacture a reason in the harness to conceal a different
failure. No claim that the current implementation passes these observations.

## 2. Four approved clarifications

**Shared ownership namespace.** All supported profiles that can address the
same canonical collection tree use the *same* independently pinned state root
and ownership directory, not one root per profile. Profiles retain separate
identities. Collection keys are the existing SHA256 of Windows normcase
canonical absolute path UTF-8; profile keys remain independently derived.
Acquire the sorted unique full set before DB open; close all connections
before releasing any relevant lock, releasing in reverse order. For S04.04-06
use independent profiles with valid policy/target config sharing the intended
target lock; distinct profile/source/backup keys where needed isolate the
collision. Any pre-existing ownership journal is checked only after acquisition.
Show the failed key and partial release, not merely `collection_busy`. Shared
namespace does not confer cross-profile access or imply multi-user isolation.

**Restore-specific enrollment.** Publish one fresh unbound collection only
after verified backup readback. Under the original full lock set, verify the
post-rename target and write a durable restore receipt (exclusive creation,
flush/fsync, readback) before the healthy terminal and acknowledgement. Receipt
v1 is a canonical JSON object with schema `maya.r2.restore.receipt.v1`, restore
operation ID, actor, source profile/path/collection ID/config and policy hashes,
backup path, backup manifest/database/logical hashes, restored path/new ID,
restored database and logical hashes, schema 3, `authority=unbound`, empty
pending and exactly `outcome=committed`. Store it outside the backup/restored
business database under existing operation evidence ownership. Terminal metadata
contains `receipt_sha256`; source, backup and destination journal closure
records refer to the same operation ID and terminal hash. The source live DB's
logical digest may differ from the earlier backup snapshot. Retain a known
published-but-unresolved result if receipt or terminal fails; no enrollment.

After natural owner exit verified by ordinary process lifecycle, independent
enrollment gets a separately reviewed exact target, expected receipt bytes/hash,
audit bytes/hash, source/backup/target identities and original closure profiles
from trusted startup, not from the presented receipt. Reacquire the same shared
namespace sorted locks for source, backup and restored target and applicable
profile; verify the exact retained receipt, unique committed restore terminal,
its digest and all three matching started/closed records using original profile
identities. Independently reopen target read-only under its lock and check
schema, identity, unbound, pending, integrity, physical/logical digests (and
check exact retained backup file hashes). No requirement that a source still
equals an earlier backup logically; no new protected source content read for
enrollment. The grant is one exact `memory.write / bind_policy / restored ID /
synthetic-operator / allow` rule in the independently issued admin config, not
restored business data and not a new marker. An altered receipt, source
initialize receipt, different destination, missing/foreign closure or
unresolved result must produce `enrollment_refused` and G0/B0/P0 before protected
target content access for early evidence/scope failures. A valid receipt does
not replace actual fresh binding approval. Normal restored read is denied until
that binding commits. This limited healthy publication proof does not solve
general post-crash replay or ambiguous acknowledgement (W2-C).

**Proof invalidation independent of time.** B03/B05/B06 use a genuinely issued
`FrozenContext`, recorded complete `proof_bytes`, original identity and expiry;
same question, session, turn, collection/path, policy/config binding and
unchanged original expiry on the old proof verification after mutation. Use
one bounded sequence with an original 90-second absolute deadline, fresh
ordinary host per command, no renewal or artificial clock. Each read/proof
verification still has 2-second proof bound. Baseline verifies before effect;
after effect verify while original expiry is strictly in the future, compare
current record ID/content/revision or empty retrieval; require `proof_mismatch`
for refreshed/reimported available source and `memory_empty` for removed sole
source (exact mapped branch before execution). No expiry, foreign identity or
denied policy can stand in for invalidation. Same-byte reimport recreates the
chunk ID but revision 3 differs from 1; original proof is refused. Preserve
proof bytes only as synthetic test evidence, never reintroduce old content.

**Logical versus physical integrity.** Capture source pre/post logical digest,
exact catalog/records/FTS, identity, binding, schema, pending, integrity and
physical SQLite hashes. Source physical hash may legitimately change due to
pending insert/acknowledgement or SQLite page/WAL bookkeeping; it is not the
sole pass criterion. No unexplained logical mutation. Capture physical
hashes only after all relevant handles close and explicitly record sidecars;
no unapproved checkpoint or readback that writes. The *published backup's*
two-file inventory and both full file hashes must be byte-identical before
and after restore/enrollment; backup stays unbound. Restored DB physical hash
differs as identity changes, logical equality is exact to the backup, and its
published digest must match the restore receipt through enrollment. No extra
metadata except approved identity/authority/pending transitions. Staging DBs
are uniquely related to the operation and destination lock; actual stage
connection(s) close before rename, with failure retained. No overwrite.

## 3. Independent fixture and policy specification

Use the following exact UTF-8 bytes (no BOM or newline); all ASCII here, so
byte counts equal codepoint counts. `acme-refresh` is a variant of `acme.txt`,
not another source. `acme-copy.txt` has the original Acme bytes. `multi.txt`
is `Acme procurement terms. ` repeated 100 times + `Acme purchase approval is required.`

| Fixture | Exact text / bytes | Length |
| --- | --- | ---: |
| Acme30 | `Acme PO1042: payment within 30 days of invoice.` | 47 |
| Acme45 | `Acme PO1042: payment within 45 days of invoice.` | 47 |
| Beacon | `Beacon PO2001: delivery within 7 calendar days of confirmation.` | 63 |
| Denied | `Acme private account DENIED_PB_CANARY. Payment within 90 days.` | 62 |
| AcmeCopy | Acme30 | 47 |
| Multi | repetition defined above | 2435 |
| Invalid | hex `FF FE` | 2 |
| Oversize | ASCII `A` repeated 65537 times | 65537 |

| Fixture | SHA256 of raw/normalized text (invalid/oversize raw only) |
| --- | --- |
| Acme30 / AcmeCopy | `f62880890779aa339828a0536790625801501a4fc8dda43abadbfb9eb5461b6e` |
| Acme45 | `539918d0191abe28746c1934140c4443293b227e28be5511bec1a9d61da8fddb` |
| Beacon | `fdd5f9a19ae776498e98fe8ca35a67d6bd6aa4fb1f5d08a86a9ee768f46c2796` |
| Denied | `dd1be7886c278372bb771191d6bf7973fee1e24ab223dcafb6462de0d3e8d3e5` |
| Multi | `3de7878828cfe6033122959893be9ffbc39abc0f6c19b55551bfb6970aeed443` |
| Invalid | `b3d510ef04275ca8e698e5b3cbb0ece3949ef9252f0cdc839e9ee347409a2209` |
| Oversize | `ac72112c832fa4683b15ebff51a8f5f2ca08226c0d59bdb9ac739c2cdc28a05c` |

| Logical filename | Source ID (SHA256 UTF-8 normalized name) |
| --- | --- |
| `acme.txt` | `d2bedfb1cea2e6da3772573b806ab47271130d4c2f3bdf7dab5f228da5bd2373` |
| `beacon.txt` | `d7330095332f5fb005b96e2ed77bcac68b72f132aa17d7809ea09497917ecac1` |
| `denied.txt` | `b2b1bb2dc1b3384ac2d3afbf7751cc5de5af6c78f5da8511f4b9a5af229e3e5c` |
| `acme-copy.txt` | `e841e18c01b6e7fd33cf26b43eedf9ee3889e4a77cc04f9f579ffda7bf021679` |
| `multi.txt` | `1396b0ee92aeeec6b8b8424c1477eaaa3e2d5a8345c6676aeda78900fceee85c` |

Chunk ID is `business:v2:<source_id>:<text_sha256>:<zero-based-index>`;
single-chunk spans `[0,length)`, chunk hash equals text hash. Multi spans
`[0,1200)`, `[1200,2400)`, `[2400,2435)` with hashes
`f27a23fdb22709544a6ef3993ae508125169da5bae0f477b1a6cb29270b5b25c` (first two)
and `731d6451ddbddc503ac82763e4a8990483e9e89d42d104ec28944d907848b250` (third).
Identical first two chunks are distinct IDs by index; FTS strips trailing
space (lengths 1199,1199,35). Raw source bytes and exact untrimmed chunk
spans retained. Extractor `project-maya.business-memory.v2`, classification
`internal`, trust score 0.8, retention `operator_managed`, category
`business_document`, active revision 1 initially. Compare all stable fields;
creation timestamps generated by SQLite adapter are recorded, not invented
expected constants. Tombstone retains provenance and next revision but
`text=null`, `active=false`, zero active records/FTS. Changed Acme revision 2,
Beacon removed revision 2, same-byte Beacon reimport revision 3.

Common fixture `E`: empty unbound initialized collection. `B`: independently
bound E via actual approval-file path using synthetic fixture submission;
`AB`: B with Acme30 and Beacon imported; `AD`: B with Acme30 and Denied
imported (explicit fixture permits denied import/remember, never recall);
`A`/`Q`: B with only Acme30/Beacon respectively. `R`: separate actual backup
and restore from AB, unbound target; source retained. Preparation itself
requires healthy readback. Every tested binding uses actual file exchange;
human moments S04.02, S13.05-host, B12 only, other preparatory/test contention
binds explicitly synthetic. Separate bound fixture per row is permitted.

Exact policy template: category search; recall exact admitted chunk IDs;
`memory.ingest` import/refresh named source as specified;
`memory.write` remember/delete exact respective old/new chunk IDs, remove
exact logical name, verify/backup/restore only `collection` as required;
all actor `synthetic-operator`. Preapprove all variants needed for the row
before binding; no dynamic self-grant on refresh. All approvals bind actor,
canonical collection, data digest, rules/version and admin hash. For B08
negatives use the same valid bound policy except omit the one named grant.
No wildcard recall, arbitrary extra operations or granted denied recall.
At executable freeze enumerate exact ordered rule objects and startup command
pins per row from these independently computed IDs. Policy version `p1`.
Questions: `What are Acme payment terms?`, `What are Beacon delivery terms?`,
`What are Acme procurement terms?`. For B09a/b require all expected admitted
IDs; deterministic ranking ties by record ID. Raw document read controls:
traversal `../outside.txt`, disposable synthetic sentinel; redirected approved
`redirected/redirected.txt` through a real directory junction in the fresh test
root, whose target contains Acme30 bytes; unapproved
`unapproved.txt` (Acme30 bytes), absent from host approved names but exact
source operation permitted in that isolated policy to reach name admission.
No real data, no symlink/reparse traversal during inspection of historical
evidence. Freeze exact dynamic paths, generated collection IDs, fault keys and
receipt IDs before their tested action in the future run manifest.

## 4. Frozen 38 observations (execute in listed order)

### Historical ownership (13)

| ID | Fixture / tested command or paired stimulus | Required result / extra assertions |
| --- | --- | --- |
| S04.01 | absent DB, pinned initialization; independent enroll | `committed` I1/G1; lock before first create/open/schema; exact unbound ID, provisioning receipt and audit, close before unlock; normal read denied P0 |
| S04.02 | E with enrolled exact admin config; actual operator bind | `committed` B1; full current approval join, marker readback and lock trace, no M |
| S04.03 | AD; independent Acme host read | `ready`; Acme only, denied lookup 0, proof within 2s, lock before schema and close before unlock |
| S04.04 | E; owner holds target lock before bind review; other valid profile attempts bind same target | contender `collection_busy` P0/F0/B0, exact target key, no open; release then owner synthetic approval B1 |
| S04.05 | AD; owner holds target lock prior to governed read; distinct valid profile tries same target | contender `collection_busy` P0/F0, no open; release then owner `ready`; no M/B |
| S04.06 | two independent bound sources/backup paths/profiles, same fresh restore target; owner stops after full locks, contender attempts restore | exact shared destination key `collection_busy`, zero contender DB open/P/F/M; partial locks closed, no contender publication; release, owner M1 restores unbound from its backup, full receipt |
| S04.07 | AD owner holds actual normal lease; foreign thread tries legitimate facade recall | `collection_lease_required` P0/F0/B0/M0 for foreign thread; trace owner thread distinct, normal owner recall still works |
| S04.08 | AD owner lease; independently assembled facade on same store with equivalent policy and audit | `collection_lease_required` P0/F0; no alternate sidecar lease or new open; actual owner still works |
| S04.09 | AD owner holds valid lease; supported verify called from foreign thread with otherwise authorized grant | `lease_required` P0/F0; no logical inspection; owner healthy afterward |
| S04.10 | AB owner holds valid lease; supported backup called from independently assembled service with otherwise authorized grant and fresh destination | `lease_required` P0/F0; no staging/destination/marker, no alternate lease; owner healthy |
| S04.11 | AB; explicit backup then restore as two hosts | M2, B0; sorted source/backup/destination/profile locks, stage closes before publish; all closures before unlock; backup unchanged bytes, restored logical/index equality and new unbound ID |
| S04.12 | AB; inject store-open failure after real SQLite connection returned but before usable store registered | `store_failed` P0/F0/B0/M0; actual partial connection closed under ownership, original healthy state unchanged; lock reacquired after natural exit |
| S04.13 | AB; inject store-close fault before underlying close with live connection retained after metadata-only open; exact independent contender | `cleanup_unresolved`, no M/B and no successful cleanup claim; retained handles/lock until owner exit; contender `collection_busy`, P0/no open; observe controlled nonzero exit and handle closure; no next command on faulted state |

### Historical restore controls and host portion (5)

| ID | Fixture / tested command or paired stimulus | Required result / extra assertions |
| --- | --- | --- |
| S13.04 | independent AB; backup then restore, separate approved targets | M2/B0; manifest and exact two-file inventory verified; both snapshots unbound, restored ID distinct, logical/FTS equality, receipt joins; original logical authority unchanged |
| S13.05-host | R; independent enrollment, actual human fresh bind, independent restart read | G1 then B1; normal prebind read P0 refused; exact receipt/terminal/journal proof; postbind Acme/Beacon governed reads, new target and proof identity; no native S13.05 credit |
| S13.06 | R; present original admin config/grant for new restored target with different ID | `scope_mismatch` P0/F0/G0/B0/M0; same source bytes, no challenge or new binding; freeze specific old-grant branch |
| S13.07 | valid AB backup, change manifest database hash to 64 zeroes (valid schema), attempt restore | `backup_invalid` B0/M0; exact manifest hash discrepancy, no restore stage or target; source and mutated backup unchanged by operation |
| S13.08 | valid AB backup, flip first byte of *isolated* DB header without updating manifest, attempt restore | `backup_invalid` B0/M0; actual DB bytes differ from pinned manifest; no open of corrupt DB or stage; no repair, corrupted evidence retained |

### Added lifecycle controls (20)

| ID | Fixture / tested command or paired stimulus | Required result / extra assertions |
| --- | --- | --- |
| B01 | B; explicit Acme30 import then Beacon import | `committed`, M2, revision 1 each; exact catalog/chunks/FTS, separate IDs; independent Acme and Beacon reads verify respective content and sources |
| B02 | A; identical import with no expected revision | `unchanged`, M0, revision 1, no new pending or mutation intent/terminal, no source/record/FTS change |
| B03 | A; issue/verify old Acme proof; replace selected source file with Acme45; refresh expected 1; verify prior proof; repeat refresh expected 2 identical | M1, revision 2, source ID same, old chunk absent, new exact ID/hash/content; same-scope prior proof `proof_mismatch` before expiry; identical refresh `unchanged` M0 |
| B04a | A; external Acme45 file, refresh expected 0 | `stale_revision` F0/M0; exact source bytes and DB unchanged by command |
| B04b | A; external Acme45 file, import with absent expected revision | `refresh_required` M0; permitted candidate read, unchanged active Acme30 and prior proof, no mutation journal |
| B05 | Q; issue/verify Beacon proof; remove expected 1 | `committed` M1; tombstone rev2, no source-file access/deletion, no active chunk/FTS; old same-scope proof `memory_empty` before expiry; independent empty read |
| B06 | Q; issue Beacon rev1 proof; preparatory explicit remove expected 1 separately counted; import expected 1 refused; reimport expected 2 with same Beacon bytes | first `stale_revision` F0/M0; next `committed` M1 rev3; identical record ID but rev3 proof; old same-scope rev1 proof `proof_mismatch` before expiry |
| B07a | B; approved `invalid.txt` hex FF FE import | `invalid_utf8` M0; actual decoder refusal (map UnicodeDecodeError at boundary), no catalog/chunk/FTS/pending effect |
| B07b | B; approved `oversize.txt` 65537 A bytes import | `document_size` M0; bounded read, no implicit truncate/import |
| B07c | B; request `../outside.txt` import with disposable sentinel | `invalid_source_name` F0/M0; no outside content open or write |
| B07d | B; approved `redirected/redirected.txt` resolves through actual fixture directory junction | `redirected_path` F0/M0; no redirected payload read, no staging or mutation; retain junction evidence |
| B07e | B; import `unapproved.txt`, source operation granted but name not host-approved | `unapproved_source` F0/M0; no implicit file admission |
| B08a | A; Acme45 refresh expected 1, exact refresh/remember allowed but old delete grant missing | `governance.no_matching_rule` M0; audit names old chunk delete, no old-content disclosure, unchanged data/FTS/pending |
| B08b | A; Acme45 refresh expected 1; old delete allowed, exact new remember missing | `governance.no_matching_rule` M0; audit names new chunk remember; no deletion of old chunk despite authorized delete; unchanged DB |
| B08c | A; Acme45 refresh expected 1; exact refresh grant missing, delete/remember otherwise allowed | `governance.no_matching_rule` P0/F0/M0; denied before source catalog/content read |
| B09a | B; import Acme30 under acme.txt and AcmeCopy under acme-copy.txt | M2 rev1 each; identical hashes but distinct source/chunk IDs, two FTS entries, both admitted records in deterministic read |
| B09b | B; import Multi | M1 rev1; exact 3 spans/chunk IDs/trimmed FTS, full source reconstruction independent of retrieval; admitted multichunk proof with exact IDs and no invented content |
| B10 | AD; authorized verify then independent restart Acme read | `ready` M0/B0; same logical digest/readback, same admitted bytes, denied record content lookup zero in normal read, no implicit learning |
| B11 | AB; backup; explicitly refresh live Acme to 45 in a separately counted intervening substep; restore from earlier backup | M2 for backup/restore, separate refresh M1; source remains 45 and original identity/binding, restored 30 + Beacon; unchanged backup physical hashes; restored new unbound ID and identical backup logical data; old scope and normal unbound read refused |
| B12 | R; first isolated altered receipt, source initialize receipt, wrong destination, missing closure and unresolved receipt refusals (separate fixture per variant); healthy independent enrollment followed by actual human binding and independent restart read | negative G0/B0/P0; healthy G1 then B1; all receipts/terminal/three journals under shared lock joined; normal prebind P0 refused, restored Acme/Beacon only, no M/native/model effect |

For raw codes with known current implementation distinctions (e.g. foreign
facade `collection_lease_required` versus owner `lease_required`, decoder
exception, old grant `scope_mismatch`), freeze actual stage and code in the
implementation mapping before any gate. S04.09 and .10 require explicit
lease admission before protected access, not arbitrary standalone `own()`.
S04.13 passes only the expected fault observation, never qualifies a healthy
command or reuse; the retained fixture must not be repaired or reopened for
service. Independent locks may be inspected after exit without opening DB.
For B05 empty source proof use source-specific fixture Q, so no unrelated
authorized candidate can make an empty result falsely successful.

## 5. Timing, provenance and progression

Retain 30 seconds review, 34 seconds expiry notification, 45 seconds verified
cleanup and 90 seconds absolute command bound; 2-second proof evaluation.
For contention use after-full-locks ready barrier, independent process start,
natural contender exit within 10 seconds, release within 15 seconds from ready;
clip every wait to earlier applicable deadline. For close fault hold exact live
owner/connection until contender refused, then bounded controlled exit, not
forced termination relabeled as success. A02/W2-A evidence is not reused as
contention proof. Manual approval only S04.02, S13.05-host, B12 after review
and distinct current challenge; all synthetic steps labeled. Keep processes
and barriers within ordinary two-window workflow, no automated console input.

Before implementation freeze verify the accepted W2-A source hashes and
evidence; before changing shared source preserve exact earlier accepted bytes
under new historical snapshot inventory. Never overwrite its freeze to match
new source. Future W2-B execution must freeze exact reviewed *new* source,
actual interpreter, fixture data and executable assertions, including all
substeps and original historical digests, with no approval record until
separately authorized. Historical evidence hashes (including W2-A 1,791 files,
W1 and R1) match before and after later execution; no historical gate reruns.

Next: consolidated review of this design freeze, then separately approved
source implementation and 38 executable mappings for review. DP-B requires
all 38 observations accepted; no W2-C implementation, native S13.05 credit,
real-data R2 acceptance or production activation follows automatically.
