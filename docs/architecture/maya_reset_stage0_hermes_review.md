# Stage 0: Hermes Fork Compatibility Review

Date: 2026-12-11. Read-only source review; no Hermes imports, installation,
model calls, pilot execution, patch removal or runtime-pin change performed.

## Verdict

**Usable with a narrow proposed Maya-side integration adapter, not unchanged.**
The fork exposes real AIAgent construction, an OpenAI-compatible custom endpoint,
memory-provider lifecycle and close methods. No reviewed source establishes a
Windows incompatibility requiring an engine rewrite. Equally, none of this
qualifies a live Windows workflow. Stage 1 must characterize actual requests,
failure behavior and shutdown before building the product around these seams.

## Provenance

- Local source: `../hermes-agent`, remote origin
  `https://github.com/Bidzina83/hermes-agent.git`; branch `main`.
- Local HEAD and GitHub main agree at
  `b13e2fd6948a59eeb59fe618914147d97a2ee90a`.
- Commit date returned by GitHub: 2026-06-24; declared package version 0.17.0.
- Local worktree was clean at review. Runtime files were not changed.
- Python requirement: >=3.11,<3.14. `pyproject.toml` specifies exact direct
  dependencies including openai 2.24.0 and httpx 0.28.1; `uv.lock` exists.
  Dependency installation, lock consistency, Windows wheel availability and
  installed-artifact provenance were not tested.
- Cached upstream/main is `0a374d167424cdc730ce9761368b62255b551e58`
  dated 2026-10-02. Local graph comparison reports 0 fork-only and 34,531
  upstream-only commits. This comparison is to that cached ref, not current
  upstream. It establishes the selected fork commit as its ancestor, not a
  locally diverged Maya-patched branch.
- GitHub upstream main separately resolved to
  `c13d42cb266d9e967b6ca4982f886bdd6d8935a5`, dated 2026-12-11.
  No current upstream fetch or exact ahead-count calculation was performed.

The user's fork is therefore not current upstream by the evidence available.
Do not upgrade automatically. Recommend b13e2fd as the explicit characterization
candidate because it is the user's actual source, not as an approved production
pin. Historical patched wheels from Project-MAYA must not be equated with it.

