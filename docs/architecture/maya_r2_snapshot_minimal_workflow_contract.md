# R2 Path B: Minimal Complete Workflow (Revision 6)

**Status:** operator approved local approval-file W1, design only.
All seven historical W1 runs remain failed. Implementation and fresh qualification
require separate approval. This is the snapshot alternative within trusted-runtime Standard,
not the stronger-isolation Path B of the original release plan.

## Decision and evidence

Retain pre-retrieved immutable governed context, the existing SQLite store,
policy engine, native Hermes MemoryProvider and accepted R1 model gate. Do not
resume the old queue-based host or Windows supervisor correction loop.
The [eight native compatibility cases](maya_r2_snapshot_native_characterization.md)
and [R1 final assessment](maya_r1_final_assessment.md) establish the two useful
components. They do not establish the complete R2 workflow. The
[S-A stop record](maya_r2_snapshot_sa_source_stop_2.md) retains the incomplete
implementation and the Windows binding failure before owner creation.

Replace the execution order in [revision 2](maya_r2_snapshot_integration_contract.md)
with this contract and its [revised acceptance plan](maya_r2_snapshot_minimal_acceptance_plan.md).
The 187-entry v1 matrix, 111 S-A entries, all failed/partial runs and code remain
historical obligations/evidence, not newly passed tests. Explicitly defer their
broader lifecycle qualification until a complete workflow exists. Do not change
the product's trust promise, reviewed Hermes pin, paid history or release gates.

## 1. Minimal integrated profile

One ordinary local Windows host process owns one collection and one command.
The host retrieves before starting the actual pinned Hermes child; the child
receives only immutable projected context via stdin and uses the already
characterized native memory plugin. Existing model gate reviews the complete
effective request; only an injected local fixture can receive it. A fresh
synthetic campaign and dummy-only credential are isolated from R1 history.

```text
Independent fixture provisioning -> initialize unbound collection
 -> separate host administrative enrollment -> actual console bind approval
 -> explicit synthetic import -> close/reopen
 -> governed retrieval -> immutable context -> real native Hermes
 -> Maya final-wire approval -> one loopback fixture exchange
 -> validated native answer and local citation -> close
 -> independent host restart -> fresh context and fresh approval
```

For the first workflow use the main host thread for **all business DB work**.
Retain the stable pre-open ownership lock, hold it through the complete ask and
close SQLite before release. Reuse the demonstrated ordinary child-launch,
loopback server and request/response machinery; do not introduce a second
custom HTTP parser, a Windows job launcher or a memory command queue as a
prerequisite. Handler threads may validate an immutable snapshot, audit and use
the existing model gate, but never access the business database or request
additional retrieval. The snapshot is authorized under the fixed collection
lease. For the first finite synthetic run policy bytes, actor, collection and
source revisions are fixed under that lease; host checks the bound proof before
launch and again before local publication, handler checks exact immutable
context, scope, deadline, cancellation and pinned config before review/send/
delivery. Supported mutations cannot enter during the ask. Full source
re-retrieval at every effect, including deliberately injected out-of-band
changes mid-turn, remains a subsequent hardening gate; the first workflow does
not qualify those cases. No real data or production use before those controls.

Alternatively if direct owner-thread request handling is demonstrably simpler
with the existing HTTP facilities, it may run on the same owner thread; choose
and freeze one route before execution, no alternate active path. Recommended
initial implementation is the already characterized immutable host proof with
the existing handler. No database handle, mutable proof or gateway authority
is passed to the child. Do not relabel trusted local code as containment.

## 2. Process lifecycle: reuse established behavior

Reuse `subprocess.Popen` with explicit executable, sanitized environment,
isolated temporary Hermes home, stdin binding, fixed output capture and
`communicate`/`wait` with absolute remaining deadline, as in the accepted
native snapshot and R1 fixtures. Use one owned child and its exact process
handle; no name/PID-wide termination. A simple outer fixture runner may own
one host process through the same ordinary API to verify independent restart
and bound host execution; it is not a new production supervisor.

