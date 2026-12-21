# Project Maya Product Specification V3

**Version:** 3 - Trusted-Runtime Standard

**Status:** Approved product scope and release contract (2026-12-11)

**Product:** Maya the Info Manager

**Core execution runtime:** Hermes Agent

**Implementation status:** bounded synthetic pilot accepted; product release
not qualified. Production activation remains blocked.

## 1. Authority And Approval

The user approved [Stage 5 Path A and its R0-R5 release plan](maya-trusted-runtime-scope-and-release-plan.md)
on 2026-12-11 and authorized R0 specification/context alignment. This specification
supersedes [V2](project-maya-product-specification-v2.md) for current implementation
direction, first-release scope and trust promises. It does not retroactively
qualify V2, restricted execution, historical patches or installers.

AGENTS.md, PROJECT_MAYA.md and this specification are coupled source-of-truth
files. Keep architecture/scope/trust/release-policy changes aligned and run
`scripts/validate_project_maya_context.py`. The approved release plan supplies
the stage-specific gates. Historical next-step instructions are not current work.
If implementation instructions conflict with the product specification, stop
and report the conflict before coding. Do not silently weaken acceptance gates.

## 2. Product And First Release

Maya is an installable, local-first information manager, not a pure SaaS product
or generic chatbot. The first product is Maya Standard: a local Windows document
assistant for one non-admin user, one active turn, explicitly imported UTF-8 text,
authorized retrieval and generated source-backed answers displayed locally.
It must obtain approval before dispatching the complete prepared request to one
qualified model provider. No autonomous employee or unrestricted agent claim.

One core runtime is retained. Maya Enterprise is deferred, not a second engine
or a currently available edition. Other platforms, shared/multi-user deployments,
sovereign and regulated-data/compliance claims require independent qualification.

## 3. Trusted Runtime And Security Promise

Trusted-runtime limitation: governance applies to supported application paths;
it does not prevent bypass by compromised Hermes, dependencies or same-user code.
The OS, local account, Maya, Hermes and installed dependencies are trusted.
The runtime is an ordinary Windows process, without AppContainer or OS containment.
Ordinary user permissions are the outer boundary, not per-process separation.

On supported interfaces, missing identity/policy, denied or expired approval,
invalid retrieval/context and required pre-effect audit failure must fail closed.
These are executable application checks, not model instructions or mere logging.
Tool filtering, a configured base URL, loopback tokens and keeping credentials
out of normal Hermes inputs do not prevent arbitrary same-user bypass.

Compromised code may read user-accessible files/secrets, alter memory/policy/audit
or use another network path. Local audit is not tamper-proof, immutable or
independently attested. No application-level encryption-at-rest or secure erasure
is claimed without a separately qualified contract. State these limits in setup,
support and release descriptions, not only internal documentation.

Documents, prompts and model output remain untrusted data, never authority to
change permissions. Prompt injection and incorrect answers remain risks; tools
being absent does not prove immunity. If adversarial-runtime bypass prevention
is essential, Path A is unsuitable; pursue a separately approved stronger boundary.

## 4. Local Authority And External Disclosure

Customer files selected for import, business memory, policy, governance records,
operational state, secrets and backups remain customer-controlled and local.
An authorized inference request can disclose approved excerpts to the configured
provider. Local-first does not mean offline or that no content leaves the machine.
Select/review provider processing and retention terms before any real-data stage.
Cloud services do not become authoritative memory or policy authority.
No automatic telemetry or collection of customer prompts/documents.

## 5. Runtime And Lifecycle Contract

`project_maya` is the canonical namespace. The public `Agent` is a lifecycle
facade over a concrete `AgentRuntime`; Hermes is the actual execution engine.
Reuse the existing gateway, audit, configuration, secret references, native
MemoryProvider and Retriever/SQLite contracts. Do not create fake runtimes,
duplicate registries, policy engines, databases or agent loops.

```text
Local operator -> host-bound identity/profile -> governed import/retrieval
 -> native Hermes MemoryProvider -> real Hermes AIAgent
 -> authenticated loopback Maya endpoint -> existing authorization gateway
 -> exact-request approval and pre-dispatch audit -> one qualified provider
 -> response validation -> Hermes completion -> local answer/sources/outcome
```

