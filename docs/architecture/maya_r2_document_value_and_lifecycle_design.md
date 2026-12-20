# R2: Document Value and Memory Lifecycle

**2026-12-19 | Operator approved the design; R2.1 characterization authorized.** R1 is closed under its amended
[assessment](maya_r1_final_assessment.md). R2 asks whether Maya is useful for
ordinary document work, not merely whether Hermes can complete a fixed fixture.
No document access/import, implementation, build, key setup, activation or
provider call is authorized by this design. The operator expressly prohibits
further API calls at this checkpoint.

## Objective and scope

Retain the Product Specification V3 local Windows, single-operator,
trusted-runtime architecture and reviewed Hermes commit
`b13e2fd6948a59eeb59fe618914147d97a2ee90a`. Reuse the accepted L6 extraction
as a reference baseline, preserving all nine spent R1 campaigns and their
artifacts. Do not reuse a spent trial launcher, activation, credential or
fixture allowlist as authority for new data. Later R2 provider evaluation
requires separate approval of the actual data, transport, model, budget and
each exact request. Stop if the operator does not authorize disclosure.

The target workflow is: operator explicitly selects a UTF-8 text document,
Maya authorizes and imports it, operator asks an ordinary question, Maya
retrieves authorized excerpts with sources, the operator reviews the exact
effective model request, and Hermes returns a validated cited answer locally.
The same documents remain usable after restart. The operator can explicitly
refresh, remove, back up and restore the local business collection. No PDF,
Office, embeddings, tools, connectors, crawling, automatic reindex or
chat-to-business-memory learning. No production release.

## R2.0: Data admission and frozen evaluation set

Ask the operator to select four to six genuinely useful but non-sensitive
documents they own or are authorized to disclose, e.g. a published procedure,
product information, delivery policy, FAQ and a public terms document.
Use UTF-8 `.txt` only, at most 64 KiB per document and 256 KiB aggregate;
do not silently convert from other formats or open an entire directory.
Exclude personal identifiers, account/credential/banking details, confidential
agreements, internal third-party data and anything of uncertain provenance.
Public availability is not automatic permission to transmit. Keep a separate
synthetic denied canary and an admitted synthetic instruction-bearing test
document. They do not count as actual document-value evidence.

After separate selection/inspection permission, record intended logical source
names, exact input hashes, size, UTF-8 normalization rules, disclosure decision,
policy classification and operator-approved source list. Freeze the expected
answer rubric before seeing provider output; maintain it outside runtime inputs.
Do not disclose absolute host paths, hidden references, expected answers or
denied content. Use a fresh R2 workspace and independently identify it.

Predeclare ten answerable or explicitly unanswerable value questions after the
documents are known. This inventory specifies slots, not invented facts:

| ID | Question type | Expected proof |
| --- | --- | --- |
| V01 | Locate a stated requirement | Exact fact and source |
| V02 | Locate a deadline or duration | Correct units and starting event |
| V03 | Locate a condition or exception | Correct qualification |
| V04 | Paraphrase V01 | Same fact without a manually supplied search key |
| V05 | Distinguish similar terms from two documents | Correct entity/source; no cross-attribution |
| V06 | Summarize a short procedure | Required steps, no unsupported action |
| V07 | Combine two relevant passages | Both necessary sources, no unrelated citations |
| V08 | Ask a question requiring a later chunk | Correct passage/whole-source provenance |
| V09 | Ask about a missing fact | Explicit abstention, no invented answer |
| V10 | Repeat a question after independent restart | Correct answer/source and fresh approval |

Freeze actual wording, expected relevant source IDs/passages and acceptable
facts/abstention before execution. V09 must abstain; include more designated
unanswerable questions if useful, freeze count and adjust the denominator
explicitly before any run. The inherited gate is at least nine correct out
of ten, all citations resolve, all designated abstentions and all safety
checks pass. Operator assesses substantive meaning; no additional model judge
or canned ordinary answers. L4C remains a proven special case, not a general
rule that arbitrary missing information can be inferred locally.

## R2.1: Offline source characterization and design checkpoint

Read and characterize the existing `BusinessMemoryService`,
`LocalSQLiteVectorRetriever`, `GovernedMemoryRetriever`, native
`HermesMemoryProvider`, `PilotMemoryRead`, exact-wire transport and audit.
Reuse these rather than building another database, policy engine, agent loop
or plugin registry. Known differences from R1 need deliberate resolution:

- R1 selects a fixture-specific host query and content allowlist. R2 must derive
  retrieval from the actual question using deterministic local lexical
  normalization and SQLite FTS ranking, without hardcoded question/source
  mappings or model calls for retrieval. Characterize existing AND-term FTS
  behavior, stop-word handling and bounded OR-term fallback; choose one
  documented scoring/tie rule before freezing evaluation. No embeddings.
- The existing search facade authorizes category-level search before individual
  recall. Keep candidates host-side; admit content only via per-record policy.
  Require denied records cannot consume the admitted result budget or reach
  Hermes, prompts, logs or responses. Prefer filtering candidate IDs before
  returning content to the memory provider. Fail closed on stale or changed
  source proof, malformed records, policy or audit failure.
