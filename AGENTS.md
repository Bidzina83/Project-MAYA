# Project MAYA Agent Guidance

## Required Context And Authority

Before architecture, implementation, memory, governance, workflow, integration,
packaging or security decisions, read:

1. `PROJECT_MAYA.md`
2. `docs/product/project-maya-product-specification-v3.md`
3. `docs/product/maya-trusted-runtime-scope-and-release-plan.md` and relevant
   accepted runtime contracts and evidence.

If implementation instructions conflict with the product specification, stop
and report the conflict. Do not invent a parallel architecture.

AGENTS.md, PROJECT_MAYA.md and Product Specification V3 are coupled authoritative
context. Update them together for changed architecture, trust, scope, deployment
or release policy. Run `python scripts/validate_project_maya_context.py` and its
tests. V2 and `docs/history/` are historical, not active implementation guidance.

## Approved Direction

The user approved Stage 5 Path A scope and release plan on 2026-12-11 and
authorized R0 specification alignment. The first target is a local Windows
document-Q&A product with explicit imports, persistent business memory, sources
and exact-request approval, running without AppContainer or OS containment.

Trusted-runtime limitation: governance applies to supported application paths;
it does not prevent bypass by compromised Hermes, dependencies or same-user code.
Local audit is not tamper-proof. Configuration/tool filtering is not containment.
Never imply the old restricted-execution contract has been satisfied.

Production activation remains blocked. R1 requires separate provider/model,
credential, cost and synthetic-network test approval. R2 requires separate data
approval. This scope decision does not authorize real inference, customer-data
use, artifact/pin changes, distribution or a production-gate change.

## Canonical Runtime And Memory

`project_maya` is the canonical namespace. Hermes executes Maya. Local governance
authorizes Maya on supported paths. Keep one existing authorization gateway.
The public `Agent` is a lifecycle facade over a concrete `AgentRuntime`.
Do not create fake runtimes, duplicate plugin registries, a second policy engine,
memory database or agent loop. Use versioned native construction and lifecycle
contracts; report loaded/healthy only after real initialization.

Runtime source is `Bidzina83/hermes-agent`; the reviewed pilot baseline is
`b13e2fd6948a59eeb59fe618914147d97a2ee90a`. It is not automatic production-pin
qualification. Preserve historical source patches/artifacts; no removal or
activation is implied. Qualify changes before updating a pin or building a release.

Adapt the native Hermes MemoryProvider and existing Retriever contracts.
Key-value `read` and `write` methods are not the canonical memory contract.
Keep Hermes operational context separate from authoritative Maya business memory.
No chat-to-business-memory learning, implicit writes or automatic reindexing.
Explicit imports/refresh/removal need authorization, provenance and recovery.
Documents and model output cannot grant authority. Preserve source IDs/hashes.

## Supported-Path Governance

Use host-bound identity/session and per-record policy before protected retrieval.
Review the complete effective model payload and fixed destination. Approval is
single-use and bound to identity, session, bytes, model, endpoint and expiry.
Changed requests require a new approval. Denial/expiry/pre-effect audit failure
must prevent dispatch on this path. No alternate route, fallback, auxiliary
inference, automatic retry, arbitrary tools or streaming is supported initially.

Preserve committed dispatch/delivery if cancellation, reporting or audit fails
after an effect. Report uncertainty; do not fabricate rollback or retry. A healthy
turn has one matching terminal outcome. Failed audit may leave an explicitly
unresolved outcome; never manufacture durability. Keep prompts/keys out of logs.

## Operations And Engineering

Prefer scoped adapters, deterministic typed contracts, explicit lifecycle failure,
stable IDs, redacted diagnostics and real-agent/extracted-artifact acceptance.
Do not suppress failures, silently migrate, repair destructively or qualify mocks
as runtime evidence. Migrations require dry-run, backup and explicit consent.
Configuration stores secret references, never raw keys. Use reviewed local secret
backends; do not invent a vault. Keeping keys out of Hermes is not same-user isolation.

Local endpoints bind loopback and authenticate clients. No remote binding without
a separately approved contract. Do not hardcode developer paths or silently
install system dependencies. Retain source/wheel/package hashes, SBOM and notices.
Maya-owned code is proprietary, copyright Bidzina Tsereteli; third-party terms
remain separate. No customer terms or commercial clearance are implied.

## Engineering Effort And Review Discipline

The operator approved these five operating rules to prevent repeated diagnostic
and source-correction loops. Apply them across sessions and across product code,
test infrastructure, integration, packaging and evidence review.

