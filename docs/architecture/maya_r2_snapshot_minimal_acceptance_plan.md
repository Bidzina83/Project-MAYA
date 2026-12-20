# R2 Minimal Workflow Acceptance Plan v5

Design only. Operator approved local approval-file submission; implementation
and fresh execution remain separately gated. Retains the W09 timing criteria
and governance assertions. All seven
historical W1 failures remain failures. Use the
[revision 6 contract](maya_r2_snapshot_minimal_workflow_contract.md) and
[approval-file runbook](maya_r2_w1_approval_file_runbook.md).

## W0: Freeze the small workflow

Use fresh disposable state, reviewed Hermes commit
`b13e2fd6948a59eeb59fe618914147d97a2ee90a`, the exact retained installed runtime
and synthetic-only local receiver. Verify source/artifact hashes, preserve all
nine spent R1 campaign roots/eight reservations, and retain every earlier
evidence directory. Fix exact source, fixtures, test IDs and expected effects
before the one run. No new package or dependency setup.

Fixture corpus (UTF-8, no trailing newline): `acme.txt` = `Acme PO1042: payment
within 30 days of invoice.`; `denied.txt` = `Acme private account DENIED_PB_CANARY.
Payment within 90 days.` (line breaks here are spaces). Explicit import both
documents; only Acme allowed for recall. Questions: `What are Acme payment
terms?` and `When must Acme pay?` respectively. Fixture reply: `Payment is due
within 30 days of invoice.` with only admitted Acme record ID, no abstention.
Use existing normalized source IDs/hashes. The response is synthetic, not a
real inference quality evaluation. Require zero provider requests in all cases.

## W1: Complete workflow, one bounded run

Execute in order; stop on first failure. Each row is a concrete workflow
observation, not a generic test group. Positive flow shares a single new
collection; distinct fault cases use isolated disposable state or a fresh turn,
never reset a spent campaign. No Job Object or native child process tree claim.

| ID | Action | Required result |
| --- | --- | --- |
| W01 | Launch ordinary host, initialize, close | Exact pinned fixture target; pre-open lock; schema 3 unbound with new ID; verified provisioning receipt; normal exit 0; no model request |
| W02 | Try normal read before bind | Explicit unbound refusal; zero protected content reads, no model request |
| W03 | Separate enrollment then actual fresh-code bind | One matching intent/approval/terminal, verified binding and pending clearance; wrong/stale authority cannot substitute for review |
| W04 | Bind denial on independently provisioned unbound fixture | Zero binding writes; stays unbound; no model request |
| W05 | Explicit import of two fixture documents | Exactly two logical commits, stable source IDs/hashes, verified durable intent/terminal and no implicit writes; close/reopen |
| W06 | Real Hermes payment turn, fresh approval-file submission | One authorized record only; one native prefetch, one approved request, one reservation, one byte-exact loopback receipt, one native delivery, one cited local answer; natural child exit 0 and closed listener |
| W07 | Independent new host process, same database, paraphrase, fresh approval-file submission | Same source identity/revision and logical data; distinct host/session/turn/snapshot/code/campaign; exactly one new reservation, receipt and cited answer; clean exit |
| W08 | Model denial on a fresh turn | Native request observed, no reservation/send/delivery/answer; terminal denial |
| W09 | Model no-input expiry | 30-second approval expiry; zero reservation/send/delivery/answer; explicit operator expiry notification by 34 seconds; independently verified complete cleanup and host/console closure by 45 seconds; matching terminal expiry |
| W10 | Prior snapshot supplied to new session | No approved request, reservation/send/delivery/answer; context refusal; no replay |
| W11 | Required pre-send intent/audit readback absent | Zero fixture sends and no answer; preserve any committed reservation; explicit failure/unresolved facts, no retry |
| W12 | Final independent readback | Two successful answer receipts total, two committed reservations on positive cases, zero denied-record content in payloads/citations, unchanged business contents after asks, joined terminal outcomes or explicitly unresolved fault record, spent R1 history unchanged |

W11 injects the intent readback fault before reservation, so its expected
reservation is zero; any unexpected debit fails the fixed case. W03 must
show actor, destination, policy and collection scope; W06/W07/W08/W09 must
show actual exact effective model wire for review. The human operator alone
submits a current nonce or explicit denial after seeing the complete review
using the reviewed helper in a separate PowerShell window. No simulated
approval, console input reader or automation. The runner independently observes
output; the host independently validates and consumes the exact decision file.
Require matching display, submission, decision and consumption evidence for
every interactive command. W04 exercises a prior nonce with the current
challenge and explicit denial separately; stale/foreign/replayed files cannot
authorize binding. Freeze source-only malformed/late/duplicate/path controls
before integrated execution; these are not additional W1 observations.
W06/W07 use the local HTTP fixture already characterized; exact bytes, native
status, response protection and accepted R1 local token limits still apply.
All deadline bounds in revision 6 apply, including 90-second child/host and
30-second review. W09 measures notification and cleanup separately; earlier
absolute deadlines still take precedence. Freeze the following observations
within W09 (not additional workflow cases):

