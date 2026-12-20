# Standalone console adapter qualification

The operator approved independent console automation qualification and changes
only to the test adapter. W1 was not rerun. All three historical W1 failures
remain failures; their evidence remains unchanged.

The Revision 4 runner used pywinpty 2.0.15 `PtyProcess`, which creates a socket
bridge and background reader threads. Its `isalive()` changes `closed` before
`close()` can release resources. W06-W09 reported outer console cleanup false;
the individual failed predicate was not recorded. This is a test-adapter
problem, not proof of a Maya or native Hermes resource leak.

The new test-only `scripts/r2_console_adapter.py` uses the same installed
library's direct ConPTY interface with nonblocking reads in a dedicated
ordinary worker process. It eliminates the Python socket bridge and reader
threads. The parent independently records prompt and notification observations,
input count, child exit status, terminal EOF and worker exit. Normal worker
exit is required for verified release; forced or missing exit evidence fails
closed. On uncertain cleanup no following W1 command is authorized. This is
not production supervision or a process-tree cleanup guarantee.

Standalone evidence: `.codex-build/r2-console-adapter-qualification-1/`.
The exact retained embedded Python executed a small console fixture using
`msvcrt` input, without importing Maya/Hermes or reading business data.
Seven cases were frozen and executed once:

| Case | Control | Result |
| --- | --- | --- |
| C01 | Current approval | Pass |
| C02 | Denial | Pass |
| C03 | Previous approval code | Pass (denied) |
| C04 | Approval with nested ordinary child | Pass |
| C05 | Denial with nested ordinary child | Pass |
| C06 | Full 30-second no-input with nested ordinary child | Pass |
| C07 | New approval after timeout | Pass |

All seven retained natural fixture host exit codes, terminal EOF, worker exit
0, no forced worker termination, and `console_closed=true`. C06 independently
observed notification at 30.040 seconds and complete adapter closure at
30.480 seconds from review opening, zero input. No W1 timing criterion was
changed. These are standalone normal-lifecycle results, not a test of a stuck
or malicious child, the real Hermes workload, or W1's profile lock probe.

After the standalone gate passed, `scripts/check_r2_w1.py` was wired to use
the same adapter for all interactive commands, require verified cleanup for
each, retain the existing notification-time lock probe, and freeze the new
adapter source. Its next output directory is unused. Syntax checks passed;
the W1 runner was not imported or executed. The prior runner copy in
`.codex-build/r2-w1-console-adapter-source-before/` matches its frozen hash.
Comparison against the previous freeze found only the W1 test runner changed
among prior source files, and zero changes to all nine historical R1 ledgers.

No real data, package build, credentials, activation or provider API calls.
W1 remains unaccepted. Review the standalone evidence and adapter integration
before any separately authorized W1 execution.
