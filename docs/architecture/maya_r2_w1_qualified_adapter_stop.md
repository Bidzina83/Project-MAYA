# W1 Revision 4 with qualified console adapter: stop record

The operator accepted seven standalone console adapter controls and authorized
one fresh W1 run with unchanged Revision 4 criteria. The run used
`.codex-build/r2-w1-ordinary-4`. Adapter source hashes and retained Python
hash matched standalone evidence before execution. Nine spent R1 ledger hashes
matched the preceding W1 freeze before and after execution.

W01-W05 passed; W06 failed outer console lifecycle verification. W07-W12
were not executed. No automatic correction or retry was attempted.

W06 retained one approved and byte-matched synthetic fixture receipt, one
reservation, committed delivery and the expected Acme-only cited answer.
The native child exited naturally with code 0; the host report recorded
listeners and review threads closed, database ownership released, terminal
audit completed and no unresolved audit. The report PID matches the adapter's
launched host PID. These product-side observations do not establish complete
W06 acceptance because the outer console adapter did not observe host exit
or terminal EOF. Its 90-second overall watchdog forced worker termination
(worker exit 1). The actual host exit code and natural exit were not observed.
No console transcript was finalized by the worker. The last retained adapter
event was input, while the host subsequently wrote its report and separate
committed-effect record. The cause of the missing terminal observation is
not established; do not infer that the host itself was still running at the
watchdog deadline. A subsequent read-only process lookup returned no running
process for the recorded host, worker or native child PIDs; this is not proof
of natural exit or process-tree cleanup.

The seven standalone controls remain valid for their bounded normal fixture
lifecycle. They did not reproduce the actual Hermes workload's console closure
behavior. The replacement adapter therefore has not qualified integrated W1.
The stop rule applies; do not restart the adapter correction cycle or expand
to W2. Preserve the committed synthetic debit and all evidence, including
the earlier three W1 failures. Review whether interactive automation is a
necessary feasibility dependency before proposing further work.

Post-stop comparison found zero changed frozen sources and zero changed
historical R1 ledgers. No real data, build, credential setup, activation or
provider API calls occurred. W12 independent reconciliation was not executed.
