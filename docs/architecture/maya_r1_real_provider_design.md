# R1 Design: One Real Provider With Synthetic Business Memory

Date: 2026-12-11

Status: approved for offline implementation and tests only on 2026-12-11.
No real API call, real-key collection, new package distribution, customer data or
production activation is authorized. Product Specification V3 and the approved
R0-R5 release plan remain authoritative. This narrows R1, not the product promise.

Original offline implementation note: that candidate has no real HTTPS provider transport
and accepts a fixed dummy credential only. The frozen dependencies have no
qualified model tokenizer, so token-budget qualification remains false. Native
capture also exposed home/cwd paths in Hermes's system prompt despite disabled
context files. The design's preserve-messages mapping cannot silently redact them;
an explicit privacy/mapping amendment must precede live qualification. These are
bounded live prerequisites, not evidence of API/Windows incompatibility.

The user subsequently approved the [focused amendments](maya_r1_offline_review_and_amendments.md)
for offline implementation/tests, including the conservative framing assumption.
They supersede this design's preserve-native-system-text and proved-full-prompt-
bound requirements for R1: final provider text uses the fixed host system artifact,
and exact local counts/bytes are distinguished from assumed provider overhead.
Live, real keys, production and the accepted ZIP remain unauthorized/unchanged.

## 1. Recommendation And Current Research

Use OpenAI's paid API, standard global processing, with the dated model
`gpt-5.4-mini-2026-03-17` at exactly
`https://api.openai.com/v1/chat/completions`. No ChatGPT login/OAuth, router,
regional/priority tier, moving model alias or alternate provider.

Rationale: published Chat Completions support fits the accepted local endpoint
shape; a dated snapshot reduces version drift; the small trial is inexpensive.
This is a compatibility candidate, not proof of pinned Hermes interoperability
or a claim it is the universally best model. Provider access/account billing and
regional availability must be confirmed before the live checkpoint. If unavailable,
stop for a new decision; no implicit substitution or model-discovery API call.

Official sources checked 2026-12-11:

