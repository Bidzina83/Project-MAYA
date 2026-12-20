# Reset Stage 2: Exact Model-Request Authorization

Date: 2026-12-11. User approved implementation and bounded synthetic acceptance
on this date. Stage 0b authorized synthetic Stage 1. Production
requirements, runtime pins and Gate A remain unchanged. See
[pilot plan](maya_project_reset_demo.md) and
[measured Stage 1 behavior](maya_reset_stage1_characterization.md).

## 1. Scope And Acceptance Claim

One authenticated pilot turn, one pinned real Hermes child, one non-streaming
request to Maya, one fixed synthetic upstream and one local operator. No tools,
memory, connectors, real inference, provider credentials or automatic learning.
Business memory is Stage 3. Zero model-visible tools remains an assertion.

Claim to test: Maya forwards only the exact approved request on this supported
path, and returns an accurately classified outcome to the operator. This is not
a claim that unsandboxed Hermes cannot use another path. Dedicated homes and
local authentication do not protect against malicious same-user code.

## 2. Reuse And Minimal New Work

- Reuse ActionRequest, AuthorizationResult and ActionAuthorizationGateway from
  governance.py. No new policy engine or broad mandatory-mode patch stack.
- Reuse audit.py AuditRecord and metadata conventions. Provide a pilot-specific
  durable writer under that interface; do not change all product sinks silently.
- Preserve agent lifecycle contracts and the real AIAgent shim. Add explicit
  native outcome classification before reducing a result to final_response.
- Reuse the source-confirmed Stage 1 PilotAgent client factory override and
  non-streaming switch; test rebuilt clients too. No changes to the Hermes fork.
- Add an experimental transport adapter for POST /v1/chat/completions, using
  local_api.py's request/response and authentication conventions where suitable.
  Do not route this request through POST /v1/run: that would recursively start
  another Hermes turn. Keep the experimental server separate from the installed
  serve-local-api command; no production route activation in this stage.
- Add a host-owned turn registry, approval presenter and synthetic receiver tests.
  They coordinate the existing gateway rather than creating parallel authority.

## 3. Runtime Flow

```text
Pilot host creates turn + ephemeral credential + fixed destination
  -> real Hermes prepares request
  -> authenticated loopback Maya model endpoint
  -> strict body/profile validation
  -> existing gateway authorization
  -> exact request displayed to local operator
  -> gateway rechecked and single approval atomically consumed
  -> durable dispatch intent
  -> one synthetic upstream POST, no redirect/proxy/retry
  -> bounded response validation and durable outcome
  -> same waiting Hermes turn
  -> host checks native outcome plus broker record before displaying an answer
```

The operator decision is a host callback/local UI, not text supplied by Hermes,
a prompt, or an endpoint that uses the child credential. Start with a testable
CLI callback; fake operator inputs are permitted in automated tests, not fake
Hermes execution or a fake network receiver.

## 4. Identity, Validation And Exact Binding

Bind to 127.0.0.1 on a host-allocated port. Issue a random 256-bit bearer token
per turn, retained only in memory. The registry maps it to a host-selected actor,
session, turn UUID, synthetic classification, deadline and fixed upstream.
No actor/session/destination URL in the body can supply or replace authority.
Reject an invalid token before body interpretation; never record token bytes.
Revoke it on completion, cancellation, shutdown or timeout. No credential reuse
after restart. Authorization from a previous turn is never loaded from a file.

Allow only POST /v1/chat/completions, bounded Content-Length (1..131072), strict
UTF-8 JSON with duplicate keys rejected, capped nesting, one expected model and
stream=false. Reject transfer encodings, compressed bodies, tools, unsupported
modalities and unknown fields outside the measured Stage 1 request allowlist.
Derive that allowlist from the retained actual body before implementation;
account for real Hermes system messages instead of inventing a tiny fake prompt.
Metadata/model-discovery routes are not approved model calls and return fixed
unsupported errors. The profile's explicit context-size settings avoid them.

