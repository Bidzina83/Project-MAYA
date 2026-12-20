# Revision 6 focused publication/source correction

The operator accepted 34 bounded source controls and approved the combined
publication-race and frozen-source correction. W1 execution remains prohibited.

The helper verifies the frozen source inventory, required integration files,
canonical paths and each exact SHA256 before submitting. A short bounded
Windows byte-range lock serializes final decision publication with host
terminal closure; the helper rechecks current challenge and terminal/consumed
state under that lock. A helper that loses the race cannot publish afterward.
The host retains expiry/cancellation checks and durable single-use consumption;
the lock is cooperative trusted-runtime coordination, not containment.

**38 source-only tests passed**: the previous 34 plus four targeted controls
for changed source, missing required inventory entry, terminal winning the
publication race and concurrent writer exclusion/lock release. The latter
uses actual Windows byte-range locking in disposable source-test fixtures;
the race test injects a terminal write at the lock acquisition boundary.
AST syntax verification passed. These do not qualify a live W1 workflow or
arbitrarily blocked local I/O. No native host or real operator helper was
executed as a W1 command.

New `scripts/r2_w1_approval_file.py` SHA256:
`a7e2b25abd45d7da15b9296410ceae93f7f6a3a20c49b761edcf629d614c3654`.
Other Revision 6 source checkpoint files unchanged. Prior adapter and tests
preserved in `.codex-build/r2-w1-approval-file-correction-source-before`;
prior adapter hash matches its frozen checkpoint. Nine spent R1 ledger hashes
unchanged, future run root absent. No build, real data, credentials,
activation or provider calls. Review before separate W1 approval.
