# R1 Amended Offline Implementation And Evidence

Date: 2026-12-11

Status: the user accepted the bounded amended offline results on 2026-12-11
after consolidated review (including a fresh 112-test/six-subtest replay and
frozen evidence/hash/audit joins). Installed/live qualification and production
remain separate. The user then authorized installed-candidate and offline TLS
readiness in [a new record](maya_r1_installed_tls_readiness.md), not real model
API calls, real keys or customer data. Frozen reports below are unchanged.
See [the approved amendments](maya_r1_offline_review_and_amendments.md),
[original R1 design](maya_r1_real_provider_design.md) and Product Specification V3.

## 1. Implemented Together

### Token Envelope

`r1_token_envelope.py` constructs the pinned encoding through the public Encoding
API from verified local vocabulary/definition bytes. It never calls get_encoding,
encoding_for_model, the registry loader or a network fetch. Missing/corrupt assets
fail closed. The module verifies the manifest, file hashes, vocabulary hash,
versions and import origins; it validates unique nonempty byte-BPE ranks and
coverage of all 256 single-byte tokens before use.

After the final system projection, it counts ordinary tokens in the two decoded
message roles/contents. It rejects more than 4,096 UTF-8 bytes or 4,096 local text
tokens and rejects invalid Unicode rather than normalizing/truncating/repairing.
Special-looking strings are literal text. The immutable envelope binds these
counts, final wire hash and tokenizer identity to the prepared request.

An additional 4,096 framing tokens are the explicitly approved conservative
assumption. provider_prompt_bound_proven remains false, and the legacy broad
token_budget_qualified flag remains false. Local text/byte qualification and
operational_envelope_reviewed are separate fields. This is not an exact provider
billing or invoice guarantee. Existing USD 0.02 reservations, USD 0.25 ceiling,
twelve-attempt cap and zero retry/fallback remain unchanged.

### Privacy Projection

`r1_system_instruction.txt` is a small versioned host artifact with SHA256
`adfd45bcad63b4daf79cc044c7402530d154a60d799f2e6537b2607956366a2c`.
Mapping `maya.r1.provider_projection.v2` replaces the WHOLE native system message
before counting, review, authorization and dispatch. Exactly one native system
and one user message are admitted. Extra roles/history/fields deny rather than
being dropped. The admitted user/context message remains byte-for-byte equivalent
as a decoded JSON string and must match the current host memory receipt.

The native prompt digest is separate from the provider digest. No host-path regex
redaction, HOME/cwd spoofing, Hermes prompt-builder patch or model promise is used.
This excludes incidental native host context on the supported path, not arbitrary
PII in intentionally admitted documents. R1 remains restricted to finite synthetic
questions and source records; the system prompt is not the policy authority.

### Transport Binding And Post-Reservation Checks

The immutable PreparedTransport binds actor/session/turn, model/destination/port,
projection/system/tokenizer identity, campaign identity, final bytes/hash and the
local envelope. The connection uses its captured port, never mutable gate port
state. After secret resolution and SQLite reservation, the gate rechecks policy,
scope, current records/receipt, system/tokenizer assets and the prepared body;
cancellation and expiry are checked before commitment as before.
Post-send audit identity also stays tied to the committed actor/session/turn,
destination and model if mutable settings drift later. The new regression checks
that the terminal record cannot misattribute a completed send. This was the one
final binding correction before the clean frozen replay.

Refusal after reservation retains that reservation and sends nothing. Existing
committed/uncertain dispatch/delivery reporting stays intact. The accepted
synthetic profile has defaults-preserving no-op commitment checks and its old
connection behavior. No second policy engine, memory store, agent loop or native
Hermes source patch was introduced.

Campaign schema is now maya.r1.offline.campaign.v2 with the reviewed profile
identities and framing assumption. Old v1 manifests are rejected, never silently
migrated/adopted/reset. All candidate transport is still loopback-only, accepts
only the fixed offline dummy key and has no external HTTPS provider path.

## 2. Isolated Dependency And License Inputs

Public artifact preparation uses `scripts/prepare_r1_tokenizer.py`. It permits
only pinned HTTPS public artifact hosts, refuses redirects and source builds,
verifies PyPI wheel SHA256 and every wheel RECORD member, checks safe extraction
paths and retains license notices. It parses the versioned encoding definition
as syntax/literal data, never executes downloaded source, and verifies vocabulary
bytes against the approved upstream digest.

The first restricted attempt failed public-host DNS before downloading a wheel;
that partial directory is retained. Approved public downloads then succeeded in
`.codex-build/r1-tokenizer-0.12.0-verified/`. These were public dependency/asset
downloads, not model API calls or credential validation.

| Isolated input | SHA256 / disposition |
| --- | --- |
| tiktoken 0.12.0, CPython 3.13 Windows AMD64 wheel | b8a0cd0c789a61f31bf44851defbd609e8dd1e2c8589c614cc1060940ef1f697 |
| regex 2025.9.18, CPython 3.13 Windows AMD64 wheel | 16eaf74b3c4180ede88f620f299e474913ab6924d5c4b89b3833bc2345d83b3d |
| o200k_base vocabulary | 446a9538cb6c348e3516120d7c08b09f57c36495e2acfffe59a5bf8b0cfb1a2d |
| Complete bundle manifest | dab6f188ce70cdfbc3ab14d413834e37e5707700269ca21d990cb525558eb80f |