- Child launch/turn has an absolute 90-second limit. On timeout or interruption,
  mark cancellation, stop admission, kill only the exact owned child if still
  running and observe exit within 10 seconds. Preserve known sends, delivery
  and unresolved cleanup; do not retry. Close listener and join its threads
  before database close/unlock. A missing exit/closure observation blocks the
  workflow; never label a forced exit as natural.
- Normal host command has a 90-second watchdog; outer fixture runner may stop
  the exact host and independently report incomplete cleanup if it cannot
  observe exit of the owned Hermes child. Do not infer child-tree closure from
  host exit. Do not begin another operation with uncertain cleanup.

### Local approval-file operator submission (Revision 6)

Revision 5's three manual runs remain failed: W03 expired with two received
characters, the second run stopped before W01 acceptance on unexpected input
and refused duplicate launch, and the third run stopped at W03 on an invalid
fourth character. The cause of intermittent keyboard input remains unverified.
See [manual usability evidence](maya_r2_w1_manual_usability_evidence.md) and
the [local approval-file runbook](maya_r2_w1_approval_file_runbook.md).
Do not resume character-by-character input or console automation for W1.

Use two ordinary PowerShell windows. The ordinary runner launches each host
with DEVNULL stdin, explicit executable, regular output files and direct
process handle. The second window is solely for the independent human's
decision using a preloaded, reviewed submission helper. No helper is launched
by the model, host or runner; no automatic approval callback. Production
approval mechanism qualification remains separate.

For each interactive review, the host creates an exclusive immutable challenge
in the fresh command directory, binding the unique run/command/challenge,
actor/collection/policy, session/turn for model reviews, exact review and
wire hashes, fixed model/destination, nonce, and monotonic opening/deadline.
Bind reviews use the exact prospective policy/admin scope and collection
identity instead of model fields. The host retains the canonical bytes in
memory. The challenge is not authority, and must be published only after
the complete review is available. Runner displays the complete review,
challenge identity and exact helper command; a display receipt binds the
observed review hash and time, without approval. Deadline is 30 seconds from
the original opening, including the display and submission delays. No pause,
new deadline, cached approval or reply directed to another active review.

The operator reviews the complete scope/payload in the first window and
submits the current challenge nonce (or explicit denial) in the second.
The helper takes an exact challenge path supplied by the operator, never
searches for the latest approval, verifies the frozen run/command scope,
and atomically publishes one fixed-schema decision file using exclusive
create and no-replace rename within that command directory. No overwrites,
retries, multiple submissions, alternate directories or redirects. The
decision binds every challenge identity field and digest, decision type,
entered nonce for approval or explicit denial, and submission time. Helper
validates input format, but only the host may authorize. No secrets or real
data in this synthetic exchange. Ordinary same-user filesystem permissions
are not adversarial process isolation; trust limitations remain unchanged.

Host polls only the exact decision filename, with bounded reads, validates
canonical schema, scope, exact bytes/digests, current nonce, display evidence,
deadline and cancellation independently. Malformed, wrong/stale, replayed,
early, foreign or expired submissions deny and terminate; absence expires.
No filesystem timestamp or helper success is authority. Use host monotonic
time at validation and immediately before effect; a late submission cannot
be accepted even if it claims earlier creation. Consume exactly once before
effect, retain immutable submission/consumption evidence; never delete or
reset for reuse. Preserve existing gateway, pre-effect audit, policy, token
envelope, reservation, proof, response, citation and publication checks.
The submission channel changes only operator decision acquisition, not the
authorization boundary. W09 confirms no decision submission, not zero
keyboard characters. Verify absence independently before and after expiry.

The runner retains regular output observation, actual host exit code and
handle release, listener/thread closure, owner lock and audit verification.
No subsequent command while cleanup pending or uncertain, no automatic retry.
The 30/34/45/90-second limits remain unchanged. The first window remains
open, per-command capture resources must close. The second window's helper
exit is checked on submissions; no console automation resource exists.

### Historical manual-console design (Revision 5, superseded)

The [qualified-adapter stop record](maya_r2_w1_qualified_adapter_stop.md)
shows another integrated console observation failure despite a completed
synthetic W06 turn. The seven standalone adapter results remain valid only
for the standalone fixture. Retain all four failed W1 runs. Do not resume
ConPTY/WinPTY automation, create another console bridge, or change Hermes.