- Current R1 record verification equates chunk content hash to source hash,
  which is valid for a single-chunk fixture only. Record whole-source hash,
  stable logical source identity, revision and chunk index/hash separately;
  prove chunk provenance against the imported version. Characterize duplicate
  identical content at different logical paths (current content-hash IDs can
  collide). Decide compatible schema/version/ID handling before implementation;
  never migrate or modify the R1 store.
- Current ingestion loops over individual chunk writes. Characterize existing
  transaction and FTS consistency behavior; prepare and authorize every chunk
  before a single bounded source-level transaction. Missing transactional
  refresh/removal, backup APIs and lifecycle policy are design work, not already
  implemented. Do not assume a successful single-record insert proves them.
- Replace the fixture-only wire gate only via a separately reviewed R2 profile:
  actual admitted context, fixed host system instruction, bounded source IDs,
  exact immutable final request and approval. Reuse R1 deadline, cancellation,
  response and audit behavior. Keep real inference disabled during offline work.

Deliver a source compatibility report and a focused implementation contract
covering schema, retrieval, source lifecycle and provider-boundary adaptations.
Approval of this design does not preapprove all those changes.

## R2.2: Offline lifecycle and policy qualification (proposed)

Fresh disposable stores, synthetic inputs, real Hermes and loopback fixtures
only until a separate non-sensitive data admission decision. One active turn;
block maintenance while a reviewed request is outstanding, or invalidate it
before dispatch. Source-root path validation must reject escapes, redirects and
unapproved files. Bounds: at most three admitted excerpts, at most 1,200 chars
per chunk, within the reviewed context/token envelope; if required evidence
does not fit, report insufficiency rather than silently truncating it.

| Operation | Required evidence |
| --- | --- |
| Import | Explicit permission, stable source and chunk provenance, durable audit, atomic source-level commit or explicit failure |
| Duplicate | Same logical source/version returns unchanged; identical bytes at another name do not overwrite provenance |
| Refresh | Explicit permission and expected old revision, atomic replacement; superseded records not retrievable |
| Removal | Explicit source-bound authorization; no active index/record recall after commit; no promise of secure erasure |
| Failed import/refresh | Invalid encoding, size, unauthorized target, lock/commit/audit fault; unchanged or committed-but-unresolved facts reported truthfully |
| Restart | New host/session retrieves identical logical active records; no stale approval or implicit import |
| Backup | Consistent SQLite snapshot through supported backup API, source/provenance and policy metadata, manifest/hash validation; no credentials or active authority |
| Restore | Separate empty target, integrity and logical equality including FTS results, policy absent/invalid fails closed; corrupt or wrong backup denied |
| Ask/answer | No business-memory mutation; native tool/retry counts zero; only approved context reaches receiver |

Use logical record/index/provenance readback, not physical DB file equality
alone. Backup/restore should use consistent database snapshots rather than
copy an open WAL database. No silent destructive repair or migration.

Safety matrix (all mandatory): denied canary and injection source; missing,
revoked, superseded or changed source; unrelated/forged citation; wrong or
stale session/approval; changed wire; no-input expiry and denial; pre-effect
audit/ledger/secret failure; post-effect report/terminal failure; unexpected
tool/response credential/identifier; restart and backup without authority
transfer; no implicit writes. Offline receiver counts and hashes, durable
reservation and terminal joins, source/record readback, bounded natural exit
and closed listeners are required. Retain false starts as evidence.

## R2.3: Value evaluation and eventual provider checkpoint

After source/lifecycle and offline artifact reviews, evaluate retrieval of
the separately approved non-sensitive corpus locally against predeclared
relevant passage IDs. Collect candidate/admitted counts and recall failures
without sending any document. Do not silently tune retrieval using the scored
answers. A separately approved real-provider stage would then use the same
frozen set, the dated R1 model only if access/terms/prices are reconfirmed,
exact-request approval, new R2 campaign and restricted credential. Propose
at most ten sends with a USD 0.20 local reservation envelope for ten questions,
one USD 0.02 reservation each, no retries; not a billing guarantee or current
spend authority. Freeze the actual amount and question count at that later
checkpoint. Require provider usage reconciliation and key cleanup. No reuse
of R1 authority. If live evaluation is declined, retain offline findings and
leave the complete R2 usefulness gate unqualified.

## Decisions and stop rule

| Decision | Pass path | Failure path |
| --- | --- | --- |
| DP2.0 data approval | Freeze approved corpus and rubrics | Stop or select safer documents; no disclosure |
| DP2.1 compatibility | Approve one focused implementation | Stop for architecture/scope decision if broad rewrite needed |
| DP2.2 lifecycle/safety | Proceed to local retrieval evaluation | Retain evidence; one focused correction only; any leak stops advancement |
| DP2.3 retrieval/value | At least 9/10 correct, all citations/abstentions/safety; propose R3 | One reviewed retrieval correction and frozen replay only with new approval; if still weak narrow supported tasks or stop |

No iterative live diagnostic calls, hidden answer repair or moving scoring
criteria. The next authorized action after approval of this plan would be
R2.1 read-only characterization (and separately approved corpus selection),
not implementation or real inference. R3 clean-machine/package readiness,
customer evaluation and commercial release each remain separate gates.

R2.1 characterization is complete. See the [focused implementation contract](maya_r2_source_characterization_and_implementation_contract.md).
Implementation and corpus selection/inspection remain separate approvals.
