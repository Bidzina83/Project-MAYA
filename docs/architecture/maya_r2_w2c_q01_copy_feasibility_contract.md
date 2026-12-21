# W2-C: Separate Q01 verified-copy feasibility qualification

**Status:** design for review only. The operator approved separating Q01
from the ten-control sequence; no implementation or execution is authorized.
No real data, builds, keys, activation or provider calls. Production remains
blocked under Product Specification V3 and the trusted-runtime release plan.

## 1. Decision and scope

The original direct WAL inspection Q01 failed, leaving an empty WAL and an
SHM file. Revision 3 proposes inspection of a verified disposable copy of a
closed, sidecar-free authoritative database, rather than opening the original
in SQLite. The original failure remains a failure.

The ten-control candidate is not ready for execution. The consolidated
review identified two open findings after its correction batch:

- Q08 restart authorization evidence uses the common database basename as
  a filename component, so the two members collide on the second publication.
- The parent observer can publish completion before its final deadline
  assertion, leaving a late completion record after a failed timing check.

Do not fix either finding in this experiment. The stop rule is active, and
the operator made a deliberate scope decision to answer the simpler
feasibility question first:

**Can the existing WAL store be naturally closed, inspected through an exact
verified disposable copy, and left physically unchanged, using the frozen
corrected Revision 3 implementation on the intended Windows runtime?**

This is one positive synthetic observation, named `R3-Q01-FEASIBILITY-1`.
It applies the original R3-Q01 criteria from the
[Revision 3 contract](maya_r2_w2c_verified_copy_revision3_contract.md) and
[ten-control matrix](maya_r2_w2c_verified_copy_revision3_controls.md), without
claiming the entire sequence is ready. No Q02-Q10, Q08 fixture preparation,
W2-C recovery command, completion publication, fault injection, native Hermes
turn or full acceptance case is in scope. The 94-case and ten-control
requirements are preserved, not reduced or replaced.

## 2. Frozen source and minimum execution design

Use the exact corrected Revision 3 source:
[113-input freeze](maya_r2_w2c_source_freeze_v3_corrected.json), SHA256
`59da3daaaaecc5bc5ad08f883ec15a898d3a54c0bad96446b5733eb8f6d153b5`.
Keep its [94 mappings](maya_r2_w2c_executable_mapping_v3_corrected.json),
[ten mappings](maya_r2_w2c_readonly_mapping_v3_corrected.json), scripts,
runtime, and approval paths unchanged. Do not modify the product store,
inspection, ACL comparison, ownership or SQL validation implementation.

The implementation checkpoint may add one small separate qualification entry
and its own source/observation manifest. Reuse the existing `R3-Q01` stimulus,
`run_control` and `validate_row` in `scripts/check_r2_w2c_readonly.py` with a
fresh dedicated output root, or call their existing underlying positive path
unchanged if required to preserve their evidence contracts. Do not call the
ten-control `main`, change its mapping or create an approval for it. No new
copy mechanism, process supervisor framework, policy engine, SQLite reader,
or test-only bypass. The mechanism under test must remain the actual
`inspect_locked` / `copied_store` / `verified_copy` implementation, with the
corrected access comparison and evidence hooks. Static source review must
confirm this exact call path and no fall-through to another control.

Use exactly the previously frozen extracted CPython 3.13.14 / SQLite 3.50.4
runtime from the L6 Default-Off Candidate 1 extraction, including its
executable, Python DLLs, SQLite extension/DLL, `_pth` and archive hashes.
Ordinary local Windows process, same user and existing local data boundary.
No dependency installation or runtime adjustment. No real business content:
one newly initialized empty schema-3 WAL database and synthetic actor only.

Proposed new output: `.codex-build/r2-w2c-q01-feasibility-1`, exclusively
created once. A new separate approval must bind the exact reviewed entry,
parent freeze hash, runtime and single observation ID. Existing approvals
cannot authorize this experiment. Source review and explicit execution
approval are separate. Before actual execution verify no previous run root
or spent approval is reused. The parent uses the existing ordinary process
lifecycle with a single pinned 90-second overall deadline, capture and actual
owned process-handle closure; the child inherits that same deadline, never a
renewed per-copy window. No human console interaction is required. The
standalone synthetic grant is not a business operation or provider approval.

## 3. One observation: mandatory checks

All steps must pass, in order. The phases are evidence checkpoints within
one observation, not independent test runs or permission to retry.