Use one ordinary interactive PowerShell console belonging to the operator.
A source-only acceptance runner launches each host with `subprocess.Popen`,
the exact executable and sanitized environment, **inheriting real console
stdin**, and redirects stdout/stderr to unique regular evidence files.
No pseudo-terminal, input pipe, simulated keystrokes, input forwarding, socket
bridge or automatic approval callbacks. Host checks `sys.stdin.isatty()` and
uses the existing `msvcrt` fresh-code reader. Noninteractive commands receive
DEVNULL stdin. The runner must not read operator keystrokes during a command.

The runner polls regular output files with bounded, nonblocking local reads
and displays complete lines in the real console immediately, with flush.
This is output observation, not automated console interaction. It retains
exact review bytes and records independently the time the complete prompt
and explicit expiry notification are displayed. Use the same system monotonic
time basis as the host; no PTY EOF criterion. No extra reader thread is needed.
The operator alone enters the current code, `n`, an instructed stale code,
or no input according to the frozen case. Never enter a code before seeing
the complete review; reject input buffered before the review and discard
unused input between commands without treating it as authority. No approval
may come from a predetermined Boolean, command descriptor or evidence file.

Use the existing pinned host, model gate, genuine native Hermes child, business
store, independent fixture enrollment, synthetic receiver and audit. Each
interactive command still requires actual matching approval/denial evidence.
The runner owns the host process directly, observes natural exit and its exact
exit code through the process handle, drains output after exit, closes all its
capture handles and verifies cleanup evidence. The operator's shared PowerShell
window remains open: host exit and released per-command console input/output
resources replace the former automation-worker/PTY closure check; do not claim
the operator's console application has been closed. Verify child exit, listener
and thread closure, database close, lock release and durable audit as before.
No phase continues until the previous command's verified completion and
assertions. At failure, preserve known committed effects, stop, and reject
further commands while cleanup is uncertain. An operator report alone cannot
qualify exit or cleanup. No process-name-wide termination or automatic replay.

See the [historical manual execution procedure](maya_r2_w1_manual_operator_runbook.md).
This subsection is retained as design history, not an alternative active path.

### W09: Separate approval, notification and cleanup deadlines

The operator approved a deliberate product requirement change after both
Revision 3 runs failed the former 34-second complete-host-close criterion.
The [initial evidence](maya_r2_w1_ordinary_workflow_evidence.md) and
[correction stop record](maya_r2_w1_correction_stop.md) remain unchanged.
The corrective run closed in 34.6702589 seconds; no reservation, dispatch,
delivery or answer occurred. Neither historical run is reclassified as passed.

For a no-input model review, use one absolute monotonic approval deadline,
30 seconds from review-window opening (not extended by prompt rendering,
input, audit, cleanup or notification). At or after that deadline authority
is invalid: no reservation, model send, delivery or answer may result from
that approval. Preserve the existing pre-effect checks and terminal audit
requirements. Do not treat a timeout as affirmative input or reuse authority.

By 34 seconds from review-window opening, the operator must receive an
explicit expiry notification, distinguishable from successful answer delivery.
It must not wait for final database, process or console closure and must not
claim cleanup succeeded unless verified. By 45 seconds from the same opening
the host must complete and independently verify owned-child exit, review and
listener thread closure, listener closure, database close, lock release,
audit completion, final report, host exit and per-command console resource
release (as defined above). The 90-second absolute
host/child bounds still apply; an earlier applicable deadline always wins.
The expiry message is not a substitute for the durable terminal record.

If notification or cleanup misses its bound, fail W09, record the missed
deadline and known effect/cleanup facts, and prohibit a subsequent turn until
cleanup is independently reconciled. Do not kill a process merely to report
success, fabricate rollback or discard uncertain evidence. Existing bounded
owned-process escalation applies when necessary. The 45-second allowance is
operational only; it grants no additional approval, send or delivery time.
No wider deadline or governance changes are authorized.
- Keep native tools, subprocess/auxiliary routes, fallback, streaming and
  retries disabled; fixture network/process guards prohibit unsupported paths.
  This guard is test instrumentation, not containment.
