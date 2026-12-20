# Maya Trusted-Runtime Product Proposal And Release Plan

Date: 2026-12-11

Status: Stage 5 Path A scope and release plan approved on 2026-12-11.
The user accepted the bounded local-machine trial, approved this plan and
authorized R0. [Product Specification V3](project-maya-product-specification-v3.md)
is the authoritative aligned contract. R0 concerns documentation and the guard;
it does not authorize real inference, customer-data use, a new artifact,
production activation or customer distribution. Later gates require their
specific approvals. The proposal wording below records the approved design.

## 1. Decision And Product Promise

Propose a narrow first product: Maya the Info Manager, a local Windows document
assistant that answers questions from explicitly imported business documents,
shows source references, and obtains authorization before sending the prepared
request to one configured model provider. Keep persistent business memory and
policy/audit records local. An approved inference request can disclose selected
document content to the provider; local-first does not mean nothing leaves the
machine. Provider retention and processing terms must be reviewed before use.

The product runs as an ordinary non-administrator Windows application. Hermes,
Maya code, their dependencies, and the Windows user environment are trusted.
Governance is an implemented application control on supported workflows, not
an operating-system security boundary around an adversarial runtime.

This changes the intended first release, not merely a launcher setting. Do not
market it as the original fully restricted AI employee or a generally autonomous
agent. Keep the broader vision as a roadmap, not shipped capability.

## 2. Evidence And Limits

Accepted baseline: reset Stages 0-4 and the local-machine trial documented in
[the reset plan](../architecture/maya_project_reset_demo.md),
[package record](../architecture/maya_reset_stage4_packaging.md), and
[local trial runbook](../architecture/maya_reset_local_machine_trial.md).

The trial retained five runs: approval, denial, an additional denial, no-input
expiry, and approved restart. Dispatch/receipt counts were 1, 0, 0, 0, 1.
Both approved runs returned the same answer and persisted source identity.
Each run had a matching terminal audit, natural child exit 0, joined receiver
evidence and reported closed listeners. Import audit and 6,280 payload hashes
were unchanged. Read-only database inspection found integrity ok, schema 1,
two records and no vectors. The user accepted these bounded results.

The ordinary SQLite inspector could not open the database during the final
review. An immutable read-only inspection succeeded after verifying an empty
WAL. Retain this observation; normal installed health/inspection must pass in
the release lifecycle gate rather than treating the alternative as universal
doctor qualification.

This proves a synthetic supported workflow on the tested local environment.
It does not prove clean-machine support, useful real-model answers, arbitrary
document handling, general prompt-injection resistance, secret isolation,
tamper-resistant audit, multi-user isolation, or production readiness.

## 3. Proposed First-Release Scope

| Area | Included target | Deliberately excluded |
| --- | --- | --- |
| Deployment | One non-admin local Windows user, one active turn, dedicated local profile | Services, shared accounts, multi-tenant access, unattended/background agents, cross-platform support |
| Input | Local question entry and explicit operator-selected plain UTF-8 text imports | Folder crawling, arbitrary file tools, PDF/Office/OCR pipelines, web browsing |
| Memory | Existing local SQLite business store, text retrieval, stable IDs, source hashes, explicit import and approved removal/refresh workflow | Automatic learning from chat, implicit writes, embeddings, autonomous reindexing |
| Inference | One pinned provider/model/route per qualified profile; full effective request review and single-use approval | Arbitrary endpoints, provider fallback, automatic transport retries, auxiliary inference, streaming |
| Output | Local answer with admitted source references; generated-answer label; explicit failure/uncertainty | Automatic publication to third parties, factual-correctness guarantees, remote notifications |
| Governance | Host-bound local identity, scoped reads/imports, exact-request approval, expiry, denial and audited outcomes | Claims of preventing direct access by malicious same-user code or compromised Hermes |
| Operations | Supported launch, stop, restart, health, backup/restore, version reporting and controlled upgrade | Silent upgrades, destructive repair, automatic replay of uncertain operations |

The CLI is an acceptable evaluation surface. A modest local desktop interface
for import, question, approval, sources and run history is a later productization
task in the same release plan, not a second runtime or policy implementation.
It must be tested against the same gate before being called supported.