Use explicit created/starting/running/stopping/stopped/failed states, startup
rollback, bounded shutdown and owned-child exit observation. Never label a stub
loaded or a failed component healthy. New facade/UI integration requires parity
tests against the accepted pilot; existing general APIs are not implicitly qualified.

The source is `Bidzina83/hermes-agent`; reviewed pilot commit is
`b13e2fd6948a59eeb59fe618914147d97a2ee90a`. Keep accepted candidate dependencies
and provenance until a separately reviewed version change. R0 changes no runtime
pin, source overlay, artifact or production-gate code. Do not stack historical
mandatory patches into Path A or delete them without specific approval.

## 6. Model Authorization And Outcomes

One fixed provider/model/endpoint per qualified profile. Host-authenticated
identity and session cannot come from model output or prompt fields. Bind approval
to actor, session, exact effective payload, model, endpoint, expiry and one attempt.
Show retrieved content in the reviewed request. Changed bytes need fresh approval.
Consume approval once; no fallback, auxiliary inference, automatic retry or streaming.

No dispatch after pre-dispatch cancellation, denial or expiry. Once sent, disclose
that cancellation cannot recall the request. Distinguish decision, dispatch,
delivery, answer, audit health and cleanup. Unknown delivery stays uncertain,
not zero-effect failure. No automatic replay of an uncertain request.

Healthy audit has one matching terminal outcome. Required audit failure before
an effect blocks it; failure afterwards preserves committed effects and explicit
audit-unresolved status. Report-write failure cannot hide dispatch/delivery facts.
Logs contain bounded IDs/hashes/counts and fixed errors, not keys or prompt bodies.
Generated answers are not authoritative facts; validate admitted source references
and fail without fabricated answers when context or response validation fails.

## 7. Business Memory And Mutations

Use native Hermes MemoryProvider lifecycle and the existing normalized Retriever
and local SQLite business store. Key-value `read` and `write` methods are not the
persistent-memory contract. Hermes operational history/preferences remain separate
from authoritative business records. Indexes are derived; conversation completion
does not authorize learning, ingestion or a business-memory write.

Authorize reads per record and bind retrieved context/provenance to the current
turn before egress. Preserve IDs, source paths/hashes, extractor/schema versions,
trust and retention metadata. Unknown citations cannot support a success claim.
Explicit operator import/refresh/removal needs policy, source validation, defined
duplicate/supersession and partial-failure behavior, audit and recovery. No hidden
folder crawling, reindexing or destructive repair. Migrations default to dry-run,
backup existing state and require explicit consent and independent readback.

## 8. Secrets, Interface And Operational Scope

Configuration stores secret references, never raw credentials. Review the existing
platform secret backend before provider use; no ad hoc vault or keys in artifacts,
logs, prompts or source control. Keep provider keys out of normal Hermes exchange,
without claiming same-user secret isolation. Use loopback-authenticated local
endpoints, request limits, versioned routes and secret-safe errors. A future local
UI needs the same gates, plus applicable browser-origin/CSRF controls; it is not
a parallel authority. Remote API binding needs a separate approved contract.

Qualify launch/stop/restart, normal health inspection, backup/restore, supported
upgrade/rollback, data-preserving uninstall/export and recovery before release.
Use configurable data roots, no developer paths or silent system installs.
Package actual pinned inputs with hashes, provenance, dependency/license review,
SBOM/notices and an approved authenticity/update strategy. Included code is not
automatically configured, enabled, healthy, authorized or supported capability.

Maya-owned code is proprietary, copyright Bidzina Tsereteli; third-party licenses
are separate. Customer evaluation/commercial terms and redistribution clearance
require separate decisions. Internal ZIP evidence is not commercial release approval.

## 9. Deferred Scope

Defer connectors (Telegram, Google, Slack), broker/OAuth and managed billing,
Metabase, shell/browser/filesystem tools, PDF/Office/OCR, embeddings, background
agents, external actions and automatic publication. Preserve their existing
source/contracts as future design inputs, not first-release promises.
Future Telegram always uses a customer-owned bot/token and exact allowlists;
inbound identity and outbound publication need separate authorization. Broker
mode remains one enum (`runtime`, `setup_only`, `disabled`) if later introduced.
Metabase application database, analytics sources and Maya memory remain distinct;
it is not a default required component of this release.