The existing requests 2.33.0 satisfies tiktoken's requests>=2.26.0 requirement.
regex was absent and is added only in this isolated bundle; its pinned version
satisfies regex>=2022.1.18. The optional blobfile extra is not used. No broad
resolver update, global/venv install or accepted environment inventory change.
tiktoken's MIT notice and regex's Apache-2.0/CNRI-derived notice are retained in
the vendor dist-info licenses. Maya-owned code remains proprietary. This is
provenance/license retention, not general vulnerability or commercial clearance.

## 3. Bounded Source Tests

The final frozen source run is recorded under
`.codex-build/r1-amended-offline-20261211-final/unit-tests.xml`:
**216 passed, one skipped, six subtests passed**. The sole skip remains the legacy
non-Windows secret-store fallback, inapplicable on Windows. The known pytest
cache_dir warning arises when disabling the cache plugin. All required R1 and
amendment cases ran without skips.

Tests cover exact pinned English/Georgian/emoji/combining/special-looking token
vectors, byte-BPE bounds across UTF-8 classes, exact numeric/real byte boundaries,
one-over denial, invalid surrogates, missing/corrupt assets and no lazy registry
or ambient-cache dependency. Ordinary text and content are not normalized.

Privacy tests insert drive, forward-slash, UNC, Unicode-user, hostname/cwd/date
and instruction canaries into native SYSTEM text, then assert the exact fixed
provider SYSTEM and unchanged admitted USER. Unknown roles/history/out-of-manifest
content deny. System/tokenizer changes after review invalidate the request.

Deterministic barriers pause actual secret reads and SQLite commits. Port,
destination, model, session, policy, source, cancellation and projection-version
changes then produce zero sends to BOTH the reviewed and unreviewed receiver.
Committed reservation rows remain present. A separate test confirms the connection
uses the captured port even if the mutable gate port is changed afterward.

All existing bounded pilot/governed-memory/entry/packaging, DPAPI, report-failure,
SQLite inspection and context-guard regressions are included in the source run.

## 4. Frozen Real-Hermes Matrix

The final native run uses a new directory:
`.codex-build/r1-amended-offline-20261211-final/`.
It freezes 70 source/artifact/test/preparation-script inputs, the isolated bundle
manifest, unchanged base installed inventory and pinned Hermes provenance.
Each fresh host checks these inputs before/after its case. The local receiver
independently checks exact reviewed bytes, fixed host SYSTEM, admitted USER and
dummy authentication. Reports distinguish local qualification from provider
framing assumptions and live permission.

The final frozen native matrix completed: **27 cases passed, zero skips**,
with natural child exits 0 and closed listeners in every case. All 70 candidate
inputs and the tokenizer bundle remained unchanged. Receipt hashes match the
reviewed-body audit hashes. There are 24 expected durable terminal outcomes;
the three deliberate audit-sink failures report explicit unresolved status,
without invented terminal durability. All dummy DPAPI secret blobs were deleted.
The six baseline cases use new host/child processes, persistent business records
and the same campaign; fault cases use explicit isolated copies/campaigns.
Baseline records remained logically unchanged and the campaign contains six
reservations. First/restart source references match. Their native prompt hashes
differ, but final provider body hashes are identical; no home/cwd paths are in
any of the six final baseline payloads. The payment case has 1,255 decoded role/
content bytes and 318 ordinary text tokens, with the separate assumed framing
allowance recorded as 4,096. Final-byte review/receipt checks are independent of
those native host-path differences.
External network/DNS is refused in the cooperative test harness, not claimed as
product containment. No live transport, inference, counting API or real key.

| Final evidence | SHA256 |
| --- | --- |
| freeze.json | 957af5d6736c461647128ec8a6accf335718f7827f680790a83248cef1f2ba9b |
| results.json | 41d834dfeb88d54fab9586c515dc9ab5a6c08f97235a4ffd108d7b8021c9f785 |
| summary.json | 681d7b5a0385cb85303f36f87b72ca3d8d144a8ba5aa2d9067a92fd4508dcbf4 |
| unit-tests.xml | 39c246dcc3d44a82064f15f6974ebfbf20a12324f2e27f2799c0a19b04c90da7 |

The earlier `.codex-build/r1-amended-offline-20261211-frozen/` is retained as a
partial development attempt, not final qualification: adding the post-send audit
identity correction changed the candidate, and the input-hash guard stopped at
source_changed rather than accepting mixed code profiles. Its earlier source
run had 215 passes and the same single inapplicable platform skip. No report was
overwritten to turn that attempt into a final pass. The focused post-correction
suite passed 107 cases before launching the clean final source/native replay.

## 5. Preservation And Next Gate

Original offline reports/freezes and the review finding remain untouched as
historical evidence. The accepted ZIP still hashes to
`636d3edbce8524f85b7dc5b649106eb228dd9056039c977c5abf8e849478f7ca`.
Hermes source/commit and production activation remain unchanged.

Review the consolidated amended source/native evidence before accepting these
bounded results. They support offline acceptance, not R1 overall or live acceptance.
Installed candidate, exact TLS/deadline/provider behavior, account/key settings,
prices/terms and a separately approved live trial remain future gates. No
operator executable run or packaging rebuild is requested by this record.
