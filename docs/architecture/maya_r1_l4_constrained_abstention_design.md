# R1 L4: Constrained Abstention Design

**2026-12-15 | Offline design for review.** Keep natural, generated answers
for supported findings. Use local wording for verified abstentions and
operational notices. This is a new response contract, not a change to either
spent L4 trial. Candidate 1 and Candidate 2 remain reconciled failures under
their original rule. No third live attempt is proposed or authorized here.

## Scope And Contract

This design covers only the synthetic question “What is Acme cancellation
fee?” and the previously admitted Acme PO1042 record. Acme explicitly states
that cancellation fees are not specified. Do not infer document-wide absence
from a missing keyword, limited retrieval, or an empty search result.

The proposed provider content is one JSON object, with exactly two fields:

```json
{
  "outcome": "not_specified",
  "source_ids": [
    "business:6a6b5dd21200129f37bfef4cdb212be352fde39bb75f99d576d15c8d485f2d74:0"
  ]
}
```

Require the exact outcome string and a singleton list containing the admitted
ID. No free-text answer, amount, Markdown wrapper, extra fields, duplicate keys,
or alternate outcome. Use the existing transport envelope and a fixed host-owned
instruction for this profile, without assuming provider-side schema enforcement.
Changing the instruction changes the provider bytes. Freeze the new canonical
body and digest offline before testing; never reuse the old digest or approval.
Keep the question, source, dated model and endpoint unchanged. No fallback,
retry, tool, streaming, auxiliary inference, or second provider request.

### Profile Binding

Select a single versioned L4 constrained-abstention profile in the host when
constructing the turn. Pin its host instruction bytes and digest, content
schema version, local source proof, renderer version, and canonical body
length and digest in the reviewed offline fixture contract. Carry the profile
identity and instruction digest into scope validation and audit, and bind
approval to the actual projected bytes, model and destination. Recheck the
selected profile and binding through the existing commitment and pre-send
checks; an altered instruction, body or profile fails closed. Neither Hermes,
a retrieved record, nor a provider response can select or change the profile.

Use a narrow host-selected instruction variant in the existing projection,
before token accounting and review, rather than replacing the shared pinned
instruction. Separate shared envelope and usage validation from profile-specific
content validation: the default uses the existing generated-answer schema;
only this profile uses the two-field outcome schema. Do not bypass shared
envelope validation or translate the provider object into the default schema
before checking it. The ordinary Acme payment path must retain its existing
profile, instruction digest, wire bytes and generated-answer behavior.

## Local Response Path

1. **Retrieve and approve.** The existing governance gateway admits and binds
   only the exact Acme record, its provenance, and the approved provider bytes
   to the current turn. Denial, expiry, stale approval or unverified context
   prevents sending.
2. **Validate the provider result.** In the Maya model gateway, reuse the
   existing provider envelope, redaction and usage checks. Select the scoped
   content validator only for this profile; the normal generated-answer
   validator stays unchanged. Treat the outcome and citation as untrusted
   data, not authorization or proof.
3. **Prove the abstention locally.** Require the current authorized record to
   match the pinned Acme singleton, provenance, and the explicit “Cancellation
   fees are not specified.” assertion in the reviewed fixture bytes. Recheck
   this proof before release. A changed or missing source, or a provider result
   unsupported by that exact source, cannot authorize the abstention. This
   fixture check is not a general method for determining absence in customer
   documents.
4. **Render and deliver.** A narrow formatter in the gateway's local response
   path maps the proven outcome to “Acme PO1042 does not specify a cancellation
   fee.” It emits the existing answer object with that text,
   `abstained: true`, and the citation from Maya's verified record. Put that
   object into the existing chat-completion delivery shape for Hermes; do not
   forward the raw provider content or ask Hermes to rephrase it. Preserve
   the native completion check against the exact locally rendered answer.
   Keep the wire response and local rendering distinct in evidence: retain
   bounded outcome, usage and separate digests, not raw provider text or
   prompts. The existing delivery and terminal-audit boundaries still apply.

### Gateway Handoff

Today the TLS dispatcher returns validated upstream bytes, and the local
handler sends those same bytes to Hermes. A validator-only change cannot
implement this design. Add a profile-scoped preparation step after a
validated dispatch returns and before the existing local delivery write.
Construct a minimal Chat Completions response from host-controlled envelope
fields and the local answer object, not by forwarding or merging the raw
provider body. The default path remains a byte-for-byte pass-through.

Bind the prepared local bytes and their digest to the current turn and the
source proof. Under the existing delivery lock, after the prepared-delivery
audit and immediately before commitment, recheck the proof and cancellation.
A failed check records no committed delivery and sends no success bytes to
Hermes. Preserve the known upstream attempt and validated usage even if
the local handoff fails. Keep the upstream response digest separate from
the digest of the bytes actually committed to Hermes. On success, verify
Hermes's final content against the exact locally rendered answer, not the
provider code.

The pinned source already proves the fact for this fixture. The provider's
role here is to return a valid signal for the governed round trip. It is
not needed to establish the fact locally, and the experiment does not test
whether a model can identify missing terms in arbitrary documents. A valid
source alone must not manufacture success when the provider signal is absent
or invalid.

