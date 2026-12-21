# W2-C focused completion correction contract

**Status:** design for review only. The operator accepted the bounded SQLite
mechanism and approved the [completion proposal](maya_r2_w2c_q01_acceptance_and_completion_proposal.md).
No implementation, qualification, real data, build, key, activation or provider
call is authorized. Product Specification V3 and the trusted-runtime limitations
remain unchanged. This is one consolidated correction, not a new architecture.

## 1. Fixed baseline and scope

Reuse the corrected Revision 3 source, all 94 historical W2-C IDs and the
original nine remaining standalone stimuli. Retain the exact verified-copy
SQLite mechanism, WAL configuration, ownership model, existing gateway,
approval rules and approved deadlines. No Q01 rerun, including a separate
missing-P7 trial. The original direct Q01, Version 1 preflight stop, and Version
2 failed qualification stay failed. The accepted positive mechanism evidence
does not become a ten-control pass or a complete W2-C result.

The correction boundary is four issues: historical evidence format, trace
event fields, Q08 filename collision, and completion timing/admission. Use
separate versioned source, mapping, approval and output paths. Before editing
after approval, archive the exact current frozen inputs and verify their
hashes. Historical records, approvals, source freezes and result bytes are
immutable for this work. No changes to the 113-input parent freeze in place
without an independently verified archive. No new SQLite, ACL, runtime or
supervisor experiment is part of this contract.

## 2. Four corrections

### A. Historical evidence only

Reuse `scripts/r2_w2c_q01_history_v2.py` and its hash-first reader in the new
remaining-controls and full-gate verifier. Extend only its explicitly pinned
inventory with the accepted Q01 Version 2 evidence. Verify original bytes
before parsing with `strict_json`; reject duplicate keys/nonfinite values,
unexpected root/types/counts, path escape, missing files or hash differences.
Do not require canonical representation of historical formatted JSON. Keep
the strict canonical reader for live authority, approval, operation and
completion records unchanged. Do not change any historical manifest.

Extend the immutable inventory with the following bindings:

- Accepted decision: [Q01 acceptance and completion proposal](maya_r2_w2c_q01_acceptance_and_completion_proposal.md), pinned at source freeze.
- Q01 V2 `results.json`: `19a7aee57968325a68fa3e29720ae345fcf70e05555d2425780b7648b427669b`.
- Q01 V2 `worker-result.json`: `95871e09b2c6e4ff07c04d4b83b1d6913d13719b3cf5bf4f78ad680246fb3d0d`.
- Q01 V2 freeze: `dde17d8031d075da685320bd01c8def129bc3fcd3aaf1d16f6dda7e4591f39a6`; spent approval `bd62d3faceefb26f53f2edfc3c376963376b8a27631ceaf640f068d8222db515`.
- All 22 evidence entries named in V2 results; original DB digest and absent
  sidecars/scratch residue verified as ordinary file evidence only. Bind the
  prior V2 stop record and both previous attempts as well. Never open a spent
  R1 or historical W2 SQLite database for qualification verification.

Before and after each separately approved sequence verify the same pins,
including all nine R1 ledgers and eight paid reservations from accepted
history. A mismatch blocks continuation; no re-baselining.

### B. Typed file-operation evidence

The retained Q01 trace contains several different event shapes. The validator
currently expects `destination_role` even on native probe and access-check
events, which do not have that field. Correct both standalone `validate_row`
and full-gate `assert_copy_trace` through one observation-side validator,
using the existing trace writer and actual file/SQL observation boundaries.

| Event family | Required validation |
| --- | --- |
| `open` | Exact scoped path/role, integer flags, destination null. Check writable/create/truncate/append bits on original paths. |
| `os.mkdir`, `os.remove`, `os.rmdir` | Exact scoped path/role, flags and destination null. Original changes forbidden except the exact intentional isolated fixture stimulus. |
| `os.rename` | Source path/role and destination role explicitly present; require at least one observed scoped endpoint, destination may be null only when outside the monitored original/scratch set. Reject any rename affecting an original. |
| `exclusive_probe_attempt`, `exclusive_probe_closed` | Scoped original path and role; join attempts and closes. No fabricated destination or flags. |
| `access_boundary_verified` | Scoped scratch path and role, exact SHA256-shaped digest. No fabricated destination/flags. |

Unknown events, wrong shapes or missing required fields fail the check. No
blanket `get()` default that permits a malformed rename, no catching all
exceptions as success, no modification or normalization of the raw trace
files. Count actual copy opens/closes, create/removal, access checks and
original write attempts exactly as before; independently check surviving
inventories. Preserve the intended Q06 fault as one explicitly attributed
original WAL creation, not a general write allowance. Q10 still requires
zero observed protected access. This is supported-path observation, not an
OS-wide sandbox claim.

