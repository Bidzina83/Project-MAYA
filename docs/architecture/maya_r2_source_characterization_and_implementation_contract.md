# R2.1 Source Characterization and Implementation Contract

**2026-12-19 | Batch A source implementation authorized, bounded tests executed.**
The operator approved the R2 design and Batch A, not Batch B or document admission.
All nine spent R1 campaigns remain untouched. No provider requests, keys,
activation, package build, or real document inspection took place.

## Findings and feasibility

| Existing component | Observed behavior | Proposed disposition |
| --- | --- | --- |
| `memory/business.py` | `_chunks` splits text into up to 1,200-character chunks; each `remember` commits independently; IDs derive only from content hash and index | Reuse preparation, add source-level governed mutation and revision identity |
| `memory/sqlite_vector.py` | FTS5 unicode61; whitespace terms joined by AND; BM25 then record ID; returns content; `bulk_upsert` already commits record and FTS writes in one transaction | Extend existing store for metadata-only candidate ranking, source-level atomic refresh/removal and snapshot backup |
| `memory/retriever.py` | `search` authorizes category, `recall` authorizes individual record before storage; existing audit and gateway | Reuse gateway; add bounded ID-only candidate retrieval and per-record admission, no new policy engine |
| `memory/provider.py`, `pilot_memory_provider.py` | Host adapter can write but native Hermes plugin uses authenticated loopback, session-bound prefetch and no tools | Keep native plugin read-only; use host-side governed ID selection, never invoke write hooks from turns |
| `pilot_business_memory.py` | Fixture query supplied by host; fetches five candidates before filtering; refuses over three; verifies chunk hash against whole-source hash; empty is a blocked turn | Add explicit R2 read profile using question-driven retrieval and source/chunk provenance; distinguish empty from denied/failed |
| `r1_offline.py`, `r1_offline_tls.py`, `r1_provider_trial.py` | Immutable projected request and transport, expiry/cancel checks, typed response, budget ledger; trial gate hardcoded fixture hashes and exact trial campaign type | Reuse existing gate/transport primitives under an R2-specific contract; retain R1 restrictions unchanged |
| `scripts/r1_l2_entry.py`, L6 launcher | Native child lifecycle, explicit one-use console approval, post-effect reporting; fixed fixture binding and snapshot | Reuse host orchestration patterns, not historical campaign/fixture authority |

An isolated RAM-only SQLite FTS test using the accepted embedded Python and
two fabricated sentences produced the following observations:

| Query using current term rule | Matches |
| --- | --- |
| When must Acme pay? | none |
| Acme payment | Acme |
| What are the payment terms? | none |
| Acme OR pay (illustrative alternative) | Acme |

The existing chunker produced two chunks for a 2,402-character source; neither
chunk hash equals the whole-source hash. Identical text assigned two different
source paths yields identical current IDs. These are concrete compatibility
gaps, not faults in Hermes or Windows. The probe created no persisted database
and did not inspect customer documents. These observations are not an R2
retrieval quality pass. Existing V1 writable open also updates its schema
metadata unconditionally; new R2 operations must strictly refuse unknown
schema rather than relabeling it. No broad rewrite appears necessary.

## Proposed data and provenance contract

Extend the existing SQLite business store with a separately versioned R2
schema in a new explicit data root. Reuse its memory record and FTS tables,
add a source catalog (not a second business database), and retain V1 behavior
for historical stores. No migration in this gate. Inspect schema before
writing; wrong version/missing existing database fails closed. New creation
requires an explicit initialize operation. One owned coordinator/collection
lock spans a maintenance operation or complete ask turn.

Use immutable source identity derived from a canonical logical relative name
(case-insensitive Windows collision check; prohibit ambiguous or redirected
paths), distinct from whole-source revision hash. Proposed IDs:
`business:v2:<source-id>:<normalized-source-sha256>:<chunk-index>`.
Source ID is SHA-256 of the canonical logical name, scoped to the collection.
Store exact original byte hash, normalized UTF-8 text hash (strip BOM once,
CRLF/CR to LF; no other text normalization), original byte count, source
revision, extractor version, classification, trust and retention metadata.
Store normalized source text locally in the same catalog, with offsets and
hash for each chunk. Use the established 1,200-character cap; implement
deterministic contiguous spans with paragraph/whitespace breaks when possible,
no overlapping chunks or unrecorded truncation. Validate chunk hash and span
against that active source version before recall, send and delivery.
Local evidence includes source identity/path/hash and revision; provider
projection includes only logical source names, source IDs and admitted excerpts.
Do not expose entire source text, absolute paths, rubrics or policy metadata.

Same logical name/identical bytes means unchanged; changed bytes require
explicit refresh and expected revision. Two different logical names with
identical text remain distinct. Refresh atomically retires old chunks and
replaces source and index; removed source catalog retains only tombstone
identity/revision hashes and necessary audit metadata, not searchable content.
Reimport after removal requires explicit fresh approval and cannot revive old
turn authority. Keep previously exported backups separately governed; removal
does not guarantee secure erasure or removal from prior backups.

