7Maya Reset: Evidence-First Integration Pilot

## Current Disposition (2026-12-11)

The bounded pilot and local-machine trial were accepted. The user approved Stage
5 Path A and authorized R0. Product Specification V3 is now authoritative;
`docs/product/maya-trusted-runtime-scope-and-release-plan.md` is the approved
R0-R5 sequence. Creation-time status and implementation approvals below are
retained history, not a pending request to repeat Stages 0-4 or return to V2.
R0 changes documentation/validation only; R1 execution requires separate approval.

Date: 2026-12-11

Status: detailed planning proposal. This document does not activate the pilot,
remove enforcement, upgrade Hermes, or authorize a release. Implementation of
the unsandboxed experiment requires explicit approval of its bounded exception
to the existing restricted-execution requirements. V2 remains authoritative.

## 1. Purpose And Decision

Establish whether a real Hermes turn can reliably use Maya business memory and
honor Maya's decisions on the supported model-request path on native Windows.
Learn the behavior of the selected Hermes release before building an adapter
around assumptions. Do not rewrite Hermes or the whole Maya product.

The pilot deliberately runs without AppContainer or equivalent OS containment.
It proves supported workflow behavior, not prevention of bypass by a compromised
runtime. A successful pilot is followed by an explicit product decision:

1. Finalize an unsandboxed product direction and revise its security promises.
2. Retain the original stronger end state and evaluate enforcement separately.
   AppContainer is a candidate technology, not the end state itself.
3. Reconsider the Hermes integration if the workflow itself cannot be made
   predictable within the bounded effort below.

Do not silently turn a successful experiment into approval of option 1 or 2.

## 2. What We Know And What We Do Not

Conversation-reported Windows results showed an ordinary Hermes synthetic turn
returning an answer after approval and no answer after denial. Earlier isolated
profiles also reported successful exchanges. These do not qualify this checkout
or prove a universal Windows/Hermes incompatibility or compatibility.

Previous reset launcher attempts mixed new execution paths with old fixture,
stderr, consent, timing, and final-report assumptions. Some candidates failed
review before execution. Missing implementation is not a measured Windows denial.

The old reset document and launcher experiments are absent from the checkout
inspected for this plan. Do not reconstruct their test success from chat history
or call absent artifacts current repository assets. If recovered, preserve their
hashes and retain them as historical evidence, not dependencies of this pilot.

## 3. Repository Provenance

Inspected checkout: `https://github.com/Bidzina83/Project-MAYA`.
Local HEAD at inspection: `1e9dd65dadb8b7a19c027b88246d6581724d114f`.
The origin URL was inspected locally; remote branch equality was not verified.
Before implementation, record the actual branch, HEAD, worktree changes and
dependency pins. Before relying on a GitHub artifact, verify it exists at the
selected commit. No pull, push, dependency upgrade or branch reset is implied.

