# Q01 feasibility: stopped at pre-execution integrity check

The operator authorized one invocation of the reviewed separate Q01 entry.
It exited with code 1 before allocating its run directory or launching its
worker. The approval is spent for this authorized invocation; do not reuse
it even though the expected fresh-run marker was never created.

- Source freeze SHA256: `a83fffbc9fe7253a3da51acddd33a1f1b422f0e8822d11bb80d882c827963acc`.
- Approval SHA256: `bf505e9936d27571e5e04ac6055bd6be3f74ab68ab73ccf486f6ee970425d6e4`.
- Command: pinned extracted Python, `-I -B scripts/check_r2_w2c_q01_feasibility.py --execute-reviewed`.
- Result: preflight blocked; Q01 mechanism not executed or qualified.
- No worker result, Q01 run directory, or other gate output exists.

Retained console failure (paths shortened to repository-relative names):

```text
scripts/check_r2_w2c_q01_feasibility.py:172, parent
    mapping,provenance=manifest(); verify_prior()
scripts/check_r2_w2c.py:636, verify_prior
    assert all(sha(rev2/p)==h for p,h in read(rev2freeze)['files'].items())
src/project_maya/memory/r2_recovery.py:33, read
    require(type(value) is dict and encoded(value)==raw,'record_format')
src/project_maya/memory/r2_recovery.py:27, require
    raise ActionDeniedError(reason)
project_maya.governance.ActionDeniedError: record_format
Q01 exit: 1
```

The reviewed preflight calls the strict canonical operation-record loader on
the preserved Revision 2 source freeze, which is formatted JSON rather than
that loader's exact compact encoding. The archived freeze hash check already
passed before this call; this is a loader/format mismatch, not evidence of
historical tampering or SQLite incompatibility. Independent PowerShell hash
verification after stop: 4/4 Q01, 113/113 corrected parent, 109/109 archived
Revision 3, 103/103 archived Revision 2, all three original Q01 artifacts
and all nine spent R1 ledgers match. No historical database was opened.

The stop rule applies. Preserve the approval, frozen source, and this stop
record. No automatic rerun, correction, further standalone control, W2-C
gate, build, key or provider call. SQLite verified-copy feasibility remains
unknown; a separate deliberate decision is required before further work.