## Proposed retrieval contract

English-first bounded lexical retrieval for this evaluation (no broad
language support claim). Normalize question tokens locally using Unicode
casefold and alphanumeric token extraction; deterministic first-occurrence
deduplication, fixed stop list (`a an the is are was were be been being do
does did can could should would must may what when where which who how why
of to in on for with and or by from at`), maximum 24 significant tokens,
question limit 512 characters. Reject over-limit or empty significant terms
explicitly, not silently truncate. No answer-specific synonyms or source
selection. Use quoted bound parameters with FTS5; no user query syntax.

1. Authorize category search with existing gateway, obtain ranked candidate
   IDs only from the active collection (max 512 active chunks, enforced on
   import). First all terms (AND), then any (OR) when fewer than three admitted
   excerpts. Stable BM25 ascending then record ID; deduplicate between passes.
2. Authorize each candidate via existing governed recall before fetching its
   content; denied IDs never consume the admitted limit, never reach the native
   plugin, and do not contribute content to prompt/report. Check source
   catalog/revision, chunk spans and hashes. Do not skip malformed or stale
   eligible records as though they were denied. No second retrieval service.
3. Take at most three admitted excerpts within 4,000 serialized context
   characters, 8,192 prompt-token operational envelope (including the approved
   4,096 framing assumption) and existing native 16 KiB/body and prefetch 8 KiB
   reply limits. Enforce exact encoded bytes and tokenizer, no truncation;
   if the top-ranked evidence cannot fit, return explicit insufficiency.
   Do not manufacture a correct retrieval result using the expected rubric.
4. Bind ordered records, revision/content hashes, question, actor, session,
   turn and policy version into the host proof. Recheck proof before approval,
   immediately before HTTP send and at delivery. Prevent maintenance while
   the turn owns the collection; external same-user modifications remain
   outside containment claims but detected mismatches block normal paths.

Distinguish `empty` (no eligible match), `denied` (only denied candidates),
`failed` (I/O, audit or invalid state), and `ready` (admitted evidence).
Empty may yield a clearly local "No matching authorized source found"
status, zero sends, no invented citation. It is not a completed real-provider
answer and cannot silently substitute for V09: design V09 as a question about
a missing fact within an otherwise relevant source, so a provider receives
valid permitted context and must explicitly abstain. No general-purpose
fixed answer renderer; output schema retains `answer`, `source_ids`,
`abstained`. Non-abstaining answers need at least one admitted citation;
abstention may cite relevant sources or none when appropriate, with semantic
rubric assessed by operator. Denied and failed states never return an answer.

## Proposed maintenance and recovery contract

Use existing gateway with exact actor/operation/source rules and a durable
audit sink, never the default null sink. Before reading input authorize
explicit import/refresh for the canonical source; accept only operator-listed
UTF-8 `.txt`, max 64 KiB/file, 256 KiB active collection and 512 chunks.
Reject reparse paths, invalid UTF-8, NUL, empty text, file change during read,
unapproved path, duplicate logical names and collection limit overflow.
Prepare all chunk records, authorize every write/delete and persist mutation
intent before a single transaction. Use existing bulk transaction behavior
as the building block, explicit expected revision and source/index updates
inside one transaction. Require full synchronous durability on R2 writes,
bounded busy timeout (2 seconds); no automatic retries. Pre-effect failures
leave logical contents unchanged; if commit occurred but terminal audit or
report fails, read back the resulting revision and report committed/unresolved,
block further mutation until reviewed. Never fabricate rollback.

Backup while maintenance owns the collection using SQLite backup API, not raw
WAL-file copy. Include schema/version, source catalog, active records and FTS,
policy configuration as inert metadata, hash manifest and logical readback;
exclude keys, activation, live ledger, Hermes operational history and prompts.
Require explicit backup/restore authorization and dedicated empty destination,
verify hashes, schema, integrity, source/chunk proofs and logical FTS equality.
Restored policy is not executable authority until explicitly reviewed/bound
to the destination operator; deny all reads/egress before that. No implicit
overwrite or restore to any spent R1 root. Retain old backup on failure.

## Proposed provider and implementation order

Use `project_maya` existing host gate, native plugin, approval, audit,
deadline connection, report and campaign ledger; characterize any narrow
refactor required to parameterize the fixture-only profile and campaign
manifest without broadening R1. Keep a distinct offline R2 entry and fresh
R2 ledger, dummy credentials only, loopback TLS receiver explicitly injected,
no real resolver, external socket, provisioning or activation path. Native
logical-model mapping and final system instruction remain host-owned.
Ensure complete response checks introduced in L5/L6 remain before acceptance
and delivery; retain cancellation/expiry rechecks immediately before HTTP
send. Original R1 package, runtime and dependency bytes remain untouched.

