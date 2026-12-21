# Project MAYA: Product And Architecture Context

## Authoritative Direction

Product Specification V3 is authoritative:
`docs/product/project-maya-product-specification-v3.md`.
The user approved Stage 5 Path A on 2026-12-11; R0 aligns this specification,
AGENTS.md, this file and the validation guard. The approved release sequence is
`docs/product/maya-trusted-runtime-scope-and-release-plan.md`.

V3 supersedes V2 and the restricted-execution/Gate A plan for the first product.
It changes the trust promise, not the result of historical tests. Earlier context
is retained in `docs/history/project-maya-context-pre-path-a.md` and the original
architecture/evidence documents. Historical next steps do not authorize work.

## Product Scope

Maya the Info Manager is an installable local document assistant, not a generic
chatbot or pure SaaS service. The first target is Maya Standard on qualified
Windows installations, one non-admin user and one active turn. Maya Enterprise,
other platforms, autonomous actions, connectors, broker/billing and Metabase are
deferred rather than silently promised in this release. Keep one core runtime.

The supported workflow explicitly imports operator-selected UTF-8 text, stores
business records locally, retrieves authorized excerpts with provenance, reviews
the final model payload, and displays a source-backed generated answer locally.
Local-first means customer-controlled durable state; approved external inference
can disclose selected content. Provider terms/data policy need explicit review.

## Runtime And Trust

`project_maya` is canonical. The public `Agent` is a lifecycle facade over a
concrete `AgentRuntime`. Hermes Agent is the real execution engine, not a stub
or a second Maya agent loop. Reuse native lifecycle/model/MemoryProvider contracts
and the existing Maya gateway, audit and Retriever/SQLite business store.

Trusted-runtime limitation: supported-path governance does not prevent bypass by
compromised Hermes, dependencies or same-user code. Ordinary Windows permissions
are the outer boundary; no AppContainer/OS containment, secret process isolation,
immutable audit or adversarial-runtime protection is promised. Configuration is
not containment. If bypass prevention is essential, this product is unsuitable
without a separately qualified stronger boundary.

```text
Local operator -> host identity/profile -> authorized import/retrieval
 -> native Hermes MemoryProvider -> real AIAgent
 -> authenticated loopback Maya endpoint -> existing gateway + exact approval
 -> one qualified provider -> validated response -> local answer/sources/audit
```

Every supported workflow must use local authorization. That application rule is
not proof of blocking arbitrary alternate code paths. Before-effect failure
denies; after-effect failure preserves committed/uncertain facts, never automatic
retry or fabricated rollback. Production activation remains blocked.

## State And Memory

Customer-controlled records, policy, business data, audit and secrets remain local.
Cloud inference is a helper, not the authoritative memory or policy authority.
Hermes operational context remains separate from Maya business memory. Answers,
conversations, indexes and embeddings do not automatically become business facts.
Key-value `read` and `write` methods are not the canonical memory contract.
Explicit ingestion/removal/refresh requires authorization, stable IDs, provenance,
retention and recovery. Backup/restore and migrations need independent readback.

## Evidence Versus Release

Stages 0-4 and the bounded local-machine trial were accepted. The five retained
local runs are approval, two denials, expiry and approval after restart, with
dispatches 1/0/0/0/1. They establish synthetic supported-path compatibility on
that machine, not clean-machine, real-provider or commercial qualification.
See the approved plan for exact artifacts, limitations and release gates.

The candidate runtime remains the reviewed user fork `Bidzina83/hermes-agent`
at `b13e2fd6948a59eeb59fe618914147d97a2ee90a`, with accepted pilot dependencies.
No production pin, Hermes patch, package, installer or gate is changed by R0.
Maya-owned code is proprietary, copyright Bidzina Tsereteli. Preserve third-party
licenses; customer terms and public distribution need separate clearance.

## Current Step And Decisions

The R1 design is `docs/architecture/maya_r1_real_provider_design.md`; the user
approved offline implementation and tests only, not a real API trial.
It recommends one dated OpenAI GPT-5.4 mini snapshot, explicit native-to-provider
wire mapping before approval, host-only DPAPI key resolution and a persisted
12-attempt/USD 0.25 local envelope. It separates offline qualification from live
authorization; no real-key setup, account funding or real request is authorized yet.
The offline-only candidate uses loopback fixtures and dummy DPAPI credentials.
Token-bound qualification and native prompt host-path disclosure remain live
prerequisites, not silently satisfied by offline compatibility results.
The offline implementation/evidence record is
`docs/architecture/maya_r1_offline_implementation.md`. Its 27 frozen native cases
and 163 source/regression passes remain historical bounded evidence;
one legacy non-Windows fallback test is inapplicable on Windows. No live or
installed-artifact qualification follows.
The user approved the conservative envelope and focused token/privacy/binding
amendments in `docs/architecture/maya_r1_offline_review_and_amendments.md` for
offline implementation/tests only. The amended candidate uses an isolated pinned
tokenizer bundle, fixed host system instruction and immutable endpoint binding
with authority rechecked after reservation. Local text is counted exactly;
4,096 additional framing tokens are a conservative assumption, not proof of
provider billing. Keep provider_prompt_bound_proven=false and live disabled.
The amended evidence record is
`docs/architecture/maya_r1_amended_offline_implementation.md`. No global environment,
Hermes pin, accepted package, real-key setup or production activation changes.
Final amended execution has 27 frozen native passes and 216 source/regression
passes, with one inapplicable legacy non-Windows skip. The user accepted the
bounded amended results on 2026-12-11.