- Defer suspended creation, Job Objects, process-tree kill guarantees,
  production supervision and hardening of indefinitely blocked local I/O.
  Preserve the existing failed supervisor source; do not import it for the
  minimal profile. No dependency installation or Windows API research loop.

## 3. Governance requirements retained in the first workflow

1. Independently pin the fixture profile, target, actor and exact admin rules;
   initialize a fresh schema-3 collection unbound. Verify provisioning receipt
   and issue a separate trusted fixture enrollment for the new ID. No binding
   authority from a request, backup or prospective policy. Use the existing
gateway and explicit operator approval through the Revision 6 decision file,
not a simulated approval Boolean.
2. Under the stable collection lock, check schema, identity, current policy,
   unbound/bound state as appropriate and no pending/unresolved operation.
   Binding/import must record and verify durable intent before the effect;
   binding additionally verifies consumed current approval. Preserve the current
   append-only admission evidence and pending semantics if used, but do not
   introduce a further journal or a separate supervisor-issued authority token
   for this profile. Persist a completed receipt only after verified terminal
   and acknowledgement; unmatched or ambiguous evidence denies subsequent
   normal access. Reuse one operation coordinator for binding and import.
   Transaction ambiguity cannot be silently repaired. Detailed crash/ack fault
   qualification is later, not a claim that its behavior is already proved.
3. Import only two explicitly selected synthetic text documents, one allowed,
   one denied. Apply per-record policy before protected retrieval. Preserve
   source IDs, hashes, offsets/revisions and exact context bytes; no implicit
   write, embeddings or entire catalog. Snapshot bound to actor, collection,
   policy digest, question, session, turn, expiry and allowed records. No
   snapshot reuse, arbitrary path or child-side business store.
4. Real native plugin must initialize and prefetch exactly once. Model gate
   validates exact native context and host projection, then requires fresh
   actual operator approval of complete effective request and fixed destination
   through the Revision 6 decision file.
   Retain accepted R1 30-second approval window, token/byte envelope, durable
   reservation, before-send expiry/cancel and response/citation protections.
   Independently read back required intent/approval/reservation before send.
   No real key, provider endpoint or network call. First proof can use the
   characterized local HTTP receiver only; TLS integration remains separately
   mandatory before R2 acceptance. No weakening of live TLS requirements.
5. Record actual invocation, fixture receipt of reviewed bytes, validated
   response, native completed/failed state, native delivery, local publication,
   terminal audit and cleanup separately. Only exact successful native final
   result with admitted citation may be displayed. Fail before effect when
   required audit/approval/context invalid; preserve facts and uncertainty
   after effects. Denial and expiry do not send, no automatic retry.

## 4. Implementation scope and exclusions

Use existing source modules: `r2_store.py`, `r2_business.py`, canonical
governed retriever, `pilot_model_gate.py`, existing R1 offline projection and
approval/transport adapters. The accepted `r2_snapshot_probe.py` is a reference
for the native plugin and runtime configuration, not itself a product entry
or a replacement test suite. Select only necessary reviewed parts of the
partial snapshot host; do not stack another parallel governance implementation.
No modification to Hermes or installed artifacts. Do not resume all 111 cases
while wiring components. First deliver a cohesive synthetic entry and its small
workflow gate. Full maintenance (refresh, remove, backup, restore), injected
durability fault matrix, detailed cancellation, TLS timing and clean-machine
qualification remain subsequent separately approved milestones.

## 5. Decision rule

If the small workflow gate passes, review evidence first, then incrementally
qualify the remaining obligations. If any required control fails, retain all
artifacts and stop. One evidence-driven correction only after review; failure
again triggers scope decision, not another supervisor redesign. No automatic
advance to real business data, live provider, packaging or production.

The approved Revision 6 approval-file decision resolves the input scope
checkpoint at the design level only. Freeze a fresh W01-W12 qualification plan
before seeking separate implementation and execution approval. Retain all seven
prior failures, standalone adapter evidence and strengthened assertions. No
automatic retry or W2 advance. The fresh qualification under Revision 6 must
stop on the first failed observation and be reviewed before any further decision.