## 10. Release Gates And Current Authorization

The [R1 design recommendation](../architecture/maya_r1_real_provider_design.md)
was approved for offline implementation/tests only. Its provider/credential/budget
matrix is not permission to make real calls. The current candidate has only a
loopback fixture transport and dummy credentials. Input-token qualification and
incidental native prompt host paths remain live prerequisites. Offline acceptance,
any necessary design amendment and later live execution approval remain separate.
The [offline implementation record](../architecture/maya_r1_offline_implementation.md)
retains 27 passing frozen native-loopback cases and 163 source/regression passes,
with one inapplicable legacy non-Windows skip. This earlier evidence is historical;
it does not close R1 or the two stated pre-live prerequisites.
The [R1 review and amendments](../architecture/maya_r1_offline_review_and_amendments.md)
also identify an uncovered transport-binding timing defect. The user explicitly
approved the conservative local envelope, host-owned system projection and binding
correction for offline implementation/tests. This changes the original R1 full
prompt-bound requirement explicitly: exact local text/UTF-8 bounds plus a 4,096
framing allowance are an operational envelope, not a provider-billed guarantee.
Keep provider_prompt_bound_proven=false, qualify the local components separately,
and keep live disabled. The [amended evidence record](../architecture/maya_r1_amended_offline_implementation.md)
does not imply result acceptance or live/installed qualification. Product scope,
trusted-runtime limits and the no-real-calls restriction remain unchanged.
Final amended execution records 27 frozen native passes and 216 source/regression
passes, with one inapplicable legacy non-Windows skip. The user accepted these
bounded amended results on 2026-12-11 and authorized a new installed candidate
and offline TLS readiness tests. Preserve the accepted ZIP, Hermes pin and global
dependency inventory. This authorization permits local IPv4-loopback HTTPS
fixtures with dummy credentials and disposable local trust, not real calls,
real-key setup, changes to Windows certificate stores or an external provider
transport. See [installed/TLS readiness](../architecture/maya_r1_installed_tls_readiness.md).
Result acceptance and a separate live checkpoint remain required; the assumed
framing allowance is not relabeled as a proved provider token bound.
The installed/TLS source gate currently fails its slow-header deadline criterion.
Further corrections/builds are stopped pending a deliberate timing-evidence
review under the stop rule. Other passing results cannot qualify this gate.
The separately approved three-observation timing trace has completed on the
same frozen candidate without runtime/criteria changes. It localizes a swallowed
interruption error followed by continued header reading; see
[the timing evidence](../architecture/maya_r1_timing_trace.md). No corrective
implementation, rebuild, acceptance or live grant follows from this diagnosis.
The [focused correction contract](../architecture/maya_r1_deadline_correction_contract.md)
dated 2026-12-12 proposes owner-thread deadline enforcement beneath the existing
HTTP parser, without relying on cross-thread shutdown. The user explicitly approved
its source implementation and fixed offline tests on 2026-12-12. Run the targeted
gate once and stop on failure; broad source regressions follow only on pass.
Unchanged timing criteria, source-result review before separate packaging approval,
and the stop rule apply. No package rebuild or real calls are authorized. Product
scope/trust and the live-call prohibition are unchanged.
The source implementation has now passed the 46-case targeted gate and 216
remaining broad tests, with one inapplicable legacy skip and six passing subtests.
All six original slow-header observations meet unchanged criteria; see
[the source evidence](../architecture/maya_r1_owner_deadline_implementation.md).
The user reviewed and accepted the bounded source correction on 2026-12-12 and
authorized proceeding to one new internal candidate and offline extracted tests.
Repair the test-only worker-startup cleanup gap, qualify and freeze before building.
Repeat 27 native cases, five TLS probes and six unchanged slow-header observations
on the installed libraries. No installed artifact is qualified by source tests
alone. No real keys/calls, external transport, distribution or production activation
is authorized by this packaging step.

Follow the approved plan's fixed acceptance matrices and decisions:

