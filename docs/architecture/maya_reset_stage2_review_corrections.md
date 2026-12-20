# Stage 2 Consolidated Review Corrections

Date: 2026-12-11. User approved fixing all four review findings together and
rerunning the bounded synthetic acceptance tests. This does not activate the
installed product, business memory, connectors, real inference or containment.

The user subsequently accepted these bounded results and authorized Stage 3
design on 2026-12-11. This acceptance retains all stated exclusions and is not
authorization to implement Stage 3 or activate business memory with real data.

## Correction Contract

1. Dispatch intent is a **prepared** audit record, not proof that bytes were
   sent. Recheck the monotonic approval deadline and cancellation request after
   persistence completes, before committing one dispatch. An expired prepared
   intent ends with zero attempts and a terminal expiry record. The intent alone
   must never be counted as a completed dispatch.
2. Response delivery has a separate commitment under the cancellation lock.
   Check cancellation before and after durable preparation, then commit before
   the bounded socket write. Cancellation before commitment prevents answer
   bytes. Cancellation after commitment cannot retract bytes already in flight;
   record delivery_committed=true and withhold a successful host outcome.
3. Host finalization joins native and broker results and writes exactly one
   terminal_outcome when auditing is healthy. It contains outcome/reason,
   native success flags, request digest/byte count, response digest, committed
   attempt count and delivery status. Finalization is idempotent, revokes the
   credential and survives cleanup without rewriting completed as uncertain.
4. Every real-agent acceptance case requires an exact reason, native
   completed/failed flags, attempt/receipt counts, delivery status, audit health
   and the exact audit-event sequence. A wrong-reason failure cannot pass just
   because no answer was returned.

An audit error marks audit_unresolved and blocks further dependent release.
If the terminal write itself fails, host success is withheld even if native
Hermes already consumed a committed response. Do not fabricate a durable terminal
receipt or claim that delivered bytes were undone. Failure before the write in
the harness leaves no terminal record; a real partial write/fsync failure may
leave unacknowledged bytes. Their mere presence does not prove durable success.

## Evidence Scope

Source changes are confined to the experimental gate and acceptance harness.
The Hermes fork and production interfaces/pins remain unchanged. Previous
Stage 1 and Stage 2 evidence directories are preserved; they are not relabeled.

Focused regressions include expiry during audit persistence, cancellation
between execute and the HTTP write, cancellation during delivery preparation,
cancellation after delivery commitment, terminal-record uniqueness, terminal
audit failure and stable completed outcomes after cleanup. They use deterministic
ordering/injected audit faults. Existing public Agent API tests remain separate.

The real-Hermes harness adds three cases to the previous ten: expiry during
intent persistence, cancellation immediately before delivery commitment, and
terminal audit failure after the native positive response. It checks the source
and installed dependency inventory against Stage 1 before running and freezes
the new pilot source. No installer or external inference is involved.

Evidence directory: `.codex-build/reset-stage2-20261211-review-fixes/`.
Full uv.lock reproduction, arbitrary filesystem crash recovery, malicious
same-user isolation, cooperative native interruption and Stage 3 memory remain
outside these tests. Bounded result acceptance is a separate review decision.

## Completed Verification

42 tests passed: 37 focused gate/regression cases plus five unchanged public
Agent API tests. The first focused run exposed a test still expecting the
delivery fault during execute rather than the new deliver operation; its boundary
assertion was updated. No failing test was relabeled. Final pytest output had
one cache_dir configuration warning with the cache plugin disabled, no skips.

All thirteen actual pinned-Hermes cases passed on the first revised acceptance
run, with natural child exits and assertions on exact reasons, native flags,
receipt/digest counts, delivery commitment and audit sequences. No broad
"failure with no answer" assertion substitutes for the intended outcome.

| Case | Receiver receipts | Audit records | Terminal records | Exact reason |
| --- | --- | --- | --- | --- |
| Approve | 1 | 7 | 1 | completed |
| Operator deny | 0 | 4 | 1 | operator_denied |
| Policy deny | 0 | 3 | 1 | policy_denied |
| Approval expires | 0 | 3 | 1 | approval_expired |
| Cancel before dispatch | 0 | 3 | 1 | cancelled |
| Cancel after receipt | 1 | 5 | 1 | cancelled_after_dispatch |
| Audit fault before dispatch | 0 | 3 | 0 | audit_or_gate_failed |
| Audit fault after dispatch | 1 | 4 | 0 | audit_or_gate_failed |
| Upstream unavailable | 0 | 5 | 1 | upstream_uncertain |
| Malformed response | 1 | 5 | 1 | response_invalid |
| Approval expires during audit write | 0 | 5 | 1 | approval_expired |
| Cancel before delivery commitment | 1 | 7 | 1 | cancelled_after_dispatch |
| Terminal audit fault | 1 | 6 | 0 | terminal_audit_failed |

In the final row native Hermes completed and consumed the previously committed
response. The host outcome is uncertain with answer=null, delivery_committed=true
and audit_unresolved=true. No claim that those bytes were retracted is made.
Only the approve case publishes a successful host answer. In the expiry-during-
audit case an intent exists but committed dispatch count is zero, proving why
prepared intent records cannot be counted as dispatch effects.

Independent post-run readback checked all thirteen results, exact terminal counts
for healthy/unresolved auditing, actual run_agent module paths and frozen pilot
source hashes. Hermes remains at the original reviewed commit with a clean
worktree. Dependency inventory was verified against the retained Stage 1 freeze;
no packages, production pins, installed routes or old evidence were changed.

Freeze SHA256:
`3bf9b21134797faaba86b812842600bac6d4f8a210bb1773cebafd6b862fca94`.
Results SHA256:
`67e237b48e71dc20766658ab4c2015bdeca2dd5db107faf8dd7298a6eb2561d8`.

These results close the four reported findings for this bounded profile. They
do not certify all HTTP edge cases, power-loss recovery or indefinitely stalled
filesystem calls. Readiness for broader Stage 2 acceptance remains a deliberate
result review, not automatic production or Stage 3 authorization.