Standard is the first release target. Keep one core runtime. Defer Enterprise
availability and sovereign/strong-enforcement claims until a separate contract
and evidence justify them. Defer Telegram, Slack, Google, broker services,
managed model billing, Metabase, shell/browser tools and external business
actions. Existing code for these features is not release qualification.

## 4. Runtime And Repository Reuse

```text
Local operator -> Maya identity/profile and authorized import/retrieval
 -> native Hermes MemoryProvider -> real Hermes AIAgent
 -> authenticated local Maya model endpoint
 -> existing governance gateway + exact payload approval + durable audit
 -> one approved provider -> bounded response validation
 -> Hermes completion -> local answer, sources and accurate outcome report
```

Use Project-MAYA's canonical `project_maya` namespace and lifecycle facade;
do not implement a second agent loop, policy engine or memory database.

| Source | Reuse and remaining work |
| --- | --- |
| `Bidzina83/hermes-agent` | Retain reviewed pilot commit `b13e2fd6948a59eeb59fe618914147d97a2ee90a` as candidate baseline; review compatibility before any version change |
| `agent/contracts.py`, `agent/factory.py`, `adapters/hermes.py` | Reconcile the qualified pilot construction/lifecycle with the existing facade; do not claim the general facade already has pilot qualification |
| `governance.py`, `audit.py` | Retain one local policy authority and existing audit schema; preserve denied, committed, uncertain and audit-unresolved distinctions |
| `pilot_model_gate.py`, `pilot_entry.py` | Preserve accepted exact-request, timeout, receipt and report-failure behavior; refactor only through a versioned supported contract with parity tests |
| `pilot_memory_provider.py`, `pilot_business_memory.py` | Preserve native read-only registration and host retrieval receipts; do not ship fixed synthetic actors/fixtures as customer authorization |
| `memory/business.py`, `memory/retriever.py`, `memory/sqlite_vector.py` | Reuse explicit ingestion, provenance and storage; qualify real imports, mutation/recovery and restore before customer-data use |
| `config.py`, `model_config.py`, `secrets.py` | Review/adapt existing local settings and secret references for the one provider; no new ad hoc key store |
| Stage 2-4 acceptance and packaging scripts/tests | Retain negative cases and artifact provenance; add real-provider and customer-data gates without relabeling synthetic evidence |

The accepted ZIP remains unchanged. Pilot source/dependency versions are frozen
evidence, not an implicit replacement of production pins. Historical mandatory
patches and restricted launchers remain historical; this plan does not authorize
their deletion, activation or stacking into the new path.

## 5. Trusted-Runtime Limitations

1. Windows user permissions are the practical outer boundary. Without containment,
   compromised Hermes/dependencies or same-user software may read accessible files,
   change policy/audit/memory, discover tokens, or contact another endpoint.
2. Keeping a provider key in Maya rather than passing it to Hermes reduces normal
   exposure; it is not a secret boundary against malicious same-user processes.
   Loopback authentication similarly is not process isolation.
3. Deny, expiry and audit-failure closure are mandatory on supported interfaces.
   They are not proof that all possible SDK, plugin, subprocess and network paths
   are blocked. Disabled tools and prompts are configuration, not containment.
4. Documents and model output are untrusted data and cannot grant authority.
   Prompt injection remains a risk; no arbitrary code/tools or automatic business
   memory writes are enabled to act on it. Limited tools do not prove immunity.
5. Local audit records support troubleshooting and accountability but are not
   immutable, tamper-proof or independently attested. Missing audit before an
   effect blocks it; failure after an effect preserves committed/uncertain facts.
6. Approval covers the reviewed request and named destination, not correctness
   of the answer, all future turns, provider conduct or an already-sent request's
   recall. Cancellation after dispatch cannot undo external disclosure.
7. Answers are drafts grounded in retrieved sources, not authoritative business
   facts. Source provenance is not proof of semantic correctness or completeness.
8. Ordinary local files, databases and backups need access/retention controls.
   No application-level encryption-at-rest, secure erasure or regulated-data
   suitability is claimed without a separate implemented and tested contract.

Unsupported runtime changes/plugins or altered artifacts invalidate the tested
profile. Compatibility checks detect scoped mismatches, not every malicious edit.
If the customer requires security against compromised runtime code, Path A is
unsuitable: stop deployment and consider a separately bounded Path B project.

