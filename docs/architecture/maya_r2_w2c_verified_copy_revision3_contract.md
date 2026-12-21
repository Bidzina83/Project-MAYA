# W2-C Revision 3: Verified-copy SQLite inspection

**Status:** design for review only. The operator approved the verified-copy
approach, not implementation or execution. No W2-C acceptance, real data,
build, credentials, activation or provider calls. Production remains blocked.

## 1. Decision and retained evidence

This is a narrow amendment to the [W2-C recovery contract, Revision 2](maya_r2_w2c_recovery_reconciliation_design.md#74-authorized-read-only-reconciliation)
and its [94-observation matrix](maya_r2_w2c_acceptance_matrix.md). All other
requirements, including the five Revision 2 corrections, remain mandatory.
The [Revision 2 source review](maya_r2_w2c_corrected_source_review.md),
[source freeze](maya_r2_w2c_source_freeze.json), [executable mapping](maya_r2_w2c_executable_mapping.json),
[four standalone controls](maya_r2_w2c_readonly_mapping.json) and their
approval and results remain historical, unchanged inputs.

The first standalone run stopped on Q01; Q02-Q04 were not executed. The
extracted CPython 3.13.14 / SQLite 3.50.4 runtime was the intended one.
The retained DB is 65,536 bytes, its WAL is empty and its SHM is 32,768
bytes. The blank AssertionError and absence of pre-open inventory/trace
do not establish whether the sidecars existed before inspection or arose
during it. No conclusion about a corrupt DB or a committed change follows.
SQLite permits sidecar creation during a read-only WAL connection and may
retain those files after it closes ([WAL mode](https://sqlite.org/wal.html#read_only_databases),
[WAL file lifecycle](https://sqlite.org/walformat.html)). A main-file-only
copy is not safe when recovery files are present ([SQLite corruption guidance](https://sqlite.org/howtocorrupt.html)).

Retained evidence directory: `.codex-build/r2-w2c-readonly-qualification-1`.
Recorded `results.json` SHA256:
`212c788033a49ecb23564e7df0ca31091ad50ffeed25dea51ea13e093875e31e`
(hexadecimal, case-insensitive). Revision 2 freeze SHA256:
`3ad1c1f86393e579f70b133ecea37ecea08e9fddf726d067c3e486318fa6bd73`.
During preparation of this document all 103 frozen input hashes and the
three Q01 artifact hashes matched. No SQLite connection or test was run.

Decision: keep WAL, the existing SQLite store, schema, journal, ownership
and approval architecture. Replace only direct SQL inspection of a closed
authoritative file with SQL inspection of a verified disposable copy. Do
not loosen the original sidecar refusal, change accepted W2-A/B behavior,
change the Hermes pin, migrate databases or introduce another memory store.
The copy supplies evidence, never business authority or a restoration source.

## 2. Inspection contract

### A. Authority and preflight

1. Preserve the exact actor, profile, operation ID, independent startup pin,
   canonical affected set and existing `memory.read / reconcile / target`
   maintenance grant checks. Validate every member and durably append/read
   back required maintenance authorizations before any protected content
   read, copy or SQL attempt. Ordinary retrieval, verify and binding grants
   are insufficient. Independent test-only reference authority is separate.
2. Hold the existing profile and all affected-target owner locks on the
   owner thread throughout inspection, cleanup and final verification. No
   copying a currently open authoritative store, live transaction, unknown
   owner or unresolved connection. Verify actual closure, not just absence
   from a local list. A lock held by the caller does not itself prove closure.
   The existing trusted-runtime assumption applies to cooperating processes.
3. Under those locks inventory every member to be inspected as a closed file
   and its exact `-wal`,
   `-shm`, `-journal` paths before making any copy. Any sidecar, even zero
   length, denies the entire closed-file inspection (`sidecar_unresolved`),
   with no copy or SQL open anywhere in that inspection set. For reconciliation
   and final completion this is the full affected set. Retain the authorized physical
   inventory/digests; no automatic checkpoint, rollback, truncation or
   removal. Missing members are handled only by the existing operation-
   specific absent-target rules; never create an absent original to inspect.
4. Reuse existing canonical path validation; require regular files and no
   hard-link aliases. Reject ambiguous file identity, inaccessible inventory or unexpected
   scratch residue. Compare file identity, length and SHA256, and sidecar
   inventory at the specified boundaries; error means unknown, not clean.

### B. Verified copy

5. Use one narrow owner-scoped inspection-copy lifecycle. Reserve a dedicated
   `.r2-inspection` directory under the configured allowed collection parent,
   outside every authoritative collection, backup, restore and publication
   staging directory. Reserve the root against ordinary target selection and
   all publication paths. No caller-supplied scratch path or new policy engine.
   Use an exclusively created per-target-key directory and a fixed copy name
   `inspection.sqlite3`. A pre-existing directory or unexpected contents
   blocks use; never adopt, overwrite or automatically remove it. Directory
   creation is the persistent indication cleanup may be pending. Validate
   root/child identities and inherited local access restrictions before use.
   Use the existing user-controlled profile boundary, not a claim of secrecy
   against same-user code. A separately qualified real-data handling contract
   must address copies, retention and storage policy before such use.
6. Copy only the sidecar-free closed main file using bounded binary file I/O
   into a newly created ordinary file (no link, SQLite backup API, original
   SQL connection or journal-mode change). Close all copy handles; require
   distinct original/copy file identities, exact byte count and SHA256 equality
   with the before inventory. Recheck original identity, length, hash and
   sidecar absence across the complete closed-file inspection set before any copy SQL.
   Recheck the copied identity/digest immediately before its sole open.
   A partial copy, mismatch, short read/write, changed original or newly
   discovered sidecar prevents SQL. No fallback.
7. Grant only a temporary read-only copy-open permit derived from the held
   original target, owner thread and checked path. A copy must not be usable
   through normal collection admission, mutation, backup or restore. Reuse
   `R2Store` and existing logical validator for product inspection; set and
   read back `PRAGMA query_only=ON` before schema or protected SQL reads, with
   URI `mode=ro` and no `immutable=1`, `nolock`, `ATTACH`, SQL recovery,
   journal-mode conversion or second connection. Keep the original database
   path and identity in the result; `physical` remains the original SHA256.
   Report the same redacted ID, authority, pending IDs, logical hashes and
   integrity facts, not copy paths as collection identities or raw content.

### C. Closure, unchanged originals and outcomes

8. Observe actual copy connection close, then independently recheck copy
   identity and main-file digest and inventory any SQLite-created copy
   sidecars. These files can exist on the disposable copy only; they do not
   constitute original sidecars or evidence of source writes. Do not open
   the copy read-write just to remove them. Before returning any facts,
   verify all originals in the closed-file inspection set have unchanged
   identity, length, SHA256 and sidecar inventory, plus unchanged original
   operation journal/evidence/publication inventory except explicitly
   authorized append-only maintenance/observation records. No unrelated
   publication is allowed. A mismatch invalidates the complete readback.
9. After verified close, remove only the exact files created for this
   invocation (copy and known SQLite sidecars) by checked literal paths
   and file identities, then remove the exact empty directory. No recursive
   cleanup, wildcard deletion, deletion of an original or adoption of an
   unknown file. Check absence and repeat final original/sidecar inventory
   while holding locks; revoke the copy permit and verify cleanup/unlock.
   Store only redacted evidence of ephemeral-file existence, identities,
   sizes, hashes and actual cleanup, not content or retained inspection
   copies in a passing run. Failure to publish mandatory evidence is failure,
   not inferred success. Do not claim secure erasure or tamper-proof audit.
10. Failed readback with verified cleanup reports unresolved, never advances
    completion. A copy close or cleanup failure, original mismatch, missing
    evidence or unexplained residue cannot produce a healthy observation.
    Preserve known earlier effect facts and do not claim a rollback. For an
    unresolved operation return unknown/unchanged/committed only as supported
    by independently retained evidence; keep the operation blocked. Do not
    classify based on a discarded copy. Keep unresolved connection locks
    under the existing owner contract. After process exit, detectable scratch
    residue blocks all new supported operations on that affected target/set
    even if locks became available. Check it before protected reads/opens or
    new effects in both reconciliation and ordinary admission, also across
    profiles. Unknown ownership of residue blocks the applicable namespace.
    Do not auto-clean on restart. Preserve failed scratch artifacts and their
    inventory under the same data boundary; require a separate deliberate
    maintenance decision. Copy residue does not itself prove an original
    mutation. No qualified backup, restoration, or repair of the original
    may be inferred from copy inspection.

The copy lifetime remains inside the existing 90-second overall command
and all applicable existing proof, expiry, notification and cleanup bounds.
No extra approval lifetime or retry. Use the existing finite host lifecycle;
do not add worker threads, a new supervisor or a parallel command queue.

At an existing live owner transaction boundary, keep the approved readback
on that exact live connection. Do not inventory or copy its changing on-disk
main file as a quiescent DB. The closed publication peers are a distinct
inspection set under the same complete affected-set locks and authorization;
their failure blocks acceptance of the publication facts. The later independent
observer must inspect all closed members together. No exclusion from final
verification is granted to the formerly live member.

## 3. Source and acceptance impact (design only)

| Existing location | Required focused adaptation after approval |
| --- | --- |
| `memory/r2_recovery.py:inspect_locked` | Shared verified-copy lifecycle; keep `facts`, original identity/fingerprint and all history joins. |
| `History.complete`, `RecoverySession.closed_record`, `reconcile`, publication member inspection | Keep exact all-member authority, preflight all relevant closed originals before the first copy SQL, and complete only with verified original/cleanup evidence. At live transaction effect boundaries continue the existing direct owner-connection readback, not raw copy of an open store. Closed publication peers alone may be copied after authority and closure checks. |
| `Ownership`, `R2Store` | Narrow temporary read-only permit and ownership/residue checks; no change to ordinary writable SQLite or WAL initialization. Do not generalize existing publication staging grants. |
| `scripts/check_r2_w2c.py:inspect_reference_locked` and all reference callers | Same verified byte-copy/cleanup discipline under independent synthetic fixture authority, but keep direct independent SQL and independently expected catalog/record/FTS/identity/pending assertions. Never call `facts` or consume production inspection output as its own oracle. Account for intentionally isolated writable fault stimuli separately. |
| Standalone/gate entry and evidence manifests | New versioned mapping, exact review freeze, separate one-use authorization, fresh evidence paths, per-step/failure evidence. Gate must validate all revised qualification facts rather than trusting aggregate pass counts. |

The original 94 IDs, order, exact fixtures, fault boundaries and classifications
remain unchanged. All cases that previously read a closed authoritative file
through SQL (including healthy setup and independent postconditions) now use
copies. Keep C06c/d actual WAL forced-stop cases unchanged, and C06l-n original
sidecar refusal unchanged. C06e/f/o positive/failed readback exercises the copy
path. C06g-k and every O0/P0/F0 pre-open refusal must still prevent copy creation
and SQL as well as protected reads as specified. Authorized metadata-only
admission checks and actual live owner transaction readback are not converted
into full protected logical inspections or mistaken for no-effects evidence.
Map every affected call site and trace/assertion to its original observation;
retain all prior review obligations, including the distinction between
mechanism qualification and complete W2-C behavior. If a remaining direct
authoritative read-only inspection is necessary, stop for design review rather
than leave a bypass or exempt it from physical evidence.

## 4. Next checkpoints and stop rule

1. Review this amendment and the [ten revised standalone controls](maya_r2_w2c_verified_copy_revision3_controls.md).
2. Only on separate implementation approval: archive all Revision 2 inputs
   (103 hashes, exact freeze/mappings/approval and failed result) before any
   source edits. Keep the archived original bytes and original evidence paths
   as historical records; use distinct Revision 3 freeze/mapping/approval paths. Freeze
   all 94 updated executable mappings and ten standalone executable mappings
   for source review. No execution at this checkpoint.
3. On separate approval, run the revised controls once, stopping on the first
   failure. Review results before any decision to run the full 94 observations.
   Standalone success is not W2-C success and does not close other source or
   mapping gaps.
4. If the original fresh WAL database is already dirty after normal closure,
   or verified-copy inspection cannot meet the unchanged governance/evidence
   requirements, stop this path and preserve the failure. Consider a separately
   reviewed rollback-journal configuration for new collections or defer the
   affected maintenance capability. No sidecar cleanup workaround, repeated
   diagnostic runs, automatic mode change or lower acceptance threshold.

All nine spent R1 campaigns, eight paid reservations, W1/W2-A/W2-B evidence,
earlier W2-C sources and failed Q01 remain preserved. No W3 advance or release
claim follows from this design.