GitHub identities were read through the authenticated GitHub connector:
[fork commit](https://github.com/Bidzina83/hermes-agent/commit/b13e2fd6948a59eeb59fe618914147d97a2ee90a)
and [upstream snapshot](https://github.com/NousResearch/hermes-agent/commit/c13d42cb266d9e967b6ca4982f886bdd6d8935a5).

## Compatibility Findings

### 1. Memory Attachment Needs Explicit Construction

Hermes `agent/agent_init.py:1165` sets `_memory_manager = None`. It constructs
the external manager only when memory is enabled and a provider is configured.
Maya `src/project_maya/adapters/hermes.py`, `HermesAIAgentRuntime.attach_memory`,
expects an existing manager with add/get/providers methods. A fresh agent with
no external provider cannot simply receive Maya memory through that path.
`skip_memory=True` also prevents the required manager construction.

Use one deliberate integration: a native provider entry around Maya's existing
memory service, or an explicitly initialized manager in the Maya construction
adapter. Confirm initialization order and prompt-cache timing. Do not attach a
provider after an already-frozen prompt and assume its context will appear.

### 2. Discovery And Tool Schemas Differ Between Maya Adapters

Fork `plugins/memory/__init__.py:309` discovers MemoryProvider subclasses.
MayaHermesMemoryPlugin is a plain class, not that native subclass. Native
registration therefore needs a small entry wrapper; pointing the loader at the
class is not sufficient. Manager.add_provider indexes schema names at the top
level. MayaHermesMemoryPlugin supplies that shape, but HermesMemoryProviderBridge
in `adapters/hermes.py` supplies OpenAI-style nested function schemas. These
are different contracts; do not treat the two adapters as interchangeable.

For the first pilot use provider prefetch with no model-visible memory tools.
The existing plugin also advertises ingestion/rebuild operations; do not expose
them merely to get search working. Preserve explicit operator-controlled writes.

### 3. A Memory Error Does Not Stop Native Inference

Fork `agent/memory_manager.py:453`, prefetch_all, catches provider exceptions
and continues without the failed provider's context. That prevents a denied
record from being returned by that operation, but does not establish that the
business-memory workflow completed correctly. The pilot must distinguish an
empty permitted result from denial/unavailability and prevent a purported
memory-backed success when required retrieval failed.

Propose a host-owned per-turn retrieval outcome tied to the pending request;
Maya's model endpoint must reject the affected turn when required retrieval
did not complete. Do not rely on an exception escaping an optional hook.
This binding is proposed work, not an existing qualified guarantee.

### 4. Retries Exist At More Than One Layer

`agent/agent_init.py:1285` defaults application retries to 3 and clamps the
configured value to at least 1; `agent.api_max_retries: 1` means one application
attempt. Setting it to 0 does not mean zero attempts. The conversation loop
uses that budget at `agent/conversation_loop.py:936`.

The ordinary OpenAI-wire constructor assembles API key/base URL kwargs in
agent_init and reaches `OpenAI(**client_kwargs)` in
`agent/agent_runtime_helpers.py:1425`. Do not assume application retry settings
disable SDK retries. Configure or adapt the SDK max_retries separately and
verify the effective client. The observed source exposes
`AIAgent._create_openai_client` as a narrow construction seam if needed.
Review transport rebuild/recovery too; a single initial-client change is not
proof that rebuilt clients retain the same settings.

Fallback chains are supported and are empty when no valid fallback is supplied
at construction (agent_init:943). Freeze the effective profile and test the
unavailable/denied/malformed-response cases against an independent receiver.

### 5. Close Is Best-Effort, Not A Verified Lifecycle Receipt

`run_agent.py:3186`, close, individually catches cleanup failures. MemoryManager
also has bounded background-drain behavior. Maya stop calling close without
an exception does not prove no workers or clients remain. The synthetic pilot
should have no background sync writes, and its real-process tests should verify
owned-process exit and restart. Do not infer successful cleanup from the method
name or require a custom security launcher just to observe ordinary exit.

## Interface Map

| Need | Actual fork source | Maya reuse | Required evidence |
| --- | --- | --- | --- |
| Construction | run_agent.py AIAgent.__init__, agent/agent_init.py init_agent | adapters/hermes.py normalization | Actual constructor with fixed synthetic profile |
| Effective request | Custom base_url/api_mode constructor arguments, _create_openai_client | Proposed endpoint over existing gateway | Independent receiver observes exact body/count |
| Turn | run_agent.py run_conversation | HermesAIAgentRuntime.run | Same-turn answer, correct denial/error classification |
| Memory | agent/memory_provider.py, agent/memory_manager.py, plugins/memory loader | Existing governed provider and business service | Real registration/prefetch, restart persistence, denial |
| Shutdown | run_agent.py close/shutdown_memory_provider | HermesAIAgentRuntime.stop | Bounded actual process exit, no stale request reuse |

## Patch Activation Assessment

The local ancestry comparison identifies no fork-only commits against cached
upstream. Targeted inspection of run_agent, agent_init, conversation_loop,
memory_provider and plugin registration found no Project-MAYA mandatory-mode
integration. Existing Project-MAYA patch files are separate artifacts and are
not automatically applied by pointing Python at this fork. This is not a
repository-wide proof that every path is free of custom behavior. No old patch
was removed or enabled. Treat this candidate as an ordinary Hermes baseline;
do not claim it contains historical mandatory-mode enforcement.

## Recommended Next Gate

Approve Stage 0b's bounded synthetic unsandboxed experiment, including the
characterization commit above and proposed narrow adapter responsibilities.
Before execution generate source/dependency hashes and confirm an isolated
profile cannot load user plugins, secrets or production provider config. Reuse
the native model endpoint interface; no AppContainer, C# launcher or private
pipe framing is required for this experiment.

Stage 1 must measure success, fixed refusal, unavailability, delayed response,
cancellation and malformed response before later acceptance. Memory attachment,
SDK retry control and retrieval-failure binding are explicit preconditions of
the integrated pilot, not reasons to begin a broad Hermes fork rewrite.

Static assessment is complete for the reviewed interfaces. Runtime compatibility,
lock reproducibility, Windows package installation, API error handling and
whole-product protection remain unverified. Production activation stays blocked.