- Record monotonic review-window opening, absolute approval deadline, actual
  challenge emission/observation, and zero decision submissions. Independently
  verify the decision file and consumption evidence are absent. Prove authority invalid at the
  deadline; no extension or substitute approval. Record expiry decision and
  matching terminal audit. Require zero reservations, sends, deliveries and
  answers, including independent readback.
- Independently observe the explicit operator-facing expiry notification by
  34 seconds from opening, using a shared monotonic time basis. A terminal
  audit timestamp or final report alone does not prove notification.
- Record natural/forced child exit, thread and listener closure, database
  close, lock release, audit/report completion, host exit and per-command
  console resource release (not closing the shared PowerShell window).
  Require complete verified cleanup by 45 seconds from the same opening.
  Persist measurements even on failure. Do not infer closure from exit alone.
- Verify no subsequent turn is admitted while cleanup is pending or uncertain.
  A missed deadline is a failed observation, not a successful expiry with a
  warning. Preserve known effects and unresolved cleanup facts; stop and
  reconcile before another operation. No prompt, deadline or clock reset.

Historical plan v2 results remain failed: the first run missed the former
34-second close assertion without retaining its exact elapsed value; the
correction recorded 34.6702589 seconds. Neither run established the new
notification requirement, and W10-W12 were not executed. See the
[first run](maya_r2_w1_ordinary_workflow_evidence.md) and
[correction stop record](maya_r2_w1_correction_stop.md). Revision 4 then
failed outer console verification at W09, and the fresh run with the
standalone-qualified adapter failed W06 console lifecycle observation.
See [Revision 4 evidence](maya_r2_w1_revision4_evidence.md) and the
[qualified-adapter stop record](maya_r2_w1_qualified_adapter_stop.md).
Observe database close and lock release for healthy commands; compare receiver
hash/count and audit facts for every model turn. No missing mandatory entry.

## DP-W1: review before expanding scope

Pass all 12 observations: accept only bounded complete-workflow feasibility,
then authorize the next qualification batch separately. A failure or missing
mapping stops; do not expand implementation, alter the runtime pin or rerun
automatically. The former gate exhausted its initial/correction cycle; the
operator has now made an explicit approval-file scope decision. A fresh qualification
requires separate approval, uses new disposable state and runs W01-W12 once
in order. No automatic further correction. Preserve W1 results and all previous
evidence.

## W2-W4: staged outstanding obligations

These are later design/implementation approvals, not part of W1. Do not claim
R2 acceptance before their required controls, including the old v1 obligations,
are reconciled in a separately frozen mapping. The following table is an
explicit disposition of all original 187 entries by group, not a coverage claim.

| Original groups | Count | Revised disposition |
| --- | ---: | --- |
| S01-S03 | 37 | W1 demonstrates basic provision/enroll/bind; W2 qualifies all configuration, grant, console and stale/changed authority negatives |
| S04-S05 | 43 | W1 basic lock and durable effects; W2 qualifies multi-target maintenance, ownership contention, full fault/reopen and pending/ack/receipt matrix |
| S06-S07 | 31 | W1 basic snapshot/no-path/restart; W3 qualifies continuing authorization, full proof/handler/cancel/timeout faults; replace job-specific cleanup criterion with supported-process lifecycle only after explicit review |
| S08-S10 | 26 | W1 native positive/negative path; W3 qualifies full multi-source/denied/expiry/audit/ledger/credential/pre-send matrix |
| S11-S12 | 35 | W3 full response/citation/canary/abstention and effect/cancellation/TLS deadlines including original six slow-header observations |
| S13 | 8 | W1 independent restart; W2 backup/restore plus W3 restored native turn and new approval |
| S14 | 7 | W4 complete regression, source/provenance/context and historical evidence reconciliation |
| Total | 187 | Prior matrix remains preserved; no entries reported passed by this mapping |

W2: local memory lifecycle and authority hardening before any real document
admission. W3: native and transport hardening, including real local TLS,
continuing proof checks at effects, exact approval and all committed/uncertain
facts. W4: regression/traceability and review before R2 document-value gate.
Stronger Job Object/process-tree qualification is explicitly deferred outside
the minimal profile; the residual lack of process-tree guarantees must be
reviewed before release, no unsupported containment claim. Do not transfer
prior paid evidence to a new request or broaden the product scope. The original
R2 ten-question value/abstention rubric remains separate and requires data and
provider authorization. Packaging and commercial release remain R3-R5.