| Phase | Action | Required evidence |
| --- | --- | --- |
| P1 | Verify approved source, runtime, fresh output scope and historical integrity | Exact hashes and one-case mapping; new synthetic owner namespace; start/deadline; no full-gate approval or entry. |
| P2 | Initialize through the existing writable `R2Store` lifecycle under the real owner lock | Actual schema 3 and WAL mode, initialized collection ID, unbound authority, no pending or business records, observed connection close and lock release. Record immediate post-writer-close main file identity/length/SHA256 and exact WAL/SHM/journal inventory before any inspection. All original sidecars must be absent. |
| P3 | Reacquire the target lock, validate the exact pinned synthetic maintenance grant and durable audit readback | Original canonical target, actor and inspection ID joined; exact allow before any protected inspection read/copy/SQL; lock held, no live original store, successful native exclusive-open/close probe. Refuse if any original sidecar exists. |
| P4 | Create and verify the invocation-owned scratch directory and empty copy | Native access-boundary checks for collection parent, scratch directories and original/copy file; no ACL modification. Distinct file identities, identical bytes/length/SHA256 after copy close. Original identity/digest/sidecars unchanged at the pre-SQL boundary. Preserve actual permission-check result, not a claimed success. |
| P5 | Perform the real copy inspection | Exactly one actual SQLite attempt/open/close on the verified copy with URI `mode=ro`, query-only enabled and read back before schema reads. Exact initialized ID, unbound authority, no pending records, independent expected empty catalog/record/FTS logical hashes, integrity `ok`; physical hash refers to the original. No SQLite open of original during inspection, no fallback, retry, checkpoint or journal-mode change. |
| P6 | Verify closure, copy cleanup and original preservation | Actual copy connection close; copy main identity/length/hash unchanged, record actual copy sidecar inventory even if empty. Remove only invocation-owned copy and allowed scratch artifacts; verify absence and original identity/length/hash/sidecar inventory unchanged under locks. No original journal/publication changes, new protected effects or unexpected residue. Verify actual file operations independently of the returned status. |
| P7 | Finish and retain evidence | Release locks; observed natural child exit and actual process/capture handle closure within the pinned overall deadline. Verify evidence hashes and historical preservation. Record `passed` only after all required facts are available. |

Use exact initialized expected state from writer setup and existing schema
expectations, never derive expected results from the inspected copy. Trace
setup SQLite operations separately from inspection. Compare all original
before/after fingerprints, and preserve independent file-open/create/remove
and native closure/access observations; allow only expected scratch changes.
This is bounded supported-path I/O observation, not kernel-wide monitoring or
tamper-proof proof. Do not read document files or use Hermes, model or network
interfaces. Keep diagnostics redacted: only scoped IDs, hashes, sizes, phase,
bounded reasons, paths under the synthetic fixture and timings. No raw
security descriptors, secrets or business content in the operator report.

No successful observation may depend on deleting a source sidecar, changing
its permissions, converting journal mode, copying a dirty original, using
`immutable=1`, or invoking repair. Ordinary scratch file disposal after the
actual verified close is part of this inspection, not a recovery operation.

## 4. Failure evidence and result contract

Retain one versioned result record even on failure, with source/runtime
binding, the first failed phase and named assertion, exact bounded reason,
expected/observed values where safe, elapsed time and all facts collected up
to the failure. Include explicit unavailable fields rather than defaulting
them to zero. Record actual process exit/forced-stop separately from logical
result. A worker report or exit zero alone cannot pass. Record file inventory
and hashes for surviving evidence and verified disposal observations for
temporary files that no longer exist. If evidence publication itself fails,
preserve available artifacts, leave the result unresolved and stop.

Retain original synthetic artifacts and any unexplained scratch residue;
do not remove or alter them to diagnose a failed prerequisite. Normal copy
cleanup may occur only under the frozen mechanism's verified-close and
identity rules. No auto cleanup of failed residue on restart. Parent must not
continue into another control after timeout, error, missing evidence or
uncertain cleanup. A forced process stop is not a healthy close or pass.

## 5. Decision point after one authorized run

| Outcome | Decision |
| --- | --- |
| All P1-P7 pass | Accept the narrow copy-inspection mechanism on this exact synthetic Windows profile, subject to separate evidence review. Decide whether it is worth continuing with a consolidated plan to resolve Q08 naming and pre-publication deadline findings. No automatic authorization of that work or any remaining test. |
| Original sidecar after normal writer close, or original closure cannot be established | The clean-source premise is unqualified. Stop; consider rollback-journal mode for newly created collections under a separate design, or defer the maintenance capability. Do not convert existing databases. |
| Access comparison fails | Stop; distinguish the native descriptor failure from SQLite feasibility. Review whether the supplemental access-boundary mechanism is compatible with the already approved local trusted-runtime policy; no automatic permission change, ad hoc workaround or replacement run. |
| Copy/readback/cleanup/deadline/evidence fails | Stop and retain the exact boundary. Reconsider the SQLite inspection configuration or narrow/defer the affected capability in a separate explicit decision. No diagnostics loop. |

**A pass is not W2-C acceptance.** It establishes only the clean single-member
positive mechanism; collective admission and residue, negative sidecar and
ownership controls, copy modification, readback failure and independent
reference-reader qualification remain unexecuted. The two open source
findings remain open. All ten-control and full 94-case requirements must be
met before W2-C can be accepted; whether this evidence can be reused by a
later exact frozen sequence requires explicit review, not automatic credit.

## 6. Preservation and next checkpoint

Preserve the corrected 113-input freeze, archived 109-input Revision 3 and
103-input Revision 2 freezes, failed original Q01 and all W1/W2-A/W2-B
evidence. All nine spent R1 campaigns and eight paid reservations remain
unchanged. Verify their accepted ledger file hashes without opening historical
databases. No reset, overwrite, historical artifact cleanup or production
pin/configuration change.

Prepare the separate entry and freeze only after contract review and explicit
implementation approval. Then review the exact source and one-case mapping
before requesting permission for one execution. Neither this contract nor
preservation verification is execution approval.
