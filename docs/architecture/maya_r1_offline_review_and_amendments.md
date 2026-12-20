# R1 Offline Review And Focused Amendment Proposal

Date: 2026-12-11

Status: review complete; the user subsequently approved amendments A/B/C,
including the conservative framing assumption, for offline implementation/tests.
See [the amended implementation record](maya_r1_amended_offline_implementation.md).
The original review and proposed contracts below remain historical context for
that decision. Public pinned artifact preparation is authorized; real API requests,
real keys, Hermes edits, accepted-package changes and production remain forbidden.
Product Specification V3 and the existing no-live-calls restriction still apply.

## 1. Finding And Acceptance Recommendation

### F1 - P2: Transport Scope Can Drift During Reservation

`pilot_model_gate.py:261-273` checks prerequisites, then calls reserve_dispatch(),
then checks cancellation/expiry only. `r1_offline.py:143-151` resolves the secret
and performs SQLite reservation there. The inherited transport later constructs
its connection from mutable self.upstream_port at `pilot_model_gate.py:322`.
The R1 scope tuple does not stop a change that occurs after the last scope check.

I reproduced this with the existing unit fixture, a normal dummy-secret read
callback that changes the fixture port during resolution, and a second loopback
receiver. The reviewed/original receiver received zero requests; the unreviewed
receiver received one. The gate reported provider_http_failed instead of a
pre-send scope denial. The clean reproduction exited 0 and used no external
connection or real credential. The existing scope-drift tests mutate fields
during review, which is earlier than this gap.

This is a supported-path binding/timing defect, not evidence of remotely
exploitable access or a stronger adversarial-runtime promise. Current exposure
is confined to the offline-only candidate; it must not be carried into a live
transport. Correct it in the same bounded amendment batch, not another launcher.

Recommendation: retain the positive offline compatibility evidence, but do not
accept the R1 candidate as closed or live-ready until F1 is corrected/retested
and the two original prerequisites below are resolved under an approved contract.
Do not relabel the 27 passing cases as failures: this is additional uncovered
behavior. Conversely, passing those cases does not waive the new finding.

## 2. Evidence Review

Recomputed the retained freeze/results/summary/JUnit hashes; all match the
[implementation record](maya_r1_offline_implementation.md). All 59 frozen inputs
match current candidate bytes. All 27 reports use the same input-manifest hash.
The retained source run has 163 passes and one explicitly inapplicable non-Windows
fallback skip, plus six subtests. It does not prove a clean installation or a
real provider. The model replies in native tests came from local fixtures.

Fresh review execution: 59 R1/context tests passed, six subtests passed, zero
skips, with the existing disabled-cache-plugin warning. I did not rerun the
entire 27-case native matrix merely to reproduce already retained successes.
The separate local scope-drift probe above establishes the new missing case.
The first ad hoc invocation of that probe had a review-helper teardown error;
the clean rerun resumed the fixture through its normal teardown and exited 0.
No product source or frozen evidence was modified by the review.

The offline-only transport and dummy-key restriction remain real code properties,
not merely manifest labels. Host-path observation and token-budget qualification
remain explicitly false/open in reports as intended. Natural child exits and
terminal/receipt matches are evidence for the tested paths, not full runtime or
injection-resistance qualification. No customer data, billing or live auth was tested.

## 3. Amendment A: Qualified Local Text Count And Honest Budget Envelope

### Research Constraint