| Gate | Required outcome | Permission boundary |
| --- | --- | --- |
| R0 | V3, coupled context, historical status and guard aligned | Documentation/guard work only |
| R1 | One real provider with synthetic data, exact-request counts, denial/expiry/error/uncertainty and redaction evidence | Separate provider/model/endpoint, key, request/spend cap and network-test approval before execution |
| R2 | Approved non-sensitive document usefulness, access checks, provenance and memory lifecycle | Separate data approval; no arbitrary customer data |
| R3 | Versioned internal artifact, clean Windows, UI if approved, health, install/uninstall, restore and upgrade/rollback | Separate packaging/implementation scope; local development trial is not clean-machine proof |
| R4 | Consenting limited customer evaluation with terms, disclosure and fixed success/stop criteria | Explicit evaluation/release approval |
| R5 | Consolidated qualified evidence, commercial/legal/support/update readiness | Separate release-owner decision and production activation change |

Accepted pilot Stages 0-4 and five local trial runs remain bounded synthetic
evidence, not completion of R1-R5. Production activation remains blocked.
The user accepted candidate 3's bounded offline installed results on 2026-12-12.
The user separately approved the
[live-provider readiness contract](../architecture/maya_r1_live_readiness_checkpoint.md)
for implementation and offline testing only. Keep external execution disabled;
the corrected bounded results were accepted and one versioned internal trial
package with offline extracted verification was separately approved.
The user accepted R1 Trial Offline Candidate 1 for its bounded installed results
and authorized live-trial preparation under the
[L1 runbook](../architecture/maya_r1_l1_trial_runbook.md). Candidate 1 stays
offline-only; the L1 artifact and launch procedure require separate review.
The bound offline L1 results were accepted and a separate default-off
[live-capable L1 candidate](../architecture/maya_r1_l1_live_candidate_review.md)
was initially authorized for preparation and review only. On 2026-12-14 the
user closed the separately authorized Candidate 3 L1 run as a bounded
synthetic success. This is one provider-path result, not R1 completion.
The separately authorized L2 restart trial was also closed as a bounded
synthetic success on 2026-12-14. Preserve the spent campaigns. This does
not close R1. The separately authorized L3 Beacon delivery trial was closed as a
bounded synthetic success on 2026-12-15. Preserve its spent campaign.
L4 abstention closed as a reconciled failed trial on 2026-12-15, with one
attempt and no answer delivery. Preserve both failed free-text L4 campaigns.
R1 closed on 2026-12-19 under the amended contract: six bounded functional
successes including L4C, eight paid requests and 3,215 tokens reconciled,
USD 0.16 local reservations and nine spent campaigns preserved. Historical
denied L1 cleanup verified. See the [final assessment](../architecture/maya_r1_final_assessment.md).
R2 design only is authorized; see [R2 design](../architecture/maya_r2_document_value_and_lifecycle_design.md).
Subsequent R2 synthetic characterization established native immutable-context
compatibility; S-A implementation stopped incomplete. The operator approved a
simplified design revision only:
[R2 minimal workflow](../architecture/maya_r2_snapshot_minimal_workflow_contract.md).
Proposed W1 reuses ordinary owned-child process management, host-owned pre-open
collection locking, immutable governed context, exact approval and durable
evidence. No active memory queue or handler-thread business DB access. The
stronger Job Object supervision and broader qualification are deferred, not
passed. Preserve the original 187-entry matrix and all previous evidence.
The operator approved W1 implementation and one run. W01-W08 harness observations
passed; W09 failed the outer timing assertion despite terminal expiry and zero
effects; W10-W12 were not executed. See [W1 evidence](../architecture/maya_r2_w1_ordinary_workflow_evidence.md).
The approved consolidated correction ran once: W01-W08 passed strengthened
assertions; W09 again failed (34.670-second close, unchanged 34-second bound),
W10-W12 not executed. See [correction stop record](../architecture/maya_r2_w1_correction_stop.md).
The prior stop rule is exhausted. The operator approved a deliberate W09
timing-scope decision in minimal workflow contract revision 4 and acceptance
plan v3, design only: 30-second approval expiry unchanged, explicit operator
expiry notification by 34 seconds, independently verified complete cleanup
by 45 seconds. No subsequent turn while cleanup is pending or uncertain.
Both historical failures remain failures. The operator approved Revision 4
implementation and one fresh qualification; W01-W08 passed, W09 met
notification and host timing bounds but failed outer console cleanup
verification, W10-W12 not run. See [Revision 4 evidence](../architecture/maya_r2_w1_revision4_evidence.md).
The operator accepted seven standalone console adapter results and authorized
one fresh W1 run. W01-W05 passed; W06 retained a completed synthetic cited
answer and committed effects but failed outer console closure verification;
W07-W12 not run. See [adapter run stop record](../architecture/maya_r2_w1_qualified_adapter_stop.md).
The operator approved Revision 5 manual-operator W1 design only: real human
approval in ordinary PowerShell, direct process-handle exit observation and
regular output capture without automated console interaction. All four past
failures and 30/34/45/90-second limits remain preserved. See the
[manual runbook](../architecture/maya_r2_w1_manual_operator_runbook.md).
Three manual W1 trials subsequently failed on incomplete/invalid input or
unexpected buffered input. The operator approved Revision 6 local approval-file
design only: independent human submission in a second ordinary PowerShell
window, exact challenge/request binding, monotonic expiry and single-use
consumption. All governance and deadlines remain unchanged, all seven failed
runs preserved. See the [approval-file runbook](../architecture/maya_r2_w1_approval_file_runbook.md).
The operator accepted all 12 W1 observations from the third approval-file
trial as bounded integration success. See [W1 acceptance](../architecture/maya_r2_w1_acceptance.md).
Preserve all nine failed W1 runs and paid R1 history. The operator accepted
W2-A as a bounded success: 48/48 observations, 57 host commands and 1,791
verified evidence hashes. See [W2-A acceptance](../architecture/maya_r2_w2a_acceptance.md).
The operator accepted W2-B Revision 4 on 2026-12-21 as a bounded success:
38/38 observations, ten standalone controls, 296 host commands and 6,926
verified gate evidence hashes. See [W2-B acceptance](../architecture/maya_r2_w2b_acceptance.md).
W2-C design only is authorized: [interrupted operations, recovery and reconciliation](../architecture/maya_r2_w2c_recovery_reconciliation_design.md).
The operator approved five W2-C design clarifications; the
[94-observation matrix](../architecture/maya_r2_w2c_acceptance_matrix.md) is frozen for review.
The broader [W2 plan](../architecture/maya_r2_w2_memory_lifecycle_design.md) remains in force.
No W2-A/W2-B rerun, W2-C implementation or execution until separate approval;
no automatic retry, repair or W3 advance. W2-C through W4 remain later gates.
The existing trusted-runtime limitations, product scope and release
gates are unchanged.
Production activation remains blocked. No data ingestion or real inference is authorized.
Real key setup and paid requests require separate approval. Approval of scope or R0 does not
authorize inference, customer data, changing a runtime pin, automatically
rebuilding/distributing artifacts or production activation.