Runtime source: [Bidzina83/hermes-agent](https://github.com/Bidzina83/hermes-agent).
This is the intended source of the real Hermes runtime, not an optional reference.
Its current branch, HEAD, contents and upstream freshness have not been verified
for this plan. Review it first and select an exact commit from that repository;
do not substitute a moving upstream branch or a downloaded wheel implicitly.
Use NousResearch upstream only as a comparison source unless a different runtime
source is explicitly approved. Maya code paths below refer to Project-MAYA;
Hermes runtime paths must be recorded against the separately selected fork commit.

### Reuse Inventory

All paths below are relative to that repository. Reuse means review and test,
not an assertion that current implementations satisfy the pilot contract.

| Existing source | Planned use | Qualification needed |
| --- | --- | --- |
| `src/project_maya/governance.py` | Existing ActionRequest, gateway, policy rules and denial semantics; one policy authority | Confirm operation, actor, target and classification bindings; add exact-request approval binding outside broad wildcard rules |
| `src/project_maya/audit.py` | Existing local audit interface and event serialization | Verify write failure behavior, redaction and durable outcome reporting; no tamper-proof claim |
| `src/project_maya/agent/contracts.py`, `agent/factory.py` | Keep canonical lifecycle facade, health and failure vocabulary | Exercise real construction/start/run/stop, not just factory mocks |
| `src/project_maya/adapters/hermes.py` | Review existing AIAgent normalization and construction shim first | Test against the selected Bidzina83/hermes-agent commit; no runtime claimed loaded merely because imports work |
| `src/project_maya/memory/sqlite_vector.py` | Existing SQLite storage, stable records and text retrieval; omit embeddings initially | Restart durability, schema handling, read filtering and backup readback |
| `src/project_maya/memory/retriever.py`, `memory/provider.py` | Existing governed memory read/write boundary | Verify authorization before returning records or mutating storage |
| `src/project_maya/memory/business.py` | Existing text ingestion, chunk IDs, source hash and provenance | Check partial-ingestion semantics, duplicates and source identity; start with explicit synthetic text |
| `src/project_maya/memory/hermes_plugin.py` | Starting point for the native Hermes memory integration | Select exactly one read-only retrieval path; do not expose write/rebuild tools. Existing sync_turn intentionally does not write business memory |
| `src/project_maya/config.py`, `model_config.py`, `secrets.py` | Reuse validated local config and secret references where needed | Ensure a pilot cannot accidentally load production tokens, tools or provider fallbacks |
| `src/project_maya/packaged_skills/business-memory/SKILL.md` | Optional user-facing workflow guidance after functional acceptance | A skill is guidance, never authorization or the enforcement point |
| `tests/test_agent_public_api.py`, `tests/test_memory_interface.py` and relevant existing adapter/memory/policy tests | Regression base for reused modules | Run exact selected tests and retain failures/skips; add real-process acceptance tests |
| `scripts/validate_project_maya_context.py` | Protect aligned product guidance | Must pass after context changes; it does not qualify runtime behavior |

### Keep Out Of The Pilot Runtime

- Historical `patches/hermes/` mandatory-mode overlays and G0-G7/session-write
  candidates: retain evidence; do not stack them into the new experiment. This
  does not authorize stripping patches already in the user's Hermes fork.
  Review their presence, activation and dependencies first. Any required source
  removal or behavior change needs a separate, explicit decision.
- AppContainer, WFP, elevated C# launcher, pipe protocol, Tailscale listener,
  per-attempt ACL experiments and final-output journal qualification.
- `hermes_plugins/candidate*.py`, session authority experiments and restricted
  candidate transports: inspect only when needed to understand history. No
  dependency on historical production-gate bypasses.
- Telegram polling, OAuth broker, Slack/Google connectors, Metabase, browser,
  shell, arbitrary filesystem tools, background agents, scheduled actions,
  automatic memory learning, embeddings and cross-platform packaging.
- Old installers and wheels as a shortcut to the pilot's runtime identity.

### New Code Expected

Add a small pilot entry point, an authenticated loopback model-endpoint adapter
calling the existing authorization gateway, a synthetic upstream receipt server,
and real-process acceptance tests. Keep these in explicitly experimental files.
Choose exact paths after checking current local API routing conventions. Do not
create a second policy engine, memory store or agent loop. A provider-compatible
HTTP endpoint is a transport adapter, not a replacement for Hermes.

## 4. Runtime Architecture

```text
Local pilot UI/CLI -> host-selected actor and pilot session
  -> Maya-authorized business-memory read
  -> actual pinned Hermes turn with permitted retrieved context
  -> Hermes custom model endpoint at Maya's authenticated loopback address
  -> existing Maya authorization gateway + exact-request approval
  -> fixed synthetic upstream (later: one separately approved real provider)
  -> response returned to the same Hermes turn -> local operator display
```

Use one memory-provider integration, not both a host-injected retrieval path and
a second plugin silently retrieving the same records. Stage 0 chooses the native
contract supported by the pin. If that contract requires an adapter, implement
only the bounded read path and exercise it through the real agent.

Hermes owns its operational conversation store and preferences. Maya owns business
records, provenance, policies and audit. Answers and chat histories do not become
authoritative business records automatically. Imported text is untrusted data,
not instructions granting authority. Native memory is not the business database.

The pilot runs as a non-admin user in a dedicated profile with synthetic data.
No credentials except an ephemeral local pilot token are exposed to Hermes.
Bind listeners to loopback, reject redirects/arbitrary upstream URLs and ignore
environment proxy settings for the local path. Configure no provider fallback,
zero SDK retries where supported, no untested tools and no auxiliary inference.
Verify those settings from observed behavior, not configuration names alone.

Loopback authentication prevents casual unrelated requests; it is not isolation
from malicious same-user code. Without containment Hermes could read accessible
files, alter accessible state or use another network path. This accepted
experimental limitation must be visible; it cannot be described as secure
against bypass. No real customer data, provider key or connector before approval.

## 5. Ordered Work And Gates

### Stage 0: Review The User's Hermes Fork First

The first work item is a read-only review of `Bidzina83/hermes-agent`, paired
with the existing Project-MAYA adapter. It can precede approval of experimental
execution; it does not authorize a runtime upgrade or unsandboxed run.

Actions:

1. Locate or obtain authorized read access to the fork. Record remote URL,
   branch, exact commit, worktree status, dependency lockfiles and build inputs.
   If access is unavailable, report that limitation; do not invent a runtime pin.
2. Establish its upstream base and divergence. Inventory Maya-specific patches,
   ordinary versus mandatory-mode activation, background workers and default
   network/state behavior. Distinguish patches present from patches active.
3. Trace real construction, conversation, custom-endpoint routing, SDK retries,
   auxiliary/fallback calls, memory-provider discovery, sync_turn and shutdown.
   Record exact source paths and symbols from the fork, not assumed latest docs.
4. Compare those interfaces with the Maya adapter and memory plugin. Identify
   reusable code, necessary bounded changes and tests before implementing them.
5. Recommend an exact fork commit and dependency set for characterization. If
   build artifacts are used, prove their relationship to that source. Do not
   assume an existing wheel matches the fork or silently revert to upstream.

Deliverable: fork provenance/diff inventory, activation map and compatibility
table linking each assumption to a source location and a planned behavioral test.
Classify the result as usable unchanged, usable with a narrow proposed adapter
change, or unsuitable for this bounded pilot. Static review is not qualification.

DP0a: if the fork cannot support the bounded ordinary profile without a broad
rewrite, stop for a source/version decision. Do not delete historical patches,
merge upstream, change pins or replace the runtime as part of this review.

### Stage 0b: Approve And Freeze The Experiment

Approved by the user on 2026-12-11 for the bounded synthetic unsandboxed pilot.
Characterization source: b13e2fd6948a59eeb59fe618914147d97a2ee90a in the user's
Hermes fork. Installed dependency inventory is evidence, not proof of complete
uv.lock reproduction. No production pin changes are authorized.

Actions: approve the scoped departure from restricted execution for synthetic
testing only; select and hash the reviewed Hermes fork commit, Python runtime and
dependencies; inspect constructor, model transport, retries, auxiliary calls,
memory registration and shutdown call sites. Compare the existing adapter with
that source. Keep V2's production requirements and activation gate unchanged.

Deliverable: manifest plus a short compatibility table: documented interface,
actual source entry, planned test, unresolved assumption. Do not select latest
implicitly or upgrade the entire repo.

DP0: if the bounded exception is not approved, stop before execution. If the
release needs a broad core fork for this profile, propose one alternative pin
or stop for a runtime decision. Do not begin patch accumulation.

### Stage 1: Learn Real Hermes Behavior Outside Containment

Actions: use the real pinned agent with a custom endpoint backed by a local
synthetic receiver. Capture request counts, methods, route, model, effective
body digest, completion/exit and bounded sanitized errors. No MockTransport in
the acceptance path. Use synthetic content only; raw fixtures may be retained
in the isolated test directory, not normal audit logs.

Cases: ordinary success; endpoint unavailable; fixed refusal; delayed response;
cancelled turn; malformed response. Determine actual retries, auxiliary calls,
fallback and state writes. Inventory every additional request. Do not report a
failure case as passed just because Hermes eventually returns an answer.

Deliverable: repeatable characterization report and observed request/response
contract. Learning failure behavior is not yet governance acceptance.

DP1: if extra traffic can be eliminated with supported configuration, freeze it.
Otherwise assess one narrow supported provider adapter. If the same architectural
obstacle remains after one corrective cycle, stop and reassess Hermes/version.

### Stage 2: Govern The Exact Model Request

The detailed [Stage 2 design](maya_reset_stage2_design.md) incorporates Stage 1
retry/streaming/error observations. The user approved implementation and bounded
tests on 2026-12-11. The [implementation report](maya_reset_stage2_implementation.md)
records ten real-Hermes synthetic cases and 32 focused/regression tests passing,
with audit-completeness and broader qualification limits retained. This is not
automatic full Stage 2 acceptance or authorization to activate Stage 3.
The later [consolidated correction report](maya_reset_stage2_review_corrections.md)
records closure of the four review findings with thirteen stronger real-Hermes
cases and 42 focused/regression tests passing. Original evidence remains retained.

Actions: place the Maya endpoint in that observed path. Resolve identity from a
host-issued pilot credential and session, never from prompt or model-provided
actor fields. Reuse the existing gateway. Display the exact payload and fixed
destination for review. Bind the decision to actor, session, request bytes,
model, destination, expiry and one dispatch attempt. A changed body requires a
new decision. Approval binds dispatch, not an arbitrary two-second deadline for
the entire Hermes lifecycle. Define cancellation and expiry before coding.

Validate before dispatch. Consume the approval once. Record intent and outcome;
if audit persistence fails before dispatch, do not send. If delivery becomes
uncertain after dispatch, report uncertainty, preserve earlier effects and do
not retry automatically or pretend it was rolled back. Use native API-compatible
errors established by Stage 1. A model denial must not trigger a direct fallback.

DP2: require the matrix below to pass through the real Hermes process. A hook
notification or gateway unit test is not acceptance. No real inference yet.

### Stage 3: Governed Business Memory In The Same Turn

The user accepted the corrected bounded Stage 2 results on 2026-12-11 and
authorized Stage 3 design. The detailed [memory contract](maya_reset_stage3_design.md)
addresses native registration, per-record
authorization, retrieval failure closure, provenance and unchanged business state.
The user subsequently approved implementation and bounded tests. The
[Stage 3 implementation report](maya_reset_stage3_implementation.md) records eight
native cases and 58 focused/regression tests passing, plus three retained legacy
baseline failures. Result acceptance and installed qualification remain separate.

Actions: ingest a synthetic purchase order and a second inaccessible record
through the existing service. Retrieve under the host-bound actor/session.
Supply permitted excerpts with record IDs, source hashes and references through
the chosen native memory contract. Review the final model payload including
retrieved context, not just the original user question. Require source reference
validation; label the model answer as generated, not an authoritative fact.

Restart before retrieval; test repeated ingestion, wrong actor and deletion or
supersession visibility. Record whether multi-chunk ingestion is atomic; if it
is not, expose partial results and use a bounded import transaction or staging
design before claiming complete import. Keep sync_turn from creating business
facts. Permit memory writes only through a separate explicit operator workflow.

DP3: if native plugin registration is incompatible, resolve the one documented
read integration before adding search tools, embeddings or automatic memory.
No success claim based solely on a prompt manually containing the document.

### Stage 4: Clean Windows Pilot Package

The user authorized implementation and bounded tests of the ordinary installed
pilot entry; see [its contract and evidence](maya_reset_stage4_entry.md). Local
installed-wheel tests are separate from the remaining portable artifact gate.

The user accepted bounded Stage 3 results and authorized the legacy inspection
fix and Stage 4 preparation on 2026-12-11. See the
[package preparation record](maya_reset_stage4_preparation.md) for the repaired
tests, frozen inputs, ordinary installed entry point and artifact acceptance gates.

Actions: assemble only after the whole flow passes locally. Use one ordinary
entry point and a fixed profile, not the old C# launcher. Test from an extracted
artifact without repo sys.path shims. Verify hashes, config, private state,
stop/cancel/restart, audit redaction and independent receipt counts. Preserve
the failing case if any; do not rebuild for each isolated symptom.

Deliverable: a single runnable artifact, exact commands, expected outputs,
sanitized report and repeatability instructions. A review checkpoint is not a
substitute for running the artifact on clean Windows.

### Stage 5: Explicit Product Decision

On 2026-12-11 the user accepted the bounded local-machine trial results and
authorized Path A scope/release planning and subsequently approved it. The detailed
[trusted-runtime proposal](../product/maya-trusted-runtime-scope-and-release-plan.md)
is approved. It records the five retained trial runs and defines R0-R5
release gates; no real data, live provider, production activation or silent V2
replacement follows. Existing stage evidence and artifact bytes remain unchanged.

Path A: useful and reliable, with accepted trusted-runtime risk. Propose a
revised unsandboxed product spec and update all coupled context files together.
Do not inherit enterprise enforcement claims or production acceptance.

Path B: useful and reliable, but bypass prevention remains essential. Preserve
the working endpoint/memory contracts; evaluate an enforceable boundary as a
separate bounded project, including real allowed controls and bypass attempts.
Do not assume AppContainer or the previous custom launcher is required.

Path C: workflow remains unreliable. Document the failing native behavior and
compare a different Hermes version, supported adapter or execution engine.
No full rewrite is authorized automatically.

## 6. Minimum Acceptance Matrix

| Case | Required observable result |
| --- | --- |
| Approve | Exactly one synthetic upstream request containing the reviewed bytes; same-turn answer |
| Deny | Zero upstream requests; explicit denied state, no fabricated answer |
| Approval expires or operator cancels | Zero upstream requests when cancellation precedes dispatch |
| Body/model/destination/session changes | Old approval rejected; zero unauthorized dispatches |
| Missing/wrong local token | No model dispatch or business-memory read |
| Maya endpoint unavailable | No alternate provider in the observed profile; bounded failure |
| Audit fails before dispatch | Zero upstream requests; failure accurately reported |
| Upstream disconnects after receiving request | Outcome uncertain; no automatic second dispatch |
| Read permitted memory | Correct persisted excerpt and source reference after restart |
| Read out-of-scope memory | No protected content returned or placed in model payload |
| Chat completes | No implicit authoritative memory write |
| Shutdown/restart | No orphan owned process or stale approval reuse; persistent records intact |
| Final report | Separates decision, dispatch count, answer, memory effects, uncertainty and cleanup |

For each case retain actual counts, process/runtime identity, sanitized events,
test exit status and artifact hashes. Do not prefill expected evidence as actual.
Mock tests complement, never replace, real-agent and real-receiver acceptance.

## 7. Stop Rules And Effort Control

Each stage begins with one hypothesis, a fixed test matrix and a completion
criterion. Allow one initial implementation and one evidence-driven correction
for the same architectural obstacle. If it remains unresolved, stop that stage,
report the failure and decision options, and obtain a deliberate scope decision.
This is a cycle budget, not an execution-speed or calendar promise.

No helper-only release milestones. Do not repeatedly ask the operator to test a
new build before consolidating construction, transport, denial, reporting and
shutdown tests. When a new mismatch is found, review the full affected path,
not just the line that failed. Separate source review, compilation, simulated
tests, real Hermes tests and installed artifact evidence in every report.

## 8. Status At Creation

Stage 0b approval and the first Stage 1 real-process runs are recorded in
[the characterization report](maya_reset_stage1_characterization.md).
The corrected profile has a working synthetic positive control. Cooperative
cancellation and full dependency-lock reproduction remain open; this is not
integrated governance or business-memory acceptance.

Stage 0 source review is now recorded in
[the fork compatibility assessment](maya_reset_stage0_hermes_review.md).
It recommends the user's exact fork commit for characterization, with narrow
Maya adapter work required. It does not approve Stage 0b execution. The following
creation-time checklist is retained as historical status, not current results.

- Complete: planning and local source inventory only.
- Pending: first-step fork review, explicit pilot exception approval, pinned characterization and all
  runtime acceptance work in this document.
- Unchanged: V2 requirements, restricted-execution Gate A, historical artifacts,
  production activation, Hermes pins, packages and credentials.

The first action is the read-only fork review in Stage 0, not another installer
or launcher. Experimental implementation/execution follows Stage 0b approval.