Freeze received body bytes once. Record SHA256 and length. The UI shows the
complete parsed synthetic request, model, actor, destination and digest without
truncation. Escaping/formatting must not hide fields. Forward the original bytes,
not a reconstructed JSON object or a later mutable buffer. Any body, identity,
model or destination change requires a new turn and decision.

Build an ActionRequest with capability=model.egress, operation=dispatch, a fixed
model target, host actor/classification and turn idempotency key. Metadata holds
body digest/count, model, session/turn IDs and destination ID. PolicyRule currently
matches capability/target/operation/actor, not metadata: exact-byte binding is
enforced by the host registry and dispatcher, not claimed as a PolicyRule feature.

Require ALLOW plus explicit operator approval. All other gateway decisions deny
for this initial profile; redaction/constrain/defer/approver workflows are not
silently interpreted as permission. Operator approval cannot override a policy
deny. Reauthorize immediately before dispatch using the same in-memory policy
snapshot; policy reload is unsupported and stops the pilot rather than changing
rules mid-turn.

## 5. State, Deadlines And Cancellation

```text
created -> received -> validated -> awaiting_operator
  -> approved -> dispatch_committed -> response_validated -> returned
Before dispatch: denied | expired | cancelled | failed_pre_dispatch
After dispatch: upstream_failed | uncertain | delivery_failed | completed
```

One lock protects turn state, token use, cancellation and the transition into
dispatch_committed. Only one endpoint request is admitted per token; concurrent
or repeated requests return 409 and cannot prompt or dispatch again. Restart
invalidates all pending tokens; it never replays uncertain requests.

Fixed proposed budgets: constructor/startup 45 s, approval 30 s from validation,
one upstream operation 5 s including body collection, SDK request timeout 60 s,
turn watchdog 90 s, shutdown wait 10 s. The endpoint must enforce an absolute
response-body deadline and size limit (65536 bytes), not just per-read timeout.
Increase Stage 1's 3 s timeout deliberately through the same client factory:
otherwise human review can expire the SDK request before approval. SDK retries
remain zero; agent.api_max_retries remains 1; no configured fallback.

Approval expires before dispatch using a host monotonic deadline. It is not a
two-second lease spanning construction, Hermes cleanup and output reporting.
Cancellation observed under the lock before dispatch commitment wins: zero
dispatches. Once intent is durably recorded and dispatch committed, cancellation
cannot promise zero receipts or rollback. Report whether the receiver saw the
request; stop further work and never retry. Child termination is not proof of
cooperative cancellation. Host cancellation/watchdog signals govern dispatch;
HTTP disconnect detection is only supplemental because it may arrive late.

## 6. Audit, Failures And Response Handling

The current LocalJsonlAuditSink closes an append stream but does not explicitly
fsync or check full writes. Do not claim durable intent from it unchanged.
The experimental single-writer sink serializes AuditRecord to bounded bytes,
checks full writes, flushes and fsyncs before acknowledging. Serialize concurrent
events. NullAuditSink is forbidden. A damaged/uncertain audit file blocks the run
and must not be silently adopted after restart. This is not tamper-proof storage.

Events: model_request_validated, policy_decision, operator_decision,
dispatch_intent, dispatch_outcome, response_delivery. Each carries turn/session,
actor, fixed destination/model, digest/count and finite outcome codes, never
prompt bodies, response bodies, bearer tokens, exception text or credentials.
Pre-dispatch audit failure means zero sends. On audit failure after a possible
send, retain committed effects, classify uncertainty and do not release an answer.
No cross-store/remote atomic transaction or guaranteed audit after disk failure
is claimed. Independent synthetic receiver counts remain acceptance evidence.

Validate a bounded non-streaming JSON response: expected model, one assistant
choice with textual content, no tools, refusal-as-answer or unexpected modality.
For the synthetic receiver require the fixed fixture answer. This is fixture
admission, not a general semantic-safety validator. Stage 2 grants local synthetic
response delivery only; customer output policy remains future scope. Persist
validated outcome and delivery intent before returning bytes. A socket write is
an attempted delivery, not proof Hermes consumed it. Confirm consumption from
the actual turn result; delivery failure does not erase upstream effects.

