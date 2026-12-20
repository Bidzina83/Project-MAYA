# W1 ordinary workflow: first execution

The operator approved Revision 3 and W1 implementation and one synthetic run.
The source-only harness uses the retained native snapshot probe, ordinary host
processes, owner-thread SQLite, immutable context and the existing offline gate.
The historical supervisor profile retains its original default behavior.

Evidence: `.codex-build/r2-w1-ordinary-1/freeze.json`, per-command reports,
console transcripts, audit logs, and `results.json`. No replacement run occurred.

| Observation | First-run status |
| --- | --- |
| W01 | Harness passed: provisioned unbound collection |
| W02 | Harness passed: normal read refused |
| W03 | Harness passed: separate enrollment and console binding |
| W04 | Harness passed: denied binding, independent unbound readback |
| W05 | Harness passed: two committed imports, close/reopen |
| W06 | Harness passed: native cited answer, one reservation and receipt |
| W07 | Harness passed: independent restart, fresh approval and one new receipt |
| W08 | Harness passed: denial, zero reservation/receipt/delivery |
| W09 | Failed outer timing assertion; terminal expiry and zero effects observed |
| W10-W12 | Not executed under stop rule |

W09 audit timestamps: validation/policy at 10:58:06 UTC, terminal expiry at
10:58:36 UTC. Child exit 0, listeners closed, one review and native request,
no reservation, send, delivery or answer. The outer assertion measures elapsed
time from observed console prompt through process exit and console close;
it did not satisfy 29-34 seconds. Exact elapsed value was not persisted
before the assertion, so neither the size nor the cause of the overrun is
established. Do not infer that native cleanup was the cause.

The eight passing harness rows are bounded evidence, not consolidated contract
acceptance. In particular, the unbound test does not independently instrument
protected reads, bind does not exercise stale-code substitution, and final
reconciliation and the intent-readback fault have not run. The synthetic native
probe also retains its existing diagnostics; this is not release log qualification.
Review timing instrumentation and mandatory assertions before authorizing any
correction. Do not relax the deadline or rerun automatically.

A separate read-only R1 verification confirmed nine spent roots, eight
reservations, matching bound historical hashes, no active approvals or credentials.
No real data, build, key setup, activation or external provider calls occurred.
W1 is not accepted; W2-W4 remain blocked pending deliberate review. No change
to the trusted-runtime limitations or release scope.
