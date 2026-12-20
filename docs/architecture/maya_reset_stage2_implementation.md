# Stage 2 Synthetic Implementation And Evidence

Date: 2026-12-11. User authorized the Stage 2 design and bounded synthetic tests.
This is an experimental implementation, not installed product activation.

This report preserves the initial implementation snapshot. The subsequent
[consolidated review corrections](maya_reset_stage2_review_corrections.md) fix
expiry/delivery races, terminal audit gaps and permissive negative assertions.
Their new evidence must not be confused with the original ten-case run below.

## Components

- `src/project_maya/pilot_model_gate.py`: loopback-only model endpoint, ephemeral
  per-turn credential, immutable request review, single-use state, existing
  PolicyAuthorizationGateway decisions, pilot AuditRecord persistence with full
  write checks/flush/fsync, finite errors and typed native/broker outcome join.
- `scripts/accept_maya_reset_stage2.py`: real pinned AIAgent processes, native
  non-streaming/client-factory seams, independent synthetic upstream receipts,
  fresh profiles and isolated sanitized environment. Operator inputs and audit
  faults are deliberate test callbacks, not actual human approval sessions.
- `tests/test_pilot_model_gate.py`: real loopback HTTP plus focused lifecycle,
  concurrency, strict body, replay, auth, audit and native outcome tests.

Neither installed LocalAPI routes nor existing Hermes adapter return types were
changed. Typed outcome handling is in the experimental host through gate.classify;
the older product adapter is still unsuitable for this pilot without that join.
No Hermes source, production pin, installer, secret backend or network rule changed.

## Scope And Binding

Only the measured Stage 1 body shape is accepted: messages, model, max_tokens,
stream=false and options.num_ctx. Tools and unknown fields deny. Host actor,
session, turn and fixed receiver address do not come from the model body.
Auth is bound to one turn; duplicates and concurrent requests cannot dispatch
twice. Original bytes are reviewed and forwarded. No body/answer/token in audit.

Review callback timeout cannot authorize a late dispatch. Cancellation and
dispatch commitment share a lock. Cancellation before commitment gives zero
dispatch; after commitment it withholds the answer and reports uncertainty,
never rollback. No automatic dispatch retry exists in the gate. Hermes uses
application attempt budget 1, SDK retries 0 and a 60-second transport timeout.

The endpoint is synthetic-only and not a hardened general-purpose HTTP service.
The child Python audit guard limits accidental test egress/subprocesses, not
malicious same-user code. This does not restore V2's bypass-prevention guarantee.

## Freeze And Preserved Failures

Runtime commit remains `b13e2fd6948a59eeb59fe618914147d97a2ee90a`.
Before acceptance the harness verifies all Stage 1 tracked source hashes and
the exact prior installed dependency inventory, then freezes new pilot sources.
No dependency was upgraded. Transitive uv.lock reproduction remains unverified.

Two pre-execution attempts stopped at the dependency inventory check because the
new harness added src to sys.path and rediscovered editable distribution metadata.
The comparison was corrected to snapshot the same pre-insertion search path;
requirements were not loosened. Those directories contain no acceptance run.

Initial real-agent evidence is retained in
`.codex-build/reset-stage2-20261211-run2/`. Its approval case rejected the request
and sent zero upstream requests: the harness omitted Stage 1's stream=false
request override, despite retaining the native non-streaming switch. One bounded
corrective acceptance cycle restored the characterized setting without relaxing
the gate validator. It is not evidence of Windows incompatibility.

Corrected evidence directory:
`.codex-build/reset-stage2-20261211-corrected/`, containing freeze.json,
results.json, per-case native.json, audit.jsonl and experiment logs.
No artifact here is an installed-product package.

## Completed Bounded Results

All ten actual-Hermes cases passed their harness assertions and exited naturally.
Each reported zero tools, application budget one and SDK retries zero. Every
independent receiver body digest matched the gate's reviewed digest.

| Case | Upstream receipts | Audit records | Joined outcome |
| --- | --- | --- | --- |
| Approval | 1 | 6 | completed, fixture answer |
| Operator denial | 0 | 3 | operator_denied, no answer |
| Policy denial | 0 | 2 | policy_denied, no answer |
| Approval expiry | 0 | 2 | approval_expired, no answer |
| Cancel before commitment | 0 | 2 | cancelled, no answer |
| Cancel after receipt | 1 | 4 | uncertain, no answer |
| Audit fault before dispatch | 0 | 3 | failed_pre_dispatch, no answer |
| Audit fault after dispatch | 1 | 4 | uncertain, no answer |
| Upstream unavailable | 0 | 4 | uncertain attempt, no answer |
| Malformed upstream JSON | 1 | 4 | uncertain, no answer |

Committed attempt count is distinct from receipt count. Audit records were
independently parsed: dispatch-intent count matched committed attempt count in
every case. Pilot source hashes matched the frozen manifest after execution.

27 focused gate cases and five unchanged public Agent API regressions passed
(32 tests total). They cover auth/replay, concurrency, malformed/mutated requests,
redirects, oversized/truncated/slow responses, poisoned audit writes and typed
failure classification. One pytest cache_dir configuration warning occurred with
the cache plugin disabled; no failed tests or skips in the final run.

Corrected freeze SHA256:
`c82f0d258be2ff5b022d78be3ddabfce92e5f958ac946d4a5e072110a428bd80`.
Corrected results SHA256:
`5bccca8f39bc051ebac28e3d726ec39a2750cba2e5227ab71de3a826c5ec8a70`.

## Evidence Levels And Limitations

Focused tests distinguish actual socket/receiver behavior from simulated policy,
operator and disk-fault callbacks. Audit short-write/flush/fsync faults are injected;
no actual power-loss durability or arbitrary filesystem recovery was qualified.
Native tests observe ten cases; further state/race cases are focused tests, not
claims of ten complete installed workflows or universal adversarial coverage.

The durable audit currently records request digests and intermediate decisions;
expiry and cancellation terminal outcomes live in separate host results, not
dedicated terminal audit records. Body byte count is in the independent receiver
and request binding, not yet AuditRecord metadata. These are explicit design-
completeness items for consolidated review, not accepted audit requirements.
Auth and restart/replay races were focused tests, not extra real-agent cases.

No business-memory integration, cooperative interruption inside Hermes, real
operator UI session, product installation, multi-user identity, response streaming,
provider credentials, connector delivery or restart recovery is qualified.
Host cancellation was observed through the gate while Hermes was waiting; it
does not prove native worker cancellation or undo of an upstream receipt.

Next gate is consolidated result review and bounded Stage 2 acceptance, not
automatic Stage 3 activation or another packaging milestone.