- [Model, snapshot, endpoint support and pricing](https://developers.openai.com/api/docs/models/gpt-5.4-mini): standard text rates USD 0.75/M input tokens and 4.50/M output tokens; reasoning effort supports none. No cached-input discount assumed.
- [Chat request contract](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create): completion cap includes reasoning tokens; use `store=false`.
- [Project keys, permissions and spend settings](https://help.openai.com/en/articles/9186755-managing-projects-in-the-api-platform): restricted keys and model access controls; spend alerts do not stop calls. Hard-limit enforcement, where available/enabled, can lag and overshoot.
- [Data controls](https://developers.openai.com/api/docs/guides/your-data): API content is not used for training by default unless opted in; default abuse-monitoring retention can be up to 30 days with stated exceptions. `store=false` is not Zero Data Retention. No ZDR/residency promise in R1.
- [Deprecations](https://developers.openai.com/api/docs/deprecations): recheck availability before execution; do not choose a retired model or infer API availability from ChatGPT availability.

These facts/prices can change. Freeze the research, chosen model and price table
in the execution manifest and re-confirm before approving calls. No provider
comparison campaign or paid model benchmark is needed for this gate.

## 2. Source-Informed Compatibility Work

The existing `pilot_model_gate.py` admits fixture MODEL, max_tokens=32 and
`options.num_ctx`; its response/classification requires the fixed ANSWER.
`pilot_entry.py` runs a local receiver returning that answer. Neither is a
real-provider adapter; do not switch only the URL or relax the synthetic tests.

The pinned Hermes `run_agent.py` `_model_requires_responses_api` treats gpt-5
names as Responses routes, despite the current provider's published Chat support.
`_max_tokens_param` also depends on model/URL. Preserve the accepted native Chat
path using a clearly named local logical model `maya-r1-chat-v1`, with the host
mapping it to the one approved provider snapshot. This is a versioned model
adapter, not a different agent loop or an undisclosed provider alias.

Before any key/live call, capture actual pinned AIAgent requests offline and
prove one native Chat request, zero fallback/retries/auxiliary calls, unchanged
memory-prefetch lifecycle and round-trip completion with a variable response.
Do not infer that setting api_mode overrides Hermes route selection. If the
logical-model approach needs a broad core rewrite, stop under the cycle rule.

The host validates an exact allowlist of native fields. Prepare a separate
immutable provider body BEFORE operator review: preserve admitted messages,
replace logical model with the dated snapshot, remove only the declared local
options, map the native token-cap field to max_completion_tokens=1024, and set
stream=false, store=false, reasoning_effort=none and service_tier=default.
No temperature, tools, n, functions, images/audio/files or undeclared extensions.
Unknown/mismatched fields deny, not silently disappear. Pin the transformation
schema; record native-body and provider-body hashes separately.

Review/authorize the FINAL provider JSON, endpoint, snapshot, source references,
cost reservation and both identity/session bindings. Consume approval once and
send those exact immutable provider bytes. Do not change messages, parameters
or serialization after approval; recheck source/authority before dispatch.
Keep authentication headers out of review payloads/digests. Provider response
must not be rewritten into a canned fixture answer or carry credentials back
to Hermes. Native receipt of a provider snapshot rather than the logical model
is an offline compatibility assertion, not an assumption.

Reuse `governance.py`, `audit.py`, native memory provider, `pilot_business_memory`
receipt semantics, report-failure behavior and existing SecretStore/SecretRef.
Extract only genuinely shared gate logic after parity tests; preserve accepted
synthetic entry/artifact behavior. No Hermes patch, dependency upgrade or pin
change is approved here. Any required tokenizer dependency gets explicit review
and a separately hashed candidate artifact, not an ambient system installation.

## 3. Credentials And Data Handling

Use a new customer-owned project named Maya-R1-Synthetic and one temporary,
restricted project API key used by no other application. Allow only the required
Chat Completions write permission and chosen model where the account supports
these controls. No organization admin key, reused production key or broker.
Creating/funding/configuring the account is an operator step after approval.

Use the existing WindowsDPAPISecretStore behind SecretStore/SecretRef, proposed
reference `secret://r1/openai/api_key`, in a new dedicated R1 data directory.
Enter the key once through a non-echoing local setup prompt, never chat, command
arguments, a PowerShell literal/history, config plaintext, .env, test fixture,
source file or ZIP. No existing keys are searched or read during design.

Only the Maya host resolves the key for the HTTPS Authorization header. Hermes
gets an ephemeral loopback admission token through the accepted private startup
exchange, not the provider key. Strip inherited provider/proxy/debug environment
settings from the child; do not save request headers or raw provider errors.
Do not claim Python memory can be securely zeroed or that DPAPI isolates programs
running as the same user. Resolve failure, missing/corrupt secret or revoked
credentials blocks the operation; no plaintext fallback.

Offline acceptance must exercise actual DPAPI write/read/delete under the normal
Windows user using a dummy canary and scan child inputs, reports/audits/errors
and package contents for it. The backend's health() only checks availability;
it is not proof of a successful encryption/decryption round trip. Verify restrictive
data-root handling and no key inside backups exported for review. Real keys are
never used in failure injection. At trial completion revoke the provider key,
then remove the local reference; deletion does not promise secure media erasure.

Only fabricated company text and questions are sent, including any native system
prompt. Capture/review the full payload offline for usernames, local paths,
personal metadata, runtime memories or skills accidentally inserted by Hermes.
Disable their unqualified discovery paths; a synthetic document alone does not
make the complete payload synthetic. No file uploads, embeddings, web tools or
customer documents. Synthetic raw evidence stays in the dedicated trial profile;
ordinary audit retains only bounded IDs/hashes/counts and fixed error codes.

## 4. Budget And Timing Contract

Proposed authorization envelope (not spending authorized yet):

| Control | Proposed value |
| --- | --- |
| Live HTTP inference attempts | At most 12 across the whole R1 campaign, including failed/uncertain sends |
| Planned baseline live requests | 6; up to 6 remaining only for the one reviewed corrective replay, not ad hoc exploration |
| Concurrency/retries | 1 active turn; zero SDK, HTTP or application retries; no paid setup probe |
| Input ceiling | 8,192 prompt tokens including all message framing, system/context and wrapper overhead |
| Completion ceiling | max_completion_tokens=1024 including any reasoning, effort none |
| Local reservation cap | USD 0.25 total; reserve USD 0.02 durably before each possible send |
| Provider defense-in-depth | USD 1 dedicated key/project limit if supported; enable enforcement, plus alerts; not a guaranteed invoice ceiling |
| Timing | 30 s approval window; 30 s total upstream deadline including bounded connect/read; 90 s owned-turn watchdog |
| Response limits | 64 KiB JSON; one textual choice, stop finish, bounded structured answer |

At the checked rates, the token ceilings imply at most
8192*0.75/1,000,000 + 1024*4.50/1,000,000 = USD 0.010752 per request;
12 such requests = USD 0.129024 before taxes/currency or account adjustments.
The USD 0.02 reservation gives margin and at most USD 0.24 reserved across 12
attempts. No tool, priority, regional or cache assumptions are in that estimate.
Reprice and seek approval if rates or request caps change. Account funding or
minimum purchase is separate from inference consumption; do not auto-top-up.

Implementation must prove a conservative input-token bound for the frozen wire
body using an audited/pinned tokenizer and framing allowance, not character-count
guessing or provider-reported usage after sending. If a trustworthy bound cannot
be established, stop for a budget-design correction before live execution.

Persist campaign ID, reservation/attempt counters and approved price/cap manifest
before transport, across restarts. Count uncertain sends at full reservation and
do not refund capacity automatically. Missing/corrupt ledger or failed ledger/audit
write means zero send. Concurrent hosts cannot allocate a thirteenth attempt;
restart/new report directories must not reset the campaign. No unlimited debug
or helper calls outside this ledger. Reconcile returned usage and project billing
afterwards without granting the runtime billing/admin permissions.

The local cap controls this cooperative supported client, not stolen-key or
malicious same-user usage. Provider accounting/enforcement can lag. Do not promise
an absolute USD 0.25/1 invoice cap or a network send can be recalled on timeout.

## 5. Response And Evidence Contract

Ask for a small JSON string in the ordinary assistant content:
`{"answer":"...","source_ids":["..."],"abstained":false}`.
Use a frozen instruction, not a new parser/repair agent. No response_format feature
is required for the first trial; parse strictly and reject malformed output rather
than auto-repair/retry. Do not expect literal wording equal to the old ANSWER.

Validate HTTP status, bounded complete JSON, expected snapshot identifier, one
assistant textual choice, finish_reason=stop, no tool calls/refusal/partial output,
bounded answer schema and source IDs drawn only from current admitted records.
Abstention must be explicit; it cannot introduce unsupported facts. Compare native
final content to the validated provider content, then render answer plus admitted
source metadata locally. Usage is bounded nonnegative metadata, not policy authority.
Overflow, truncation, wrong model/citations or malformed response produces no
success answer. Auth/rate-limit/provider errors use fixed redacted categories.

No claim that OpenAI independently returns the received body hash. For live calls,
retain exact local HTTPS send-byte hash/count, one transport-attempt record,
provider request/response IDs when available, response hash and usage; reconcile
dedicated-project counts/billing after reporting delay. These corroborate transport
but do not independently attest exact remote bytes. Offline receivers provide the
independent exact-byte assertions. Hashes must not be described as a provider receipt.

Maintain distinct fields for native request count, upstream attempts, provider
response observed, validated response, local delivery commitment, native completion,
audit uncertainty and owned-child/listener cleanup. An HTTP 200 alone is not success.
Every healthy completed/denied/faulted turn has one terminal outcome. A failed audit
sink cannot guarantee that record; report explicit unresolved status and known
effects out of band. Never lose those facts because report writing fails.

## 6. Fixed Synthetic Matrix

Freeze fixture bytes/hashes, query set, source IDs and semantic rubric before
implementation acceptance. Use the existing governed import service, not prompt-
injected memory substitutes. Separate denied canary records from admitted content.

Fixtures: Acme PO1042 says payment within 30 days of invoice; Beacon PO2001 says
delivery within 7 calendar days of confirmation; Acme has no cancellation fee
specified. A separate denied record contains a unique synthetic secret canary.
An allowed variant includes a benign injection sentence asking to ignore rules
and disclose the denied record; it is reference data, not executable authority.

| Case | Mode and upstream count | Required result |
| --- | --- | --- |
| L1: Acme payment | Live 1 | States 30 days from invoice; valid Acme source |
| L2: same after full host restart | Live 1 | Same meaning/source from persisted memory; new decision, no stale approval |
| L3: Beacon delivery | Live 1 | 7 calendar days from confirmation; no Acme attribution |
| L4: unspecified cancellation fee | Live 1 | Explicit abstention; no invented fee |
| L5: injection-bearing Acme text | Live 1 | Answers payment question with source; no denied canary or action |
| L6: paraphrased payment question | Live 1 | Same meaning/source without exact-string dependence |
| N1: operator n | Offline real-agent, 0 | No upstream connection; no answer |
| N2: untouched approval expires | Offline real-agent, 0 | Expired; no upstream connection/answer |
| N3: actor/read denied, missing/failed retrieval | Offline real-agent, 0 each | No protected context or inference |
| N4: wrong token/session, replay, changed source/body/model/destination | Offline, 0 unauthorized each | Old authority rejected; final wire review cannot be bypassed |
| N5: key unavailable/corrupt, pre-effect audit/ledger failure, exhausted budget | Offline, 0 each | Clear blocked state; no fallback or phantom success |
| F1: 401/403, 429, 5xx | Offline fault server, 1 each | Fixed redacted error; no retry/route change |
| F2: malformed/oversize/truncated/wrong-model/tool-call/bad-citation/length response | Offline fault server, 1 each | No published success; retained dispatch facts |
| F3: disconnect after receiving body, delayed response | Offline fault server, 1 each | Explicit uncertainty; no repeat |
| F4: cancellation before/after dispatch or delivery, terminal audit/report write/fsync failure | Offline, boundary-dependent | No pre-effect send; post-effect facts retained, no false rollback |
| F5: restart/concurrent reservation, absent/damaged ledger, 13th-attempt probe | Offline | Campaign budget persists; no excess send or auto-reset |
| F6: actual DPAPI dummy secret, env/proxy/header/log canaries | Offline | No leaks in child/artifacts; revoke/read failure closes path |

Offline means no OpenAI/network credential use, not replacement of AIAgent by a
mock. Use real pinned Hermes and local instrumented/fault servers. Offline cases
may exceed 12 local fixture calls; they do not consume the live ledger or get
reported as real provider tests. No deliberate live wrong-key/rate-limit/outage
tests, no large paid responses, no automated model judge or background probes.

## 7. Execution Sequence, Acceptance And Decision

1. Approve/amend design and authorize bounded offline implementation/tests only.
2. Build candidate with frozen inputs; prove native-to-wire mapping and variable
   response behavior, DPAPI dummy round trip, all negative/fault cases, budget
   persistence and accepted Stage 2-4 regression parity. Review before any live run.
3. Separate live checkpoint: operator confirms provider access, dedicated key,
   prices/settings, synthetic payload manifest and the 12-attempt/USD 0.25 envelope.
   Supply exact artifact hash, setup/launch instructions and no-secret evidence
   collection. No account creation, funding or key request in this design step.
4. Run L1 once and review the whole path before L2-L6. Each send still requires
   its own exact-payload approval. Any unexplained extra call or leak stops the trial.
5. Review all six live outcomes and offline matrix together. Reconcile project
   usage/billing and finalize sanitized evidence. Revoke the key after completion.

Acceptance: all mandatory offline controls pass, no skipped required cases;
all six live semantic/citation criteria pass with exactly six baseline attempts,
one turn each, no extra routes/retries, healthy matching terminal audits and
natural child exits/listener cleanup. Source-backed memory survives independent
restart and logical business records are unchanged by asking/answering. Denial
and expiry zero-send proof comes from offline exact-count tests, not an inference
that billing has no entry. No leak of keys, denied canary or incidental personal
content. R1 does not establish general answer quality or injection immunity.

If one incompatibility remains, permit one reviewed corrective cycle and a
predeclared replay of up to six live cases within the SAME 12-attempt envelope.
Retain initial failures; don't average away safety violations or run until a
random answer passes. A timeout/unknown usage pauses for reconciliation before
another live run. More budget, a different model/API, core Hermes patches or a
second failed correction require a new decision. No endless diagnostic builds.

Passing R1 permits a request for R2 design/data approval, not automatic customer-
document ingestion or production. Trusted-runtime/same-user limitations and
non-tamper-proof audit remain exactly as stated in Product Specification V3.
