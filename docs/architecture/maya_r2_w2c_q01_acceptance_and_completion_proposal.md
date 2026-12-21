# W2-C: Accepted SQLite mechanism and proposed completion path

**Status:** the operator accepted the bounded SQLite results of Q01 Version 2.
This records that acceptance and proposes the next design decision only. No
implementation, execution, build, real data, key, activation or provider call
is authorized. All original qualifications and gates retain their own status.

## 1. Accepted evidence

The original direct WAL Q01 remains failed. Separate Q01 Version 1 remains
stopped in preflight. Separate Version 2 remains formally failed (exit 2,
P6 evidence validator `KeyError: 'destination_role'`). The operator accepted
its independently reviewed **bounded copy-inspection mechanism**, not the
complete original qualification or a successful P7 observation.

Evidence: `.codex-build/r2-w2c-q01-feasibility-2`.

| Retained item | SHA256 |
| --- | --- |
| `results.json` | `19a7aee57968325a68fa3e29720ae345fcf70e05555d2425780b7648b427669b` |
| `worker-result.json` | `95871e09b2c6e4ff07c04d4b83b1d6913d13719b3cf5bf4f78ad680246fb3d0d` |
| [Version 2 freeze](maya_r2_w2c_q01_feasibility_freeze_v2.json) | `dde17d8031d075da685320bd01c8def129bc3fcd3aaf1d16f6dda7e4591f39a6` |
| Original synthetic DB | `efe9222c49023a95f5989dc85d020986beb883819e2113354a1c77c3646c9452` |

Independent offline review established exact maintenance authorization, clean
WAL-mode schema-3 original after natural writer closure, distinct copy file
identity and identical 65,536-byte content, successful Windows access-boundary
checks, one actual copy-only read-only connection with query-only established,
integrity `ok`, exact unbound identity and empty logical state. SQLite produced
an empty WAL and 32,768-byte SHM on the disposable copy only; actual copy and
sidecar removal was observed. Original fingerprints and sidecar absence were
unchanged, no original write/rename was observed, original journal inventory
unchanged, and no scratch residue survived. Parent recorded natural process
exit, handle/capture closure in 5.106 seconds against 90 seconds. Independent
file hash and inventory checks after stop confirmed these retained facts.
All 22 evidence hashes matched. The scheduled parent P7 lock reacquisition
did not execute; do not manufacture that evidence or grant it timing credit.

See [Version 2 stop record](maya_r2_w2c_q01_feasibility_v2_stop.md). Preserve
the original failed result bytes and approval. The feasibility decision is
now closed positively for the tested synthetic single-member Windows profile.
Keep WAL and the verified-copy product mechanism; do not repeat Q01, introduce
rollback-journal mode, retry it under another harness or qualify real data.

## 2. Recommended simplest sufficient completion path

Use the existing W2-C corrected Revision 3 architecture, retain all 94 original
acceptance observations, and finish the nine remaining standalone controls.
Do not start another broad redesign or add a separate missing-P7 Q01 run.
The only new work should be one consolidated source/evidence correction and
a versioned revised gate binding. This is a proposed plan for approval, not
authorization to edit or run. Keep accepted W1/W2-A/W2-B behavior unchanged.

### Step A - Consolidated focused correction and static review

1. **Historical verifier:** reuse the Version 2 hash-first historical JSON
   loader for future gate history checks. It verifies pinned raw bytes before
   using strict JSON parsing and checks every inventory entry. Do not change
   the canonical live operation-record reader or rewrite archived manifests.
   Keep the already qualified product inspection code unchanged.
2. **Heterogeneous trace events:** validate the event-specific schema. Require
   `destination_role` for rename events (and the other keys actually required
   for that event); native probe/access-boundary events legitimately omit it.
   Do not globally fill missing fields or ignore malformed rename events.
   Apply the same narrow validator to both standalone and full-gate trace
   joins, including the parent reference reader. Use the exact retained Q01
   trace as one immutable data fixture for offline assertion-only verification;
   this never opens a database or runs Q01. Preserve original failed evidence.
3. **Q08 filename:** bind restart authorization/audit filenames to the unique
   full canonical target key, not `target.stem` (both are `business.sqlite3`).
   Retain independently enrolled, otherwise admissible original collections,
   actual owned process exit, both fresh-profile inspections and actual bind
   admission refusals; no fixture-history fabrication or loosened assertion.