## 11. V2 Requirement Disposition

| Earlier requirement | V3 disposition |
| --- | --- |
| Canonical namespace, real Hermes, native contracts and lifecycle | Retained; general adapter parity still requires qualification |
| Local authoritative data, provenance, explicit governance and recovery | Retained on supported application paths |
| Restricted Hermes and independent prevention of alternate access/egress | Replaced by explicit trusted-runtime assumptions; not claimed satisfied |
| Per-path authorization, model egress, read/write and outcome auditing | Retained as application requirements, not adversarial process isolation |
| Standard and Enterprise with one core | Standard first; Enterprise capability/sovereignty promises deferred |
| Metabase included/default; full connectors, broker, tools and profiles | Deferred; not mandatory dependencies of the first release |
| Broad platform deployment and complete installer suite | Windows first, only after R3 platform/lifecycle evidence |
| Native operational memory, sessions and business-memory integration | Separate stores retained; broad session/worker qualification not inherited |
| Commercial licensing, secrets, supply-chain and release readiness | Retained as explicit future release gates, not implied by synthetic tests |

Original V2, restricted contracts, frozen case inventories and earlier failures
remain available as historical records. Path B could evaluate stronger protection
later; it is not a hidden dependency or a promise of Path A delivery.

## 12. Stop Rule

One initial implementation and one evidence-driven correction per architectural
obstacle. If the fixed gate still fails, call out the diagnostics loop, retain
failure evidence and stop for an explicit scope/provider/runtime decision.
Review the complete affected path before issuing another executable. No moving
test criteria, relabeled failures, fabricated qualification or unbounded patching.