If Maya cannot establish the proof, deliver no source-backed answer. The
operator report may show “Maya couldn't verify the cancellation fee from the
available sources” as a local status, not as a model answer, not as proof of
absence, and not as a successful turn. Do not substitute that status for the
failed response inside Hermes. An uncertain or failed outcome never authorizes
another send.

## Offline Acceptance

Use the pinned Hermes installation, guarded TLS loopback, dummy credentials,
read-only fixture copies and disposable campaigns. Exercise one real native
turn for each behavioral boundary; schema variations can also be covered by
focused validator tests. Preserve both spent L4 campaigns and all earlier
archives, claims, ledgers and audits.

| Case | Required result |
| --- | --- |
| Valid code and exact Acme proof | One fresh approval and matching loopback send; one local rendering delivered; exact citation; Hermes returns the local answer unchanged. |
| Same Acme source, missing or malformed provider signal | Paired with the valid case: unchanged local proof does not turn an invalid or missing signal into a successful turn. No local answer or successful Hermes response. |
| Handoff bytes and last-moment proof loss | Capture the successful localhost body and verify it contains only the rendered answer, not the upstream content. In separate probes, invalidate proof or cancel after a valid result and before delivery commitment; preserve the send and record no delivery. |
| Code with wrong, missing or mixed citations | No answer or sources delivered; attempt and fixed rejection reason retained. |
| Fee, zero, waiver, free-text paraphrase, extra field, unknown code or malformed object | Reject before delivery; no rewrite, no retry, no rejected text in logs. |
| Missing, denied, changed or unsupported source | No send if found before dispatch; no delivery if proof is lost afterward. Never claim the fee is unspecified. |
| Denial, expiry, stale approval, changed wire | Zero HTTP sends; include expiry after connection setup; preserve any already committed reservation. |
| Report or terminal audit write failure | Preserve known effects in available evidence; mark unresolved audit honestly. Keep validated token counts and bounded diagnostics where available. |
| Profile isolation and ordinary answer regression | Wrong or changed profile/instruction fails before send. Existing Acme payment path retains its original instruction and exact wire digest, accepts its generated answer and citation, and gets the original provider bytes at the local handoff. |

Join the approved payload digest, loopback receipt, reservation, terminal
outcome and delivery evidence. Verify normal exit, closed listeners, dummy
credential cleanup and unchanged memory and spent-state hashes.

## Decision Gate

Review this design before separately authorizing implementation and offline
execution. A pass would prove the constrained transport and local response
path, not a live provider's behavior or general document reasoning. The two
old results and the reconciled baseline of five requests, 2,034 dashboard
tokens, and USD 0.10 in local reservations stand. Do not advance to L5,
build, set up a key, activate, or send another live request on this design
approval. Any later live scope decision must explicitly address the prior
stop rule and the new wire contract.

## Offline Implementation Evidence

The authorized rehearsal used a disposable copy of the pinned Hermes
installation with the scoped gateway changes. The constrained profile pinned
a 1,279-byte canonical body, SHA-256
`104d89ae9d2d918ce94feab553f29390c28785f596bf5d9ddcbb9340cce540b0`,
and instruction SHA-256
`61be60e17c194a9ff7983dd980d0446033bf0cb032ee2ae906fed911d26a1dd8`.

All 15 native loopback cases and six focused schema rejections passed.
The valid signal delivered the local Acme abstention unchanged through
Hermes. Malformed, missing and incorrectly cited signals did not deliver.
Losing source proof or cancelling at delivery preserved the send but blocked
the answer. Denial, stale approval, profile change, missing or denied source,
and expiry after TLS connected produced zero HTTP attempts. The ordinary
payment case retained its pinned request and passed the original provider
bytes through. The report and terminal-audit fault cases retained the known
effects; the latter marked audit unresolved. The loopback receiver logged a
connection reset in the no-send expiry probe when the connection closed.

The shared regression suite passed 170 tests. See
`.codex-build/r1-l4-constrained-offline/verification.json` and
`preservation.json`. Both spent L4 campaigns and retained artifacts were
unchanged. No release package, activation, real key or provider API call.
These results are for offline evidence review, not permission to advance
to L5 or reopen the live trial.

## Focused Offline Correction

The report retains the validated upstream response digest and the separately
committed localhost response digest. A bounded handoff record also retains
response-observed status and validated token counts in the console fallback
if the report cannot be written. A terminal-audit failure does not erase the
handoff record from the saved report. No raw response, prompt, or credential
was added to the diagnostics.

The corrected rehearsal passed all 17 native cases and six focused schema
rejections. It blocked altered prepared bytes after approval without changing
the profile. It also blocked a readable, governed Acme fixture that omitted
the cancellation-fee assertion before review. Both cases recorded zero
HTTP attempts and zero receiver receipts. The fault cases verified the
handoff record, and the ordinary payment regression remained unchanged.
The same constrained wire digest and response contract were used.

Evidence is in `.codex-build/r1-l4-constrained-correction/verification.json`
and `preservation.json`. The focused regression run passed 34 tests and six
subtests. Prior results and spent campaigns were preserved. No release build,
key setup, activation, or provider API calls. Review the corrected evidence
before any scope or release decision.
