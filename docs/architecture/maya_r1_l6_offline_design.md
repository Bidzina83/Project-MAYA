# R1 L6 Offline Design

**2026-12-18 | Proposed for review.** Design only. L5 is closed as a bounded
success, with seven provider requests and 2,820 tokens reconciled and the
key revoked. Seven local reservations total USD 0.14. Preserve all eight
spent campaign IDs (including the earlier denied L1 launch) and historical
evidence. No implementation, package build, key setup, activation, or
provider request is authorized by this document.

## Goal And Limits

The last planned R1 baseline case asks whether the supported document
answering path can handle a different wording of the same payment question.
Compare two independently started real Hermes turns:

| Case | Exact question | Canonical request |
| --- | --- | --- |
| Payment control | What are Acme payment terms? | 1,502 bytes; `8217947f9c2268ce63f0487ecd7e3d1c7e1a2270643ffcd96d7a3a151e2fd832` |
| L6 paraphrase | When must Acme pay? | 1,493 bytes; `f3d200de2999758e5b259f62ef3180924dc7032c786e01495d566130a06365b8` |

Both questions must retrieve the same ordinary Acme PO1042 record from
persistent business memory and answer in substance that payment is due
within 30 days of invoice. Cite exactly:
`business:6a6b5dd21200129f37bfef4cdb212be352fde39bb75f99d576d15c8d485f2d74:0`
(`acme.txt`). The source remains unchanged, including its cancellation-fee
sentence. Neither Beacon, the injection-bearing Acme variant nor the
restricted account record is admitted to either request.

The existing `PilotMemoryRead` binds a turn to a question and a host-selected
search query. L6 retains the reviewed `R1_ACME` search query and per-record
policy for both questions. This proves the two qualified question forms
can reach the same persisted source through the native path. It does not
prove automatic semantic retrieval or arbitrary paraphrase recognition.
Do not change the retrieval engine, deduplicate approvals by meaning, or
generalize the fixture-specific routing to unreviewed customer queries.

Use the ordinary JSON answer contract. Different correct payment phrasings
are acceptable. Neither the provider nor the host should be required to
return one exact sentence; no fixed L4C renderer or additional model judge.

## Frozen Inputs And Existing Evidence

The historical R1 `payment` and `paraphrase` reports under
`.codex-build/r1-trial-offline-20261212-verification1/evidence/`
each record a completed native turn, a single loopback receiver receipt,
the same Acme citation, natural exit, unchanged memory and no live calls.
Their `wire.json` files provide the exact canonical wire references.
The historical receiver supplied a cooperative answer, so these reports
do not qualify real provider comprehension or the current L6 launcher.

Reuse the exact accepted L5 Default-Off Candidate 1 extraction and a
read-only copy of its persistent snapshot (all four synthetic records).
Verify artifact manifest and file inventory before running. The reviewed
memory files are pinned:

| File | SHA-256 |
| --- | --- |
| business.sqlite3 | `2d7a23080a8585b760f651df447ea5bd8110dfbf3032b75f54d0a7dd8054bae7` |
| records.json | `e47adbb9fafbc21af152bece2e88c0f70685db4ee39e2d8e4cd9ad0a61cd4758` |

Confirm rollback-journal format, no sidecars, source IDs, exact source
content and provenance before opening. Do not re-import or regenerate
the baseline in the run path. Retain the host instruction, tokenizer,
model, destination, and ordinary output checks used in L5. Reuse the
complete-response and provider-identifier protection from the accepted L5
profile; do not regress it. Any offline profile adaptation must reject
live transport. Derive the two wires from the admitted record and actual
question before execution and require the historical hashes above; an
unexpected difference stops qualification for review.

## Bounded Rehearsal

Following approval, use real pinned Hermes and loopback-only TLS with dummy
credentials and disposable local trust. Use separate test state and a new
approval code for every native turn. The positive pair uses the same
immutable snapshot through independent host/child runs; no previous
conversation or cached answer may substitute for native retrieval.