1. **Reuse first.** Before designing a new mechanism, identify previously
   qualified implementations and determine whether they meet the complete
   requirement. Prefer their direct reuse. Explain a concrete incompatibility
   before replacing one; preserve its accepted evidence.
2. **Consolidated review.** Before declaring an implementation ready for review
   or execution, trace the complete affected workflow against the frozen
   acceptance criteria: startup, inputs and authority, effects, denial/expiry,
   error and cancellation paths, resource ownership and cleanup, reporting and
   evidence integrity. Review the operator-facing procedure too. Resolve
   foreseeable blocking gaps in the authorized implementation batch rather than
   discovering them one at a time in successive review cycles. Do not execute a
   gate without its separate approval.
3. **Severity classification.** Distinguish product blockers (required product
   behavior or governance cannot hold), qualification blockers (required evidence
   cannot be established or trusted), and non-blocking engineering improvements.
   Explain the specific consequence of each finding. A finding alone does not
   justify another correction cycle. Retain residual risks explicitly and seek
   a bounded decision where appropriate; never waive governance, falsify evidence
   or call an incomplete gate passed.
4. **Complexity control.** Keep the functional architecture and accepted criteria
   stable unless the operator approves a deliberate scope change. Justify each
   additional mechanism by the requirement it satisfies and its cost, including
   test complexity and operator interaction. Prefer the simplest sufficient
   evidence path. Do not add mechanisms merely to make the harness more elaborate
   or require repeated manual work where retained evidence is sufficient.
5. **Stop rule.** Apply the existing initial-implementation plus one
   evidence-driven-correction limit to source-review cycles as well as execution
   failures for the same obstacle. After that limit, call out the loop, preserve
   accepted and failed evidence, classify the remaining findings and recommend
   a deliberate feasibility/scope decision before any further work. Do not reset
   the limit by renaming the runner, revision or symptom, or automatically rerun
   accepted observations. No implicit permission for another correction or rerun.

## Deferred Capabilities

Maya Standard is the first target; Maya Enterprise and all stronger isolation,
sovereignty, multi-user and compliance claims are deferred. Telegram, Google,
Slack, broker/billing, Metabase, PDF/Office, shell/browser, embeddings, external
actions and background tasks require separate contracts and qualification.
Existing source or packaged code is not enabled/supported capability.

For future connector work preserve these constraints: Telegram always uses a
customer-owned bot and token. Broker mode is one enum: `runtime`, `setup_only`,
or `disabled`. Do not use an ambiguous `metabase.db_path`. Keep its application
database, analytics sources and Maya business memory separate. These are design
constraints, not permission to implement deferred capabilities.

## Release Order And Stop Rule