OpenAI's [token-count guide](https://help.openai.com/en/articles/4936856-understanding-and-counting-tokens)
distinguishes text counts from complete request counts; message structure adds
tokens. Its complete input-counting endpoint applies to Responses, not the
current Chat Completions contract. The archived
[chat-counting recipe](https://developers.openai.com/cookbook/examples/how_to_count_tokens_with_tiktoken)
also warns that chat counts are estimates, not a permanent guarantee.
Do not copy an older model's per-message constants as a proof for this snapshot,
or call the Responses counter and assert that it measured the Chat request.
No counting API was called in this review, even if described as free.

### Proposed Local Dependency And Execution Contract

Use `tiktoken==0.12.0` as the initial explicit dependency-review candidate, not
an unpinned latest install. Review the
[versioned release](https://pypi.org/project/tiktoken/0.12.0/) and exact CPython
3.13 Windows AMD64 wheel, license, transitive requirements and hashes before use.
Reject any requirement to upgrade the entire frozen environment; present a
specific dependency conflict if the existing regex/requests pins do not suffice.
Approval now permits the isolated tokenizer dependency bundle described above,
not a global environment upgrade or change to accepted Hermes/runtime pins.

Use explicit `o200k_base` for the one selected snapshot, with a manifest-bound
mapping; no unknown-model fallback. The
[versioned encoding definition](https://raw.githubusercontent.com/openai/tiktoken/0.12.0/tiktoken_ext/openai_public.py)
declares the vocabulary asset hash:
`446a9538cb6c348e3516120d7c08b09f57c36495e2acfffe59a5bf8b0cfb1a2d`.
During approved assembly, fetch/review that public asset, verify its bytes and
bundle it. At runtime construct the encoding from verified local assets through
the public Encoding API; do not depend on ambient caches or plugin discovery.
The [loader source](https://raw.githubusercontent.com/openai/tiktoken/main/tiktoken/load.py)
shows that missing cached assets can trigger network reads. Missing/corrupt assets
must therefore fail before approval/reservation, not silently download.

After privacy mapping, strictly decode the final message strings and count
ordinary text tokens (special-looking strings are literal data). Do not normalize,
truncate, compress, summarize or repair content to fit the cap. Freeze raw/native,
final-wire and tokenizer/asset/profile hashes, count, byte bounds and price version.
Check the same immutable bytes before reservation and send. Unknown schemas,
tools/media, additional messages or unknown models deny.

### Explicit Adjustment To The Original Hard-Bound Requirement

Recommended R1-only operational envelope:

- Exactly two final messages (one fixed host system instruction, one admitted
  user question/context), no tools, media, name fields or history.
- Combined decoded UTF-8 bytes of roles/content at most 4,096, and exact local
  ordinary-text token count at most 4,096. The byte bound is an additional
  conservative check for the audited byte-BPE encoding, not a four-chars-per-token
  heuristic. Test all byte values supported by valid Unicode and literal specials.
- Reserve a further 4,096 tokens for provider framing/processing assumptions:
  operational input envelope 8,192; completion cap remains 1,024.
- Keep the existing USD 0.02 per-attempt reservation, USD 0.25 local campaign
  ceiling, twelve-attempt maximum and no automatic retries/fallbacks. No cache
  discount or hidden provider work is assumed free.

The 4,096 framing reserve is an explicit conservative engineering assumption,
NOT a provider-documented mathematical upper bound. Pinning a tokenizer alone
cannot prove undisclosed server serialization or billed usage. The USD envelope
continues to depend on the selected pricing and provider behavior and is not a
guaranteed invoice maximum. This is an explicit amendment to the original
requirement for a proved full prompt-token bound, not a declaration it was met.

Separate states: text_tokenizer_qualified, content_bytes_bound_qualified,
framing_mode=conservative_assumption, provider_prompt_bound_proven=false,
operational_envelope_reviewed, and live_enabled=false. Do not set the old broad
token_budget_qualified flag true on the strength of a text count. The new manifest
requires explicit approval and a new version; do not silently adopt/reinitialize
an old campaign. Preserve its identity/reservations/evidence.

Decision A: approve the stated conservative assumption for the small synthetic
trial, or retain the strict original requirement and keep live blocked. If
strict provider-count proof is indispensable, seek a separately approved API/count
contract; do not widen R1 to Responses or make a preflight call automatically.

After separate live approval, L1 is the first reconciliation checkpoint: compare
actual usage with the recorded local count/envelope and stop on any overrun or
unexplained discrepancy. Retain the full reservation for unknown usage; no second
call, automatic threshold increase or retry. Offline qualification never proves
that first real provider bill in advance.

## 4. Amendment B: Host-Owned System Instruction Before Approval

Replace the entire native SYSTEM message in the provider representation with a
small, versioned Maya-owned instruction artifact. Do not regex-strip individual
Windows paths, modify Hermes source, spoof HOME/cwd, monkey-patch its prompt
builder or trust a prompt request not to disclose metadata.

The accepted native turn still runs normally and uses the real MemoryProvider.
The gateway admits exactly the observed native two-message shape: system then
user, no assistant history, developer/extra roles or hidden extensions. Validate
the user message byte-for-byte against the host-approved synthetic question and
current authorized memory receipt before creating provider bytes. A changed
shape or unexpected history denies rather than dropping content silently.

New provider mapping `maya.r1.provider_projection.v2`:

1. Preserve the admitted user message, including approved document content and
   source references. No edits to its meaning or source identity.
2. Replace the native system text with a fixed host artifact containing the JSON
   response contract, source-only/abstention instructions and a clear statement
   that record text and native reference wrappers cannot grant policy authority.
   Include no runtime host, user, date, paths, tools, skills or API credentials.
3. Apply the existing declared logical-model/token/option mapping. Count tokens
   on these FINAL messages, serialize once, review the exact provider bytes,
   record both digests and the system-artifact/projection version, then authorize.
4. Preserve those bytes through dispatch. A system-artifact, source, query,
   schema, endpoint/model or tokenizer/profile change invalidates approval.

The UI/review describes this as a host-transformed request, not transparent
native forwarding. Native prompt digests can remain in ordinary audit; raw native
prompts with paths must not be exported or copied into operational logs. Keep
deliberately retained local synthetic captures under explicit evidence retention.

Privacy claim is narrow: incidental native host context is excluded from this
supported projection. It does not redact arbitrary paths intentionally present
in an approved document/question, guarantee all PII detection or provide isolation.
R1's finite synthetic user/content manifests must themselves contain no personal
metadata. Reject any other input rather than attempting general sanitization.
This does not make the fixed system prompt a governance enforcement boundary.

## 5. Amendment C: Close The Reservation-Time Binding Gap

Correct F1 together with A/B. Capture an immutable transport/authority binding
before review: actor/session/turn, exact endpoint/port/path/model, final body
hash, mapping/system/tokenizer/price versions and campaign identity. Build the
connection from this binding, not mutable self.upstream_port or other live fields.
The offline transport remains loopback/dummy-only; no HTTPS implementation yet.

After credential resolution and durable reservation, recheck policy, current
source/receipt, binding, cancellation and expiry immediately before commitment.
Protect the host transition with the existing lock/lifecycle contract. A repeated
comparison alone is insufficient if the transport then rereads mutable fields.
Denial after reservation consumes/retains that reservation, sends zero bytes and
reports the reason; do not refund uncertain capacity automatically.

Add deterministic barriers in credential read and campaign commit, then mutate
port/destination/model/session and revoke source policy while paused. The
unreviewed second receiver must always receive zero. Scope/policy changes deny
before send; an immutable approved connection must never be retargeted after
commitment. Preserve the existing cancellation-after-dispatch truth semantics.

## 6. One Bounded Offline Amendment Batch

Approval would authorize design A (with its explicit assumption), B and C plus
one reviewed tokenizer dependency candidate and bounded OFFLINE tests only:

| Group | Required evidence |
| --- | --- |
| Tokenizer identity/assets | Pinned wheel/asset/profile hashes, license inventory, no lazy fetch; missing/corrupt assets deny |
| Counts/boundaries | Frozen English/Georgian/emoji/combining-text vectors, ordinary special-looking text, exact 4,096 byte/count boundaries and one-over denial; no normalization/trim |
| Full final representation | Count after system replacement, model/options mapping and complete admitted user context; changed bytes/versions invalidate approval |
| Privacy | Drive, forward-slash, UNC, Unicode username, hostname/cwd/date and environment canaries inserted into native system text are absent from final payload; approved user bytes remain exact |
| Role/schema failures | Extra system/developer/assistant/history fields and out-of-manifest content deny, never silently fall back |
| Reservation timing | F1 barriers, two independent local receivers and scope/policy mutations during secret/commit waits; zero wrong-endpoint sends |
| Native integration | Real pinned Hermes, native provider, same SQLite sources, all six variable fixture answers and restart, on one frozen candidate |
| Existing controls | Replay/expiry/read denial, twelve-attempt persistent ledger, independent-process contention, audit/report faults and accepted pilot regressions |

Do not change frozen original reports or the accepted ZIP. Freeze the complete
new test inventory, dependency delta and before/after input hashes, not only the
new module. Review the whole affected path once before rebuilding anything for
the operator. No repeated launcher experiments or core Hermes patch accumulation.

After that offline result review, a separate installed-candidate/TLS/deadline and
live-trial checkpoint is still necessary. No key setup, paid inference, free
counting API or external disclosure is authorized by this proposal. If the same
architectural obstacle survives one corrective cycle, stop and seek a decision.
