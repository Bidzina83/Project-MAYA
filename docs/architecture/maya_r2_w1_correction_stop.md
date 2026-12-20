# W1 consolidated correction: stop record

The operator approved one correction of all four findings and stronger W1
assertions, without relaxing the 30-second approval or 34-second no-input
completion bounds. Execution used fresh synthetic state at
`.codex-build/r2-w1-ordinary-2`. The first run and its source snapshots are
retained; pre-correction source copies are in
`.codex-build/r2-w1-correction-source-before`. No Hermes artifact changes.

Source changes: independent fixture pins, matching approval/intent and ledger
readback before send, shared approval deadline, independent effect record,
publication proof failure classification, bounded review/thread observations,
and stronger fixture/assertion checks including stale binding code, source
provenance, restart identities and independent final ledger reconciliation.
These changes are not fully qualified: W10-W12 never executed.

| Observation | Corrected gate |
| --- | --- |
| W01-W08 | Passed strengthened harness assertions |
| W09 | Failed unchanged timeout bound |
| W10-W12 | Not executed (stop rule) |

W09 exact retained monotonic observations, relative to host prompt emission:

| Event | Seconds |
| --- | ---: |
| Review returned | 29.890 |
| Native child exit | 30.411 |
| Terminal audit | 30.417 |
| Servers closed | 30.450 |
| Owner/audit closed | 34.527 |

Outer prompt-to-exit was 34.6568573 seconds and prompt-to-console-close
34.6702589 seconds; host total 67.0918968 seconds, exit 0. The 34-second
criterion failed again. The measured interval between servers closed and
owner/audit closed is 4.077 seconds; it includes port probes, collection
context exit, database close, lock release and audit close. No attribution
to an individual call is established. Native exit 0 was natural, review
threads and listeners were closed, owner cleanup verified, approval expired,
zero reservations, receipts, dispatches, delivery and answer. No timeout
criterion was changed. The exact timing and effects are retained in W09
`exit.json`, `report.json`, `effects.json` and audit. No rerun occurred.

Read-only post-stop hash comparison found zero changed frozen source hashes
and zero changed historical R1 ledger hashes. Nine historical roots and eight
reservations were checked before execution. W12's full reconciliation remains
unexecuted. No real data, packaging, keys, activation or provider API calls.

Decision: the initial and corrective W1 gates failed at the same criterion.
The stop rule is exhausted for this obstacle. Do not continue W10-W12, run
another corrected executable, or advance to W2 without deliberate scope or
runtime decision. The repeated positive native turns remain useful bounded
feasibility evidence, not W1 acceptance or product qualification.
