# Q01 feasibility version 2 - historical loader correction

Status: source and single mapping for review only. No execution approval.
The authorized first invocation stopped in preflight (`record_format`, exit 1)
before worker creation; see [retained stop record](maya_r2_w2c_q01_feasibility_stop.md).
Its approval is spent even though its original run root is absent. Do not
invoke it again.

## Narrow correction

The [version 2 entry](../../scripts/check_r2_w2c_q01_feasibility_v2.py) is a
versioned copy of the first entry with only the following changes:

- Import the dedicated [historical verifier](../../scripts/r2_w2c_q01_history_v2.py)
  rather than the frozen full-gate verifier. Read exact historical bytes,
  verify each pinned digest before parsing, use the existing `strict_json`
  parser, and validate object shape, inventory counts, canonical relative
  paths and all listed hashes. Do not demand a compact JSON encoding of
  historical source manifests. All original historical pins are retained,
  including later Revision 3 and original Q01 evidence; no historical SQLite
  connection is opened. The strict canonical operation-record loader remains
  unchanged and continues to apply to live authority and operation records.
- Verify the first Q01 freeze, its four inputs, spent approval and stop record
  in addition to the prior inventories. Refuse if its historically absent
  output root has appeared.
- Use a new observation ID, mapping, freeze, separate approval and exclusively
  allocated output root `.codex-build/r2-w2c-q01-feasibility-2`. Allocate the
  single-run root before historical preflight so even a failed verification
  consumes the new run and emits a P1 failure result without a worker.

There is no change to copy inspection, original WAL initialization, ACL
comparison, owner locks, SQLite access, the exact synthetic grant, worker
or parent assertions, 90-second command window or accepted profile. The
single frozen control is still R3-Q01; no other standalone or W2-C case can
be invoked. The [version 2 mapping](maya_r2_w2c_q01_feasibility_mapping_v2.json)
changes only revision and run identity/output. Review against the original
entry rather than qualifying a new product mechanism.

The [new source freeze](maya_r2_w2c_q01_feasibility_freeze_v2.json) binds these
new inputs and the unchanged 113-input corrected Revision 3 freeze. The
previous 4-input Q01 freeze, all four earlier archives (85, 95, 103 and 109
inputs), Q01 failure and nine R1 campaigns remain preserved. No approval
for version 2 exists. No test execution or database operation was performed.
Source review and explicit separate permission must precede a single run.
Stop on the first failure; no new diagnostic loop or broader gate advance.
