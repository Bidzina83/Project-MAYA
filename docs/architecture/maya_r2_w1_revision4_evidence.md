# W1 Revision 4 qualification: stopped

The operator approved Revision 4 implementation and one fresh synthetic run.
The gate ran in `.codex-build/r2-w1-ordinary-3`; both prior runs and their
frozen evidence remain unchanged. Pre-Revision-4 scripts are preserved in
`.codex-build/r2-w1-revision4-source-before`.

The implementation emits an expiry notification from the existing model gate
before final cleanup. The runner observes the console message independently
on the same monotonic clock, records zero input, probes the actual collection
profile lock while cleanup is pending, and retains timing evidence before
asserting the limits. The existing admission guard also refuses a repeated
admission on the expired turn. No Hermes artifact or provider changes.

| Observation | Result |
| --- | --- |
| W01-W08 | Passed strengthened harness assertions |
| W09 | Failed console cleanup verification |
| W10-W12 | Not executed (stop on first failure) |

W09 timings in seconds from the actual review-window opening:

| Event | Observed |
| --- | ---: |
| Approval expiry observed | 30.007 |
| Operator notification independently observed | 30.007 |
| Native child exit | 30.560 |
| Terminal audit | 30.566 |
| Servers closed | 30.607 |
| Listener port probes finished | 34.695 |
| Database closed | 34.706 |
| Lock release verified | 34.706 |
| Audit/owner closed | 34.712 |
| Host exit observed | 34.941 |
| Outer console cleanup attempt finished | 35.470 |

The 30-second authority deadline was unchanged; no input, reservation,
dispatch, fixture receipt, delivery or answer. Expiry notification met its
34-second bound. Pending profile lock probe refused; repeated gate admission
refused. Native child exited naturally with code 0, review threads and
listeners closed, owner cleanup verified, terminal audit recorded expiry.
Host exited with code 0 within 45 seconds. However, `console_closed=false`
was recorded in `W09/console-timing.json`: the conjunction of outer console
reader thread, winpty reader thread and socket closure was not established.
The individual predicate values were not retained, so the exact failed
component is unverified. Elapsed time alone cannot establish cleanup.
The assertion at `scripts/check_r2_w1.py` stopped the gate before W10-W12.

This is not another measured violation of the former 34-second host-close
bound. It is a distinct unverified console-automation cleanup observation.
Do not assume an actual Hermes or host resource leak from that observation.
No further correction or rerun occurred. W1 remains unaccepted.

Independent read-only comparison found zero changed frozen source hashes
and zero changed historical R1 ledger hashes (nine roots/eight reservations
verified at freeze). The full W12 reconciliation remains unexecuted.
No real data, build, credential setup, activation or provider API calls.
Stop for deliberate review, no automatic retries or W2 advance.