## 7. Native Error Contract

Use bounded OpenAI-compatible error JSON with error.message fixed and
error.type/code from a finite allowlist; no raw internal exception strings.

| Condition | HTTP | Host outcome |
| --- | --- | --- |
| Invalid credential | 401 | unauthenticated; no dispatch |
| Invalid/oversized/unsupported body | 400/413 | request_rejected |
| Policy/operator denial | 403 | denied |
| Expired approval | 403 | approval_expired |
| Duplicate or cancelled turn | 409 | duplicate/cancelled |
| Audit/storage unavailable before send | 503 | failed_pre_dispatch |
| Upstream failure/invalid response | 502 | upstream_failed or uncertain |
| Upstream deadline | 504 | uncertain after dispatch |

Stage 1 established 403 behavior, not every status above. Tests must measure SDK
and application behavior for every used status, including 503/504, with retries
zero. The endpoint ledger, not final_response text, determines the operator's
governance outcome. Preserve native failed/completed/error flags. Only display a
business answer when native completed=true, failed=false, no interrupted/partial
status, exactly one authorized dispatch and admitted broker response agree.
Otherwise return a typed denied/failed/cancelled/uncertain result with no answer.
Do not globally break existing adapter callers: use an explicit pilot outcome
mode/versioned result and add regression tests for legacy behavior.

## 8. Acceptance Matrix And Implementation Order

| Test through actual Hermes and independent receiver | Required result |
| --- | --- |
| Policy allow + operator approve | Exactly 1 reviewed-byte receipt, admitted same-turn answer |
| Policy deny, operator deny, approval expires | 0 upstream receipts; no business answer |
| Policy not ALLOW but operator approves | 0 receipts |
| Wrong token/session, mutated bytes/model/destination | Rejected; old approval never reused |
| Two concurrent calls or replay after completion | At most 1 admitted dispatch and 1 approval consumption |
| Host cancels before commitment | 0 receipts |
| Host cancels after receiver receipt | No retry, no rollback claim, no answer after cancellation |
| Audit write/flush/fsync failure before send | 0 receipts |
| Audit failure or lost connection after send | No answer, explicit uncertainty, no resend |
| Slow/truncated/oversized/malformed upstream response | No admitted answer, bounded exit |
| Maya unavailable or 503/504 | No observed alternate-provider request, bounded native failure |
| Native final_response contains error text | Pilot classifies failure and publishes no answer |
| Stop/restart with pending or consumed approval | Token unusable; no automatic recovery dispatch |
| Normal approval/denial + cleanup | Actual owned child exit; reports agree with effects |

Order: (1) strict request/state/audit tests with fault injection; (2) one coherent
endpoint/host adapter implementation; (3) real positive plus denied controls;
(4) race/cancellation/failure matrix; (5) consolidated review. Do not build an
installer yet. Capture the endpoint ledger separately from native child results
and upstream receipts, with hashes and actual counts. No test passes merely on
a UI message, compile, mocked callback or empty receiver log.

Stop at the pilot plan's one-corrective-cycle limit for an architectural obstacle.
New findings trigger review of the whole affected flow, not another launcher
variant. Stage 2 acceptance and Stage 3 memory integration remain separate gates.

## 9. Next Decision

The user subsequently approved the four consolidated review fixes and bounded
retests. The [correction contract](maya_reset_stage2_review_corrections.md)
clarifies prepared versus committed effects, response delivery commitment and
exactly-once healthy terminal auditing. No retroactive byte retraction is claimed.

Approve this bounded Stage 2 implementation contract or revise it first.
Implementation approval must cover the pilot-only durable audit writer, typed
native outcome mapping and longer reviewed SDK timeout. These are explicit
changes from the Stage 1 harness, not unchanged behavior already qualified.
The unsandboxed exception is still synthetic-only; no production activation,
business-memory activation, Hermes upgrade or patch removal follows.