Previous step: the user authorized a new installed candidate and offline TLS
readiness tests. Preserve the accepted ZIP and pinned runtime/dependencies.
Use local IPv4-loopback TLS fixtures and dummy credentials only; do not install
test certificates in Windows trust stores or add an external provider path.
See `docs/architecture/maya_r1_installed_tls_readiness.md`. Installed/TLS results
must be reviewed before a separate live checkpoint. No real inference,
customer-data use, production activation or distribution is authorized.
No real inference, customer-data use, rebuild or release follows automatically.
This candidate build is specifically authorized, not an automatic release grant.
The installed/TLS source gate has a repeated slow-header deadline failure;
readiness is not accepted. Further corrections/builds have stopped under the
stop rule pending a timing-evidence review, not another executable iteration.
The user approved one bounded trace on the frozen candidate; it is now complete.
`docs/architecture/maya_r1_timing_trace.md` identifies an ignored interruption
error and continued header reading, not a Hermes incompatibility. Runtime,
thresholds and artifacts are unchanged. A correction still requires a decision.
The focused contract is `docs/architecture/maya_r1_deadline_correction_contract.md`
(2026-12-12). The user explicitly approved its source implementation and fixed
offline tests. Use owner-thread I/O deadlines under the native HTTP parser and
unchanged timing criteria; stop if the once-run targeted gate fails. Broad
regressions follow only on pass. Source-result review precedes separate packaging
approval. No new package, real call or production activation is authorized.
The source correction's once-executed targeted gate passes all 46 tests; the
remaining broad inventory passes 216 with one legacy skip and six subtests.
All six original slow-header observations pass without relaxed criteria. See
`docs/architecture/maya_r1_owner_deadline_implementation.md` for evidence and
the two retained pre-execution runner faults. The user reviewed and accepted the
bounded source correction on 2026-12-12 and authorized proceeding to a new internal
candidate and offline extracted qualification. First repair the test-only load
startup cleanup gap, qualify and freeze final inputs, then build once. Repeat 27
native cases, five TLS probes and six unchanged slow-header observations on installed
libraries. Candidate 2 stays unchanged; source passes do not qualify it. No real
keys/calls, external transport, distribution or production activation is authorized.
The user accepted candidate 3's bounded offline installed results on 2026-12-12:
27 real-Hermes scenarios, five TLS probes and six original timing observations.
The user approved the live-provider readiness contract in
`docs/architecture/maya_r1_live_readiness_checkpoint.md` for implementation
and offline testing only. Candidate 3 remains offline-only and unchanged.
Real key setup and paid requests require separate live trial approval.
The user accepted the corrected bounded offline trial results and authorized one
new versioned trial candidate with live execution disabled and offline extracted
verification only. Keep candidate 3 unchanged.
R1 Trial Offline Candidate 1 is accepted for its bounded same-host results.
The approved next activity is preparation under
`docs/architecture/maya_r1_l1_trial_runbook.md`, with live execution disabled.
No real key, funding or L1 send is authorized by this acceptance.
The user closed L1 as a bounded success on 2026-12-14: Candidate 3 completed
one separately authorized synthetic request and the operator confirmed
revocation and matching provider usage. See the closeout in
`docs/architecture/maya_r1_l1_live_candidate_review.md`. Preserve both spent
campaigns. The user closed the separately authorized L2 restart trial as a
bounded success on 2026-12-14, with revocation and usage reconciled. See
`docs/architecture/maya_r1_l2_live_design.md`. Preserve the spent L2 campaign.
The user closed L3 Beacon delivery as a bounded success on 2026-12-15,
with revocation and usage reconciled. See `docs/architecture/maya_r1_l3_live_design.md`.
Preserve the spent L3 campaign. L4 closed as a reconciled failed trial on
2026-12-15: one spent attempt, response rejected, no delivery. Preserve the
spent L4 campaign. See `docs/architecture/maya_r1_l4_live_design.md` for the
offline diagnostics review. R1 is now closed as a bounded success under the
amended contract on 2026-12-19: L1-L3, L4C, L5 and L6 passed; both original
L4 failures remain reconciled. Eight paid requests, 3,215 tokens and USD 0.16
local reservations; nine spent campaign identities preserved. The historical
denied L1 credential and expired activation cleanup was verified. See
`docs/architecture/maya_r1_final_assessment.md`. The user authorized
`docs/architecture/maya_r2_document_value_and_lifecycle_design.md` design only.
No data ingestion, build, key, activation or provider request is authorized.
R2 subsequent bounded synthetic results established native immutable-context
compatibility, but S-A stopped incomplete. The operator approved simplifying
the approach, design revision only. See
`docs/architecture/maya_r2_snapshot_minimal_workflow_contract.md` and
`docs/architecture/maya_r2_snapshot_minimal_acceptance_plan.md`. The proposed
W1 workflow reuses ordinary owned-child process management and host-owned
pre-open collection locking, immutable governed context, exact approval and
durable evidence. No active memory queue or handler-thread business DB access.
Job Object supervision and broader lifecycle qualification are deferred, not
passed. Preserve all old evidence and the 187-entry matrix. The operator approved
W1 implementation and one run. W01-W08 harness observations passed; W09 failed
the outer timing assertion despite terminal expiry and zero effects; W10-W12
were not executed. See `docs/architecture/maya_r2_w1_ordinary_workflow_evidence.md`.
The approved consolidated correction ran once: W01-W08 passed strengthened
assertions; W09 again failed (34.670-second close, unchanged 34-second bound),
W10-W12 not executed. See `docs/architecture/maya_r2_w1_correction_stop.md`.
The prior stop rule is exhausted. The operator approved a deliberate W09
timing-scope decision (minimal workflow contract revision 4, acceptance plan
v3), design only: unchanged 30-second approval expiry, explicit operator
notification by 34 seconds and independently verified complete cleanup by 45
seconds. No subsequent turn while cleanup is pending or uncertain. Both
historical failures remain failures. The operator approved Revision 4
implementation and one fresh qualification; W01-W08 passed, W09 met
notification and host timing bounds but failed outer console cleanup
verification, W10-W12 not run. See `docs/architecture/maya_r2_w1_revision4_evidence.md`.
The operator accepted seven standalone console adapter results and authorized
one fresh W1 run. W01-W05 passed; W06 retained a completed synthetic cited
answer and committed effects but failed outer console closure verification;
W07-W12 not run. See `docs/architecture/maya_r2_w1_qualified_adapter_stop.md`.
The operator approved Revision 5 manual-operator W1 design only: real human
approval in ordinary PowerShell, direct process-handle exit observation and
regular output capture without automated console interaction. All four past
failures and 30/34/45/90-second limits remain preserved. See
`docs/architecture/maya_r2_w1_manual_operator_runbook.md`. Implementation and
execution require separate approval. Three manual W1 trials subsequently
failed on incomplete/invalid input or unexpected buffered input. The operator
approved Revision 6 local approval-file design only: independent human submits
a challenge-bound decision in a second ordinary PowerShell window; host
retains exact-request authority, monotonic expiry and one-time consumption.
All governance and deadlines remain unchanged; preserve all seven failed runs.
See `docs/architecture/maya_r2_w1_approval_file_runbook.md`. No implementation
or execution without separate approval. The operator accepted all 12 W1
observations from the third approval-file trial as bounded integration success:
`docs/architecture/maya_r2_w1_acceptance.md`. Preserve all nine failed W1 runs
and paid R1 history. The operator accepted W2-A as a bounded success: 48/48
observations, 57 host commands and 1,791 verified evidence hashes. See
`docs/architecture/maya_r2_w2a_acceptance.md`. The operator accepted W2-B
Revision 4 as a bounded success on 2026-12-21: 38/38 observations, ten
standalone controls, 296 host commands and 6,926 verified gate evidence hashes.
See `docs/architecture/maya_r2_w2b_acceptance.md`. W2-C design only is authorized:
`docs/architecture/maya_r2_w2c_recovery_reconciliation_design.md`. The broader W2
plan remains `docs/architecture/maya_r2_w2_memory_lifecycle_design.md`.
The operator approved five W2-C design clarifications; the 94-observation
matrix is frozen for review: `docs/architecture/maya_r2_w2c_acceptance_matrix.md`.
No W2-A/W2-B rerun, W2-C implementation or execution until separate approval;
no automatic retry, repair or W3 advance.
W2-C through W4 are later gates. No real data,
build, key, activation or provider call.
Use the approved R0-R5 plan; do not resume historical Gate A/G0-G7 work.
One initial implementation plus one evidence-driven correction per architectural
obstacle; then call out a diagnostics loop and stop for a deliberate decision.