The existing rename event records a destination *role*, not its path. Keep
it that way for this bounded check; the actual filesystem inventory remains
the independent check. A missing role is not equivalent to a null role.

### C. Q08 unique authorization files

Only the restart authorization/audit label changes: derive it from the full
canonical target ownership key (`owner.key(target)`), with the existing fixed
restart prefix. Compute both distinct, canonical labels before the first
restart authorization; reject any collision. Freeze the target/key/path join
in the row; independently verify each exact authority/audit hash and scope.
Exclusive publication must still refuse existing files; do not overwrite or
delete any prior evidence to get around a collision.

Keep the real provision/enroll setup and pre-fault admission checks, the
actual worker natural exit with retained scratch membership, two different
fresh profiles, both authorized inspection denials and both ordinary bind
admission denials. Both original file inventories unchanged, zero original
SQL/copy/access on restart denial and no prompt/effect. Q08 is not reduced to
calling an internal guard on an ineligible collection. The correction must
still bind both targets to retained residue even when the worker inspected
only the first member. No auto-clean or recovery.

### D. Completion publication and deadline admission

The defect is that `History.complete` can publish `observed` before the
parent checks actual observer closure, trace joins and elapsed time. Separate
the already existing observation of committed facts from permission to
admit another supported operation. Keep one journal/history implementation;
add only one immutable, independent eligibility witness per operation, not
a second business DB or second journal of effects.

**Required sequence:**

1. The ordinary parent uses the existing pinned absolute monotonic command
   deadline and approval-clamped cleanup deadline. Under all required owner
   locks and maintenance authority, independently inspect the actual
   committed state, check owner process/capture/handle closure, operation
   history joins, source identity and all-member postconditions. Validate
   copy trace and actual cleanup before accepting observation evidence.
2. Prepare the existing collective `observed` record only after verified
   facts. Check the original deadline immediately before final rename, and
   capture actual rename outcome and exact final readback time. Readback
   must verify the intended exact record, not just presence or parseability.
   Preserve the actual result even if publication errors or time expires.
   Do not publish a fresh completion or retry an uncertain effect.
3. Verify final observer close, lock release and actual trace evidence within
   that same deadline. The parent independently records the completed fact
   times. If any required fact is missing, late, unverifiable or cleanup is
   uncertain, leave the operation blocked even if the final `observed` file
   exists. No eligible result from the observation alone.
4. Publish a separate, exclusive `eligible` witness only from the already
   verified timely facts. Bind exact operation/manifest, full affected-set
   keys, startup/runner/deadline identity, terminal/ACK and observation
   hashes, observer audit and closure/trace hashes, final readback digest,
   actual observation and closure times. A new supported admission must
   verify both `observed` and this witness, including all timing inequalities
   and joined evidence. Absent, partial, malformed, foreign or mismatching
   witness means blocked. Never synthesize one on restart or repair history.

**Timing distinction requiring explicit review:** the `eligible` witness is
an evidence receipt attesting that observation publication/readback and all
required cleanup actually completed by the original deadline. Its persistence
cannot be used to claim timely observation if those facts were late. Require
the witness publication to be initiated only after verified timely facts and
before the deadline; timestamp the authorization to publish it. If writing
or reading this receipt itself is slow, the reporting path remains unresolved
until its exact bytes can be verified. A valid pre-authorized receipt may be
recognized subsequently because the completed observation and closure facts
were already timely; its later read is not new authority, a new observation,
or an extension of approval. Record late receipt/report publication separately;
do not give healthy command-timing credit to a late return. This explicit
distinction avoids an infinite chain of receipts attesting to the prior
receipt's readback. It does not allow a late *observation* to qualify. If the
operator requires the receipt's own durable completion also to be proved
inside the same deadline as an admission prerequisite, stop for a design
decision rather than silently make that stronger claim.

The observation and eligibility receipt must refer to immutable same-operation
evidence. Publishing a valid observation without the joined receipt never
permits access. Both the parent completion check and `History.joined`/chain
admission must enforce this, including all-member shared targets and restored
enrollment. Do not add a routine automatic recovery worker. Receipt failure
does not retract a committed mutation; return known effects with unresolved
completion and no replay. These are trusted local application facts, not
tamper-proof logs or adversarial process confinement.

#### Preserve C03 fault distinctions

The frozen C03f/g design intentionally allows a durable, valid final
observation to be recognized after the publisher reports an error. Do not
silently turn these into permanent failures or waive timing:

| Observation | Required handling |
| --- | --- |
| C03a/b | Missing mandatory ACK or absent independent observer: no eligibility witness; blocked. |
| C03c/d/e/h/i | Temporary short write, flush, pre-effect rename, temp readback or close failure: original expected temporary artifact/no final publication retained, no witness, blocked. |
| C03f | Rename commits then fault raises. Independent exact read of the actual existing final bytes and full prepublication evidence under the original locks before deadline; no second rename. Timely cleanup permits one eligibility witness, later actual restart verifies it. Record original publisher error, preserve M1/C1 eligible branch only if all proof exists. |
| C03g | Final bytes exist, immediate final readback fault. Independently read the existing exact final artifact within original deadline without republishing; verify cleanup and witness as above. Actual restart independently joins existing evidence. Retain initial readback failure; no mutation replay. |
| C06b | Operator summary failure after valid observation and witness retains completed effect and eligibility. |

For C03f/g the independent read is an evidence read of a pre-existing record,
not retry of the publication or inference of successful initial readback. No
normal admission before the joined timely receipt exists. If the alternate
read cannot finish by the original deadline, retain committed-but-unresolved
effect and fail the expected positive case rather than change its criterion.
Other original 94 expected outcomes remain unchanged. Freeze this adaptation
explicitly in the mapping; do not relabel any already failed run.

## 3. Focused pure-data assertions and revised gate binding

Freeze a small, separate **six-observation pure-data qualification** for the
correction, not a new SQLite experiment. Use only retained JSON trace bytes
and synthetic event/timing records; no SQLite open, host execution, file
mutation stimulus on historical files, network, or real data. Each stimulus
is a separate in-memory fixture. The detailed executable mapping must be
reviewed before any execution:

| ID | Required observation |
| --- | --- |
| F01 | Exact hash-pinned formatted historical manifests and all listed hashes validate; malformed/duplicate-key or digest mismatch variants refuse. |
| F02 | Retained Q01 heterogeneous trace validates event shapes and expected counts, including no original rename/write. Retain original failed result, no Q01 result rewritten. |
| F03 | Remove required rename destination role, inject original-source and original-destination rename, writable original open, or unknown event: each refuses the exact condition. No actual filesystem change. |
| F04 | Two actual distinct canonical Q08 target keys produce distinct restart filenames; same basename cannot collide, wrong-target evidence join refuses. |
| F05 | Timing/eligibility record joins: valid timely observation and closure accepted; late rename, late readback, missing closure, missing/partial/foreign witness or forged join refused. |
| F06 | C03f/g retained-fault classification: verify existing final record and timely evidence permits eligibility; missing/late independent read refuses; no second publication/effect. C03c/d/e/h/i incomplete temporary evidence never eligible. |

Do not claim these pure-data controls establish actual publication durability
or process cleanup: those are mandatory in the 94-case gate. One run of the
six controls only after separate source review and authorization. Stop first
failure; no expanding the fixture inventory while executing. F01 can read the
archived files as ordinary bytes, but must not open them as SQLite databases.

The new remaining-controls qualification entry must:

- Verify exact new source freeze and one-use approval, same extracted Python
  and SQLite binaries, historical pins and operator-accepted Q01 evidence.
- Bind `Q01=accepted_mechanism_only`, original `passed=false`,
  `independent_P7_observed=false`. Never forge a passing Q01 row. Keep the
  reviewed correction assertion results distinct from runtime evidence.
- Execute exactly Q02-Q10 once, in original order, fresh versioned output,
  retain full results and stop first failure. Neither original ten-control
  entry nor Q01 entry may execute. Q09 independently qualifies its own raw
  SQL reference reader, not a replacement Q01.
- Full W2-C entry verifies the accepted Q01 decision and surviving evidence,
  six pure-data controls, nine actual standalone results and exact frozen 94
  mappings before a separately authorized launch. The full gate must satisfy
  actual independent P7-equivalent observer facts for its healthy operations;
  do not transfer those retroactively to failed Q01 or skip original tests.

## 4. Checkpoints and preservation

Design review must resolve the explicit receipt/timing distinction and confirm
the six-control scope before implementation. After separate implementation
approval, archive current sources, implement one consolidated batch and freeze
all 94 acceptance, nine standalone and six pure-data executable mappings. No
execution before consolidated source review and separate run authorization.
If any subsequent gate fails, stop for scope decision rather than another
diagnostic loop. Full W2-C acceptance requires explicit operator decision; W3
is not authorized. Preserve all prior evidence and all nine spent R1 campaigns.