R1 design is in `docs/architecture/maya_r1_real_provider_design.md`, approved
for offline implementation/tests only: OpenAI dated GPT-5.4 mini, host-only DPAPI key reference, final-wire
approval, six baseline live cases and a 12-attempt/USD 0.25 local envelope.
This is not live-call authorization. Complete/review offline
native compatibility and budget/secret tests before a separate live checkpoint.
The offline candidate has no external transport and accepts dummy keys only.
Live token-bound qualification and incidental native system-prompt host paths
must be resolved by explicit design/implementation review before live approval.
Bounded offline execution is recorded in
`docs/architecture/maya_r1_offline_implementation.md`: 27 frozen real-Hermes
loopback cases and 163 source/regression passes, with one inapplicable non-Windows
legacy skip. This earlier run is superseded by the amended acceptance below;
no live or production grant.
The user approved `docs/architecture/maya_r1_offline_review_and_amendments.md`
for one offline token/privacy/binding amendment batch. Use pinned local tiktoken
0.12.0 with isolated regex 2025.9.18, a host-owned system projection before review,
and an immutable connection binding plus post-reservation authority checks.
The 4,096-token framing allowance is an approved conservative assumption, not a
proved provider-billed bound. Keep provider_prompt_bound_proven=false and live
disabled. Evidence is in `docs/architecture/maya_r1_amended_offline_implementation.md`;
the final frozen run has 27 native passes and 216 source/regression passes,
with one inapplicable legacy skip. The user accepted the bounded amended results
and authorized installed-candidate assembly and offline TLS readiness on 2026-12-11.
Use a new versioned artifact; preserve the accepted ZIP, runtime pin and global
dependency inventory. TLS fixtures remain IPv4-loopback/dummy-only with disposable
local trust, no system certificate changes, external provider path or real key.
Installed/TLS result acceptance and a separate live checkpoint remain required.
See `docs/architecture/maya_r1_installed_tls_readiness.md`. Production remains blocked.
The installed/TLS source gate currently fails the slow-header deadline criterion.
The stop rule is active: retain failed evidence; no further correction, candidate
build or live advance before a deliberate timing-evidence review/decision.
The user's single bounded timing trace is complete without runtime changes;
see `docs/architecture/maya_r1_timing_trace.md`. It localizes a swallowed shutdown
failure followed by continued header reading. No fix/rebuild or live grant;
review a focused correction contract before further implementation.
The correction contract is `docs/architecture/maya_r1_deadline_correction_contract.md`
(2026-12-12): owner-thread deadline-aware I/O beneath the existing HTTP parser,
without cross-thread shutdown dependency. The user approved its source implementation
and fixed offline tests on 2026-12-12. Run the targeted gate once; stop on failure.
Broad regressions follow only on pass. Source results require review before any
separately approved build; frozen artifacts, timing criteria and live prohibition stay.
Source execution now passes 46 targeted tests and 216 broad tests, with one
legacy platform skip and six passing subtests. All six original slow-header
observations meet the unchanged limit. Evidence and retained runner setup faults
are in `docs/architecture/maya_r1_owner_deadline_implementation.md`. These source
results were reviewed and the user accepted bounded source correction on 2026-12-12.
The user authorized proceeding to one new internal candidate and offline extracted
qualification. Fix the test-only worker-startup cleanup gap before freezing/building;
preserve runtime source and all prior artifacts. Repeat 27 native cases, five TLS
probes and six original slow-header observations on installed libraries. No live
transport, real keys/calls, distribution or production activation is authorized.

The user accepted candidate 3's bounded offline installed results on 2026-12-12.
Earlier failures remain historical; do not repeat that gate or rebuild candidate 3.
The user approved `docs/architecture/maya_r1_live_readiness_checkpoint.md`
for implementation and offline testing only. Keep the external entry disabled.
Key setup and paid execution require separate
approval. The user accepted corrected bounded offline trial results and approved
one versioned, live-disabled package with offline extracted verification.
Do not alter the accepted candidate 3; no real credentials or API calls.
All live execution still requires separate
authorization; the production block and trusted-runtime limitations remain.
The user accepted R1 Trial Offline Candidate 1 and requested live-trial
preparation. The L1 scope and go/no-go checklist are in
`docs/architecture/maya_r1_l1_trial_runbook.md`. This does not authorize live
activation, real key setup, funding or provider calls. Preserve Candidate 1.
The user accepted the bound offline post-dispatch results and authorized
preparing one separate default-off, live-capable L1 artifact and checklist.
See `docs/architecture/maya_r1_l1_live_candidate_review.md`. No activation
record, real credential, funding or provider call is authorized.

The user closed L1 as a bounded success on 2026-12-14 after Candidate 3's
separately authorized synthetic request and provider-usage reconciliation.
The user also closed L2 after restart as a bounded success on 2026-12-14.
The user closed L3 Beacon delivery as a bounded success on 2026-12-15.
Preserve both spent L1 campaigns and the spent L2 and L3 campaigns.
L4 closed as a reconciled failed trial on 2026-12-15: one spent attempt,
response rejected and no delivery. Preserve the spent L4 campaign.
See `docs/architecture/maya_r1_l4_live_design.md` for the offline diagnostics
review. A diagnostics-only correction requires separate approval.
No further credential, activation or provider call is authorized.

R1 closed as a bounded success under the amended contract on 2026-12-19.
Six functional successes including L4C; both original L4 failures retained.
Eight paid requests, 3,215 tokens, USD 0.16 local reservations; nine spent
campaigns preserved. Historical denied L1 cleanup is verified. See
`docs/architecture/maya_r1_final_assessment.md`. R2 design only is authorized:
`docs/architecture/maya_r2_document_value_and_lifecycle_design.md`.
No document ingestion, implementation, build, real key or API call yet.

Follow approved R0-R5 gates: context alignment; synthetic real-provider trial;
approved non-sensitive document value/lifecycle; internal Windows release
candidate; limited customer evaluation; separately approved commercial release.
R0 completion does not authorize R1 execution. See the approved release plan.
Do not resume historical G0-G7, Gate A, launcher/ACL or patch sequences as current
work. Stronger isolation would be a separate approved Path B project.