Proposed implementation batch A: source catalog/transactional maintenance,
governed candidate search and source proofs, restart/backup/restore; unit and
disposable integration tests with synthetic single/multi-chunk inputs. Review
before batch B: native Hermes R2 read profile and exact-wire offline turn,
full loopback acceptance and fault matrix. Review before any packaging or
non-sensitive corpus ingestion. Neither batch is yet authorized.

Freeze tests before execution: import/duplicate/disjoint same-content source,
refresh/removal and stale revision, multichunk/offset hashes, atomic rollback
and committed audit/report faults, invalid path/encoding/limits, denied
candidate crowding and no content recall on deny, deterministic query/order,
unauthorized/empty/changed source, restart without hidden write, backup/restore
integrity and policy fail-closed, no migration of V1. All mandatory safety
tests pass or stop; one evidence-led correction under the established rule.
Unchanged R1 regression evidence must remain valid; no new paid test.

## Immediate decision

Accept characterization and approve batch A for synthetic offline source
implementation and its predeclared tests only. Alternatively narrow document
scope or pause if lifecycle requirements are not wanted. In parallel, the
operator can separately select 4-6 non-sensitive text documents for later
inspection; do not ingest, browse for, or disclose their contents until that
approval is issued. No real data, provider calls, keys, packages, or production
activation are authorized by this contract. Stop if characterization exposes
a need for a broad rewrite rather than stacking fixture-specific patches.

## Batch A implementation evidence

The R2-specific store and service are `memory/r2_store.py` and
`memory/r2_business.py`. The existing SQLite record/FTS transaction primitive
and governed authorization facade were extended; no Hermes or R1 artifact
changes were made. The initial test gate exposed Windows source timestamp
comparison differences and oversized pytest parameter names. It recorded
16 passes, six failures and two setup/teardown errors; a diagnostic subset
confirmed the source-read failures. The focused correction uses stable file
identity and repeated bounded bytes read on the same handle, retaining the
handle modification-time check; fixed test IDs avoid long fixture paths.
The corrected gate passed 23 tests. Existing memory, read-only inspection
and context regressions passed 49 tests and six subtests. The context guard
passed. No paid or loopback model execution occurred; native turn work is
Batch B. The nine historical roots, eight reservations, earlier debit
pins, L6 and denied-L1 ledger pins, and absence of active approval and
credential files were independently checked after the tests.

These are bounded source results, not complete Batch A contractual acceptance.
In particular, explicit restored-collection authority binding, strict backup
manifest policy metadata validation, and comprehensive failure/lock/limit
tests still need review: the current restore returns a database path and
does not itself persist an unbound-policy marker. The current backup/restore
publication does not have the same durable mutation intent/terminal protocol
as source import/refresh/removal. These gaps must be resolved before Batch B
is authorized; no automatic additional corrective loop is implied. Keep the
original contract criteria, rather than treating the 23 passes as proof of
every required condition. No customer data, build, real key or API call.

## Reviewed Batch A correction

The operator accepted the bounded original results and authorized one batch
addressing four review findings. The R2 store now persists an authority marker;
backup snapshots and restored databases are unbound. A separate governed
binding operation records the destination, actor, policy version and exact
policy rule digest. Supplying a permissive gateway alone does not admit
restored content through the R2 service. Changed binding is refused.

Backup manifests accept only the declared schema, two SHA-256 digests and
bounded policy-version metadata. Duplicate keys, extra/missing fields,
unexpected sidecars and malformed metadata fail closed. Backup and restore
publish a validated sibling staging directory by rename. Durable operation
intent and a persisted pending record precede effects; terminal/report failure
after publication preserves committed facts and blocks further operations.
Failed preparation retains staging evidence without publishing a destination.
Mutation intent is likewise persisted before the source transaction; failed
readback returns explicit uncertainty and retains the pending record rather
than claiming rollback. No automatic retry or destructive repair.

Corrected source gate: 42/42 tests passed (23 original cases and 19 added
parameterized cases); additional assertions cover explicit restored policy
binding and wrong-version refusal. The added cases exercise strict metadata,
manifest and sidecar refusal, backup/restore intent/preparation/terminal/report
faults and unavailable mutation readback before/after a commit. Existing
memory, inspection and context regressions passed 49 tests and six subtests;
the V3 context validator passed. The nine spent R1 roots, eight reservations,
prior debit pins and L6/denied-L1 ledger pins were reverified, with no active
approvals or credential files. No real data, build, key, activation or API
call occurred. These are bounded source results for review; Batch B remains
separately authorized work, and no clean-machine or production claim follows.

## Central authority decision

The operator accepted the 42 bounded results; review confirmed an unbound
restored collection denied the R2 service retrieval but still allowed the
canonical governed recall path. Implementation stopped under the stop rule.
The operator approved central enforcement as the architectural direction,
not another implementation. See the proposed
[central governed collection boundary contract](maya_r2_governed_collection_boundary_contract.md)
for the fixed offline matrix and separate implementation approval checkpoint.