## 6. Staged Releases And Decision Gates

No calendar commitment or automatic advancement. Each stage needs a reviewed
contract, fixed acceptance matrix, retained evidence and an explicit go/no-go.

### R0: Approve Scope And Trust Contract

R0 alignment on 2026-12-11 establishes Product Specification V3, revised active
AGENTS.md/PROJECT_MAYA.md, historical V2/containment labels and a V3 context guard.
The previous root guidance is retained under `docs/history/`. No runtime or
artifact change accompanies this alignment; R1 still requires its own approval.

Actions: approve or amend this proposal; create a versioned trusted-runtime
specification and align AGENTS.md, PROJECT_MAYA.md, architecture/health labels
and the context validator with it. Preserve V2 and historical evidence without
claiming Path A meets V2's restricted-execution requirement. Map applicable V2
requirements to retained, deferred or replaced requirements explicitly.

Gate: no contradictory implementation guidance; clear supported workflow,
threat assumptions, data policy and claims. DP0: if bypass prevention is still
required, choose Path B instead. Approval of this proposal alone is not approval
to execute the later stages or activate production.

### R1: One Real Provider, Synthetic Data Only

The detailed [R1 design](../architecture/maya_r1_real_provider_design.md)
recommends a single dated OpenAI model, host-only credentials, final-wire approval,
persisted campaign limits and offline/live matrices. The initial approval was
for offline implementation and tests only. The separately authorized L1
request was closed as a bounded success on 2026-12-14; see the
[L1 closeout](../architecture/maya_r1_l1_live_candidate_review.md#candidate-3-l1-closeout).
The separately authorized L2 restart trial was also closed as a bounded
success on 2026-12-14; see the
[L2 closeout](../architecture/maya_r1_l2_live_design.md#l2-closeout).
The separately authorized L3 Beacon trial was closed as a bounded success
on 2026-12-15; see the [L3 closeout](../architecture/maya_r1_l3_live_design.md#l3-closeout).
L4 cancellation-fee abstention closed as a reconciled failed trial on
2026-12-15: one spent attempt, response rejected, and no answer delivered.
See the [L4 closeout](../architecture/maya_r1_l4_live_design.md#l4-closeout).
R1 closed as a bounded success under the amended contract on 2026-12-19;
see the [final assessment](../architecture/maya_r1_final_assessment.md).
Six functional successes including L4C, both original failures retained,
eight paid requests and 3,215 tokens reconciled; historical cleanup verified.
Further paid requests and real-key setup remain unauthorized.
The subsequent approved offline amendments introduce a pinned local tokenizer,
fixed host system projection and immutable endpoint binding. Exact local text
counts plus an explicitly assumed framing allowance replace a claim of exact
provider-billed prompt counting; see
[the amended evidence record](../architecture/maya_r1_amended_offline_implementation.md).

Actions: first select one provider/model, customer-owned key, fixed endpoint,
small spend/request ceiling and provider data terms. Obtain explicit approval
for credentials, network use and cost. Design the provider response/error contract
before implementing it; keep keys out of Hermes inputs and logs on this path.

Gate: real AIAgent on the installed artifact completes the approved request;
denial/expiry send zero requests; observed requests match reviewed bytes; no
fallback/retry/auxiliary inference; bounded malformed/error/rate-limit/disconnect
and cancellation handling; redacted reports and complete or explicitly unresolved
terminal audits. Unknown delivery stays uncertain with no automatic repeat.
Repeat fresh-process sessions with source-backed answers and citations.

DP1: if a provider API is incompatible, permit one evidence-driven adapter
correction, then decide one alternative provider/version or stop. Do not resume
core patch accumulation. A fixed synthetic answer cannot satisfy this gate.

### R2: Real Document Value And Memory Lifecycle

The operator authorized [R2 design](../architecture/maya_r2_document_value_and_lifecycle_design.md)
only after R1 closure. Implementation, document admission and inference
require separate approval.

Actions: with separate data approval, use a small operator-curated set of
non-sensitive documents the operator may disclose. Define import limits,
encoding, duplicate/update/removal, provenance, retention, partial-write recovery
and backup semantics before coding. Give each question an expected source and
answer/abstention criterion; keep disallowed canary records separate.

Gate: on at least ten predeclared questions, at least nine answers meet the
operator's source/correctness rubric; all citations resolve and every designated
unanswerable case abstains. All access-denial, stale-source, cross-session,
injection-canary and no-implicit-write checks must pass, regardless of usefulness
score. Confirm independent restart and logical backup/restore equality.
Import failures must report complete/partial/unchanged outcomes honestly.

DP2: if usefulness fails but boundaries hold, change retrieval once and replay
the frozen set; report separately any new questions to avoid moving the goalposts.
If still weak, reduce supported tasks or stop before building connectors/UI.
Any protected-content leak blocks advancement regardless of answer quality.

### R3: Internal Release Candidate And Windows Reliability

Actions: assemble a new versioned package after R1/R2 acceptance. Add the minimal
local interface if approved, operational doctor, backup/restore, configuration
validation and upgrade/rollback contracts. Review dependency vulnerabilities,
provenance, notices, proprietary license terms and signing/update strategy.
Do not weaken known tests to package successfully.

Gate: run on a genuinely clean supported Windows environment without repository
or developer Python; verify install/extraction, approval/denial/expiry, restart,
uninstall preserving/exporting data, normal read-only inspection, restore and
upgrade/rollback. Exercise two additional fresh profiles and twenty scripted
turns with no hangs, orphan owned processes, unexplained dispatches or fabricated
successes. Retain source-to-wheel/package hashes and third-party notices.

DP3: if no clean environment is available, keep the artifact internal; do not
claim clean-machine support. Narrow the supported OS/version set if necessary
rather than declaring every Windows installation compatible.

### R4: Limited Customer Evaluation

Actions: obtain release-specific approval, issued evaluation terms and explicit
trusted-runtime disclosure. Propose one to three consenting evaluators with
non-sensitive, authorized documents and customer-owned model accounts. Define
support, retention/deletion, feedback collection and incident-stop procedure.
No automatic telemetry or collection of customer prompts/documents.

Gate: evaluators complete import, ask, approve/deny, source verification, restart
and backup/restore unassisted; record workflow usefulness and failure frequency.
No unresolved critical/high release risk or lost/unauthorized business mutation.
Agree acceptance thresholds and evaluation duration before starting.

DP4: repeated approval confusion or poor value pauses rollout for one workflow
correction. Any unapproved disclosure on a supported path pauses the evaluation,
preserves evidence and triggers incident review. Do not silently retry effects.

### R5: First Commercial Standard Release

Actions: consolidate accepted R1-R4 evidence, supported-platform matrix, known
limitations, support/backup guidance, dependency/license review, commercial
terms, update authenticity/rollback and an explicit release-owner decision.
Maya code remains proprietary, copyright Bidzina Tsereteli; third-party terms
remain distinct. Commercial clearance and release approval are separate gates.

Gate: only the qualified scope is enabled and advertised. No autonomous employee,
enterprise isolation, regulatory compliance or adversarial-runtime guarantee.
Production activation requires a separate approved implementation/release change;
this document does not authorize flipping the existing blocked gate.

## 7. Expansion After Demonstrated Value

Propose one capability at a time after the first scope proves useful. For a
messaging expansion, use a customer-owned Telegram bot/token and exact user/chat
allowlists. Characterize native intake first; authenticate the human, apply
retrieval/egress policy, bind approval to the final request and separately
authorize external answer delivery. A local approval is not authority to post
to a chat. Revocation/replay, errors, token handling and delivery uncertainty
need real acceptance before activation.

Google/Slack, write actions, Office/PDF processing, background tasks, embeddings,
broker/billing and Metabase each require their own scoped contract and benefit
case. None is implicitly included in a text-Q&A release. Stronger isolation can
be evaluated later without discarding the working application contracts, but
is not promised on a date or made a prerequisite of Path A feasibility.

## 8. Effort Control And Immediate Next Action

Use one initial implementation and one evidence-driven corrective cycle for
the same architectural obstacle. If the fixed gate still fails, call out the
loop immediately, preserve failures and stop for a scope/provider/runtime
decision. Do not request successive executable runs for isolated symptoms.
Review the complete affected workflow before distributing a replacement.

Immediate next action after R0 alignment: propose the bounded R1
provider/cost/credential contract for explicit approval. Do not start real
inference, collect customer documents or rebuild the accepted artifact now.