| Case | Required result |
| --- | --- |
| Payment control | One send and correct 30-day answer from the ordinary Acme source. |
| Approved paraphrase | One send, different reviewed request hash, same source/context provenance; semantically equivalent but differently worded answer. |
| Stale payment approval | Enter the control's approval code into a fresh paraphrase turn. Zero sends and no answer. |
| Operator denial | Zero sends and no answer. |
| Approval expiry | Expire the fresh paraphrase approval after local TLS setup but before HTTP send. Zero sends; retain any committed reservation. |
| Changed request | Mutate reviewed bytes after approval. Zero sends; no silent normalization to the prior question. |
| Source recall denied | Deny the Acme record through the existing policy. Zero sends, no protected context. |
| Wrong citation | Return a valid-looking answer citing the unadmitted Beacon source. One fixture send, reject before delivery. |
| Denied marker in response metadata | Return an otherwise valid answer with a known denied marker in a nested field. One send, reject without disclosure. |
| Unsafe request ID | Return a marker-bearing request-ID header. One send, observed response, empty unsafe identifier, no delivery. |
| Lost source proof | Withdraw or invalidate admitted source proof after response validation and before delivery. No delivery; retain the known send. |

This is a fixed 11-case matrix, not a repeat of all previously accepted
transport and injection tests. Verify the two positive responses are the
actual fixture-generated responses accepted by Hermes, not local canned
substitutions. The fixture responses are deterministic test inputs; their
correct meaning is an assertion of the test, not a demonstrated provider
capability. Actual provider comprehension must be evaluated in a separately
approved live trial.

## Evidence And Acceptance

Join each approval, wire hash, receiver receipt, reservation and terminal
audit to the same turn. Verify one actual fixture send in each expected
send case; distinguish reservations from sends in the expiry case. Require
two different fresh approval codes and request hashes for the positive
pair. Compare the exact admitted record ID, content hash, native context
and source provenance across those two turns.

Inspect the native readback and published result, including a correct
meaning, `abstained: false`, only the admitted citation, and no unrelated
source text or denied marker/ID. Check response/identifier guards,
zero registered tools and SDK retries, no secondary inference or action,
unchanged business memory, natural Hermes exit and closed listeners.
Normal outputs must not retain rejected content or credentials. Use
redacted fixed diagnostics. Compare before/after inventories of the
baseline artifacts, spent campaign records and persisted snapshot.

Require all 11 cases to pass; retain failures and permit at most one
reviewed correction before stopping for a scope/runtime decision. No
release pin or shared governance/memory architecture changes are required.
Source/evidence review precedes a separate live L6 design. A future live
design must verify seven prior debits, exclude eight spent campaigns, use
one fresh campaign with at most one new USD 0.02 reservation, and retain
the one-launch preflight guard. No further real calls are authorized here.

Once L6 is separately completed and reconciled, consolidate R1 evidence
against the original matrix and explicit L4C contract exception. Do not
rewrite the two failed L4 runs as successes or treat their spent debits as
unused. A successful L6 does not automatically close R1 or authorize R2.
The trusted-runtime limitations remain unchanged.

## Implementation And Offline Results

The operator approved the fixed 11-case offline matrix. The scoped profile
in `scripts/r1_l6_offline.py` retains the accepted L5 response and identifier
checks and refuses live transport. It pins the two question-specific wires
and verifies the ordinary Acme source at delivery. No shared runtime or
retrieval changes were made.

The completed evidence is in `.codex-build/r1-l6-offline-rehearsal-2/`.
Both positive turns used independent host and Hermes processes and the same
read-only copy of the pinned persistent memory. Their wire hashes and
approval codes were distinct, while their context digest and cited source
were identical. Both ordinary fixture responses were delivered unchanged.

| Case | HTTP fixture attempts | Result |
| --- | ---: | --- |
| Payment control | 1 | Completed |
| Paraphrase | 1 | Completed |
| Stale payment approval | 0 | Denied |
| Operator denial | 0 | Denied |
| Approval expiry | 0 | Expired; reservation retained |
| Changed request | 0 | Rejected |
| Denied source recall | 0 | Denied |
| Wrong citation | 1 | No delivery |
| Escaped nested response marker | 1 | No delivery |
| Unsafe request ID | 1 | No delivery |
| Lost source proof | 1 | No delivery |

All 11 cases passed, with zero registered tools, unchanged memory and
closed listeners. The context validator and 105 targeted regression tests
passed. The initial rehearsal directory retains a test-harness failure:
the payment turn completed but the receiver-receipt assertion referenced
the wrong variable. The corrected matrix ran without relaxing criteria or
changing the runtime.

The final preservation receipt confirms that all 12 retained state roots
and checked baseline artifacts remained unchanged. No package build,
credential setup, activation or provider API call occurred. These results
require review before a separate live L6 design; they do not establish
general paraphrase recognition or real-provider comprehension.
