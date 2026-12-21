# W2-B implementation: source review handoff

The operator authorized implementation and 38 executable mappings for review,
not execution. The new source uses the existing governance gateway, SQLite
retriever, ordinary process ownership and approval-file protocol. No acceptance
case, preparatory fixture, model runtime or provider call was executed.

## Implemented paths

- `r2_snapshot_owner.py`: temporary staging authorization under existing
  destination lock, owner-managed auxiliary handles, unresolved close
  retention and independent restore enrollment under source/backup/target
  locks using the original publication profile and exact receipt/audit pins.
- `r2_business.py` and `r2_store.py`: owner-backed backup/stage/restore
  connections, explicit lease rejection on foreign service calls, actual
  post-publication restore readback and receipt before terminal/acknowledgement.
  The legacy ownerless unit-fixture path is retained; it is not the W2-B
  supported-path qualification.
- `scripts/r2_w2b_host.py`, `scripts/check_r2_w2b.py` and
  `scripts/r2_w2b_submit.py`: host-only commands, ordinary process barriers,
  real SQLite open/close instrumentation, document lifecycle and retained
  historic proof comparison, restore negatives and three manual approval
  moments. The common approval-file module now recognizes a separate W2-B
  run scope without changing the old runner or output roots.

## Review inventory and preservation

- [Executable mapping](maya_r2_w2b_executable_mapping.json): 38 case dispatch
  paths, in the frozen semantic matrix order; implementation assertions are
  in the harness and host source. Not passing runtime results.
- [Source freeze](maya_r2_w2b_source_freeze.json): 78 hashes, including current
  source, mapping, matrix and both interpreter executables.
- All 77 W2-A frozen inputs were independently copied and checked before
  touching shared source, under `.codex-build/r2-w2b-w2a-source-before`.
  W2-A original freeze and acceptance evidence remain unchanged. Changes to
  current shared files are not represented as W2-A source requalification.
- All nine spent R1 ledger hashes match the accepted W1 freeze. No new evidence
  run directory or execution approval record exists.

Static verification: seven Python files parsed; inventory returned 38 rows and
zero unmapped identifiers; all 78 new source hashes match. These checks do
not exercise the authority or publication paths. Review actual coverage of
common assertions, independent startup command authority, lock/handle faults,
receipt schema/closure, stale-proof identity and exact expected per-case effects
before approving execution. In particular no claim of comprehensive recovery,
legacy regression parity, or W2-B completion is made before the gate.

Do not execute the gate until separate consolidated review and approval; the
runner requires an approval bound to the exact freeze hash. No real documents,
build, keys, activation, native turns or API calls.