4. **Deadline and completion eligibility:** enforce the original command
   deadline inside the final observation publication before commit/rename,
   and verify final readback and closure within the same bound. Define a
   fail-closed independent eligibility marker/join for publication uncertainty
   so a late rename/readback or error cannot make an operation admissible when
   the required timing/evidence was not established. Preserve actual committed
   effects. Review the exact C03 publication-boundary outcomes; never silently
   alter an existing expected case, fake rollback or extend the deadline.
   Keep approval expiry, cancellation and all prior governance requirements.

The new gate freeze must bind the existing accepted Q01 evidence and one exact
explicit post-hoc acceptance record, distinguish the missing P7 fact, and
forbid treating Q01's `passed:false` as `true`. Freeze the nine remaining
standalone executable mappings, the unchanged 94 case IDs and the revised
source. The original ten-case mapping, failed results, freezes, and approval
files remain historical and immutable. No old approval authorizes new runs.

Perform static review of the corrections and exact mappings before any
execution. For the trace-validator defect, prefer small pure-data assertion
checks on the retained trace and malformed event variants (no SQLite/runtime
execution) under separate approval. Verify original-write and rename detection
still reject; a schema mismatch must fail closed rather than be ignored.

### Step B - One remaining standalone sequence (Q02-Q10)

The new qualification entry should verify the accepted Q01 evidence hashes
without replay, then run only the following nine observations once in order,
stopping on the first unexpected failure:

| Controls | Purpose and unchanged required result |
| --- | --- |
| Q02-Q04 | Empty WAL, SHM and second-member journal: refuse before any copy/SQL, retain originals and sidecars. |
| Q05 | Changed copy bytes: refuse before SQL, verify exact scratch disposal and unchanged original. |
| Q06 | Original changes during inspection: discard new state, retain original artifact, refuse subsequent inspection. |
| Q07 | Readback failure: actual close, cleanup, no accepted state or completion. |
| Q08 | Cleanup fault: actual residue, both otherwise admissible targets blocked across restart/profile with zero unauthorized reads/effects. |
| Q09 | Independent raw-SQL fixture reader on verified copy; unchanged original and cleanup. |
| Q10 | Missing original lease: zero protected file access, copy, SQL or allocation. |

Use the same pinned extracted Windows runtime, single-use authorization,
fresh synthetic fixtures and retained per-control evidence. Do not rerun
the original four-control or ten-control runner. Q09 is an independent
reader observation, not a repeat of the already accepted Q01. The full gate
must bind nine new results plus accepted Q01 mechanism evidence, not demand
a fabricated ten-pass historical report. Review all results before the next
decision.

### Step C - One full W2-C gate after separate approval

All 94 frozen S05/C01-C06 observations remain mandatory. They exercise the
actual collective governance and recovery workflow, including normal
operation, restart, interrupted operations, sidecar refusal, exact maintenance
authority, evidence failure and independent final closure. The full gate's
ordinary healthy initialization and completion checks will establish real P7
observer reacquisition, persisted observation and timing on those operations
without a dedicated Q01 rerun. They do not retroactively repair the missing
P7 observation in Version 2. Do not give W2-C acceptance merely because the
SQLite mechanism works.

## 3. Decision points

| Checkpoint | Proceed when | Otherwise |
| --- | --- | --- |
| A: source review | Exact four focused corrections and all mappings are acceptable, with no unresolved pre-execution mismatch | Stop and review whether remaining maintenance scope can be narrowed; no automatic fixes. |
| B: nine controls | 9/9 pass, actual evidence and prior hashes verified | Stop on first failure; preserve it, decide whether to defer the affected capability or choose a revised recovery scope. |
| C: full gate | 94/94 pass and evidence independently reviewed | Stop and make deliberate product/scope decision; no automatic correction loop. |
| W2-C acceptance | Explicit operator acceptance of complete bounded evidence | W3 remains unauthorized. |

The first step is approval of the completion proposal, then a precise focused
correction contract if needed for the deadline/publication boundary. Do not
implement until separately approved. No real documents, product release,
build, key or API call. Retain the original and revised source/acceptance
histories, all spent approvals, all W1/W2-A/W2-B evidence, and all nine spent
R1 campaigns. Preparation verified all 22 Version 2 evidence hashes, 113
parent source hashes and nine paid-history ledger hashes; no historical
database was opened or modified.