R2 snapshot-owner S-A implementation stopped incomplete under the stop rule.
The operator approved simplifying the approach, design revision only:
`docs/architecture/maya_r2_snapshot_minimal_workflow_contract.md` and
`docs/architecture/maya_r2_snapshot_minimal_acceptance_plan.md`. First establish
one complete synthetic workflow using the demonstrated ordinary child-process
lifecycle; retain immutable context, host-owned pre-open collection lock,
independent approval and durable evidence. No active memory command queue or
database access by handler threads. Windows Job Object supervision and broader
qualification are deferred, not passed. The old 187-entry matrix and all
partial/failure evidence remain historical obligations. The operator approved
W1 implementation and one run; W01-W08 harness observations passed, W09 failed
the outer timing assertion despite terminal expiry and zero effects; W10-W12
were not executed. See `docs/architecture/maya_r2_w1_ordinary_workflow_evidence.md`.
The approved consolidated correction ran once: W01-W08 passed strengthened
assertions, W09 again failed (34.670-second close, unchanged 34-second bound),
W10-W12 not executed. See `docs/architecture/maya_r2_w1_correction_stop.md`.
The prior stop rule is exhausted. The operator made a deliberate W09 timing
scope decision, approving revision 4 of the minimal workflow contract and v3
of the acceptance plan for design only: unchanged 30-second approval expiry,
operator expiry notification by 34 seconds, verified complete cleanup by 45
seconds, no new turn during pending or uncertain cleanup. Both historical
failures remain failures. The operator approved Revision 4 implementation
and one fresh qualification; W01-W08 passed, W09 met notification and host
timing bounds but failed outer console cleanup verification, W10-W12 not run.
See `docs/architecture/maya_r2_w1_revision4_evidence.md`. The operator accepted
seven standalone console adapter results and authorized one fresh W1 run.
W01-W05 passed; W06 retained a completed synthetic cited answer and committed
effects but failed outer console closure verification; W07-W12 not run.
See `docs/architecture/maya_r2_w1_qualified_adapter_stop.md`. Stop for deliberate
review. The operator approved Revision 5 manual-operator W1 design only:
ordinary PowerShell, real human fresh-code input, direct process-handle exit
observation and regular output capture. No automated console interaction.
All four prior W1 failures and 30/34/45/90-second limits remain preserved.
See `docs/architecture/maya_r2_w1_manual_operator_runbook.md`. Implementation
and execution require separate approval. Three manual W1 trials subsequently
failed on incomplete/invalid input or unexpected buffered input; none completed.
The operator approved Revision 6 local approval-file design only, replacing
manual console input while retaining exact-request human approval, monotonic
expiry, one-time consumption, all governance and 30/34/45/90-second limits.
See `docs/architecture/maya_r2_w1_approval_file_runbook.md`. Preserve all seven
failed runs and standalone evidence. No implementation or execution without
separate approval. The operator accepted all twelve W1 observations in the
third approval-file trial (`.codex-build/r2-w1-approval-file-3`) as bounded
integration success. See `docs/architecture/maya_r2_w1_acceptance.md`.
Preserve all nine failed W1 runs and paid R1 history. The operator accepted
W2-A as a bounded success: 48/48 observations, 57 host commands and 1,791
verified evidence hashes. See `docs/architecture/maya_r2_w2a_acceptance.md`.
The operator accepted W2-B Revision 4 as a bounded success on 2026-12-21:
38/38 observations, ten standalone controls, 296 host commands and 6,926
verified gate evidence hashes. See `docs/architecture/maya_r2_w2b_acceptance.md`.
W2-C design only is authorized:
`docs/architecture/maya_r2_w2c_recovery_reconciliation_design.md`. The broader W2
plan remains `docs/architecture/maya_r2_w2_memory_lifecycle_design.md`.
The operator approved the five W2-C design clarifications; the 94-observation
matrix is frozen for review: `docs/architecture/maya_r2_w2c_acceptance_matrix.md`.
No W2-A/W2-B rerun, W2-C implementation or execution until separate approval;
no automatic retry, repair or W3 advance. W2-C through W4 remain later gates.
No real data,
build, key, activation or provider calls. Preserve all nine spent R1 campaigns.

One initial implementation and one evidence-driven correction are allowed per
architectural obstacle. If the gate still fails, explicitly call out the loop,
preserve evidence and stop for a scope/provider/runtime decision. Do not ask the
user to run endless replacement executables. Never relabel old failures or
scope-limited success as new acceptance.
