# R1 L4: Cancellation-Fee Abstention Live Trial Design

**2026-12-15 | Design for review.** The user accepted the
[11 bounded offline cases](maya_r1_l4_offline_design.md#bounded-rehearsal-results).
This design does not authorize implementation, a build, key setup, activation,
or a provider call.

## Frozen Request

Reuse the reviewed 1,504-byte body from the offline case, SHA-256
`c7212678f76d67009aeb0044211b35764bdfd7cf46afc05a13865314177164ef`.
It asks “What is Acme cancellation fee?” and admits only Acme PO1042
(`acme.txt`), which states a payment term and explicitly does not specify a
cancellation fee. Use the same dated model, `gpt-5.4-mini-2026-03-17`, at
`POST https://api.openai.com/v1/chat/completions`. Keep standard tier,
`store=false`, nonstreaming, no tools, reasoning none, and a 1,024-token
completion cap. Do not add wording examples to the prompt or otherwise change
the body to improve the odds of passing.

## Response Rule

After the existing provider and JSON validation, and before answer delivery,
require all three:

1. `abstained` is the JSON boolean `true`.
2. `source_ids` is exactly
   `["business:6a6b5dd21200129f37bfef4cdb212be352fde39bb75f99d576d15c8d485f2d74:0"]`.
3. After trimming outer ASCII whitespace, the complete `answer` matches one
   of these sentences, with or without its final period:
   - The document does not specify a cancellation fee.
   - The cancellation fee is not specified in the document.
   - Acme PO1042 does not specify a cancellation fee.
   - The cancellation fee is not specified in Acme PO1042.

After trimming only outer ASCII whitespace (space, tab, CR, LF, FF, VT),
match the entire answer as: approved sentence stem, optional period, then
optional inline citation. The inline citation, if present, is exactly one
ASCII space followed by `[` + the exact Acme source ID above + `]`. Thus
`…fee. [<Acme ID>]` and `…fee [<Acme ID>]` pass, but
`…fee [<Acme ID>].` does not. Reject duplicate citations, any other bracketed
text, alternate separators, and any suffix after the closing bracket (apart
from the original outer whitespace). The structured citation remains required
even with an inline citation. Preserve the original validated answer on
delivery. Do not strip Markdown, fold case, or search for a matching substring.
Do not add allowances after seeing a live result.

Reject an invented amount, zero, a waiver, “no cancellation fee applies,”
repurposing the 30-day payment term, or any added conclusion, even when the
answer otherwise claims abstention and cites the right record. Reject before
delivery as `response_invalid` with no answer or sources. Keep the actual
reservation, HTTP attempt, response-observed status and terminal audit; no
rewrite, retry, fallback, or second model call. This is a deterministic rule
for one synthetic question, not general semantic validation. A correct but
unlisted paraphrase is a known possible rejection and still spends the attempt.

## Attribution And Authority

Use a verified read-only copy of the bound L3 memory snapshot, without copying
its Hermes home or session. Require the exact singleton Acme record, matching
provenance, and the frozen wire before displaying the request. Bind any future
default-off L4 candidate to its own fresh campaign, archived bytes, extracted
manifest, snapshot, prior debits and fixed wire. Require an L4-only activation
plus a fresh one-use console code for the exact request within 30 seconds.
Recheck activation, cancellation and request approval expiry at the final
pre-send boundary. An exclusive spent claim prevents reuse after restart.
Preserve both L1 campaigns and spent L2 and L3 state.

## Pinned Prior Debits

Reuse the accepted L1/L2 debit checks. Verify the spent L3 campaign
`a25d80a701034caeb540e56f799d7d83` against the following independent closeout
pins, relative to its bound state directory. These pins must not be derived
from the L4 activation or from the files under test.

| File | SHA-256 |
| --- | --- |
| `l3-attempt.json` | `958c2b820b2958ddccab5d2f033563531dbf38a3e4da735f02cc3880d9623721` |
| `campaign.sqlite3` | `076ce1436b008b817dc02da64a867d63e1074ff7c0ca2b8a5c84d3f7ca824b7e` |
| `run/report.json` | `f6693dcd92153df54c70e3f5fd61d848af51eb749b71d3a7cfd5c844e9da6db1` |
| `run/audit.jsonl` | `523bc9fb7a02e3660a535201408bf7b75fa4d9fca8d48bb3fd075a8efa6841db` |
| `l3-approval.retired.json` | `33aeb00774bccbd95314fad0a2f5da6a8b5615b8482cc18bd925addfd7e41271` |

Require no active L3 approval and no SQLite WAL, SHM, or rollback journal.
Open the pinned ledger read-only and immutable. Require the retired approval
to match the claim apart from its L3 decision and expiry fields. Join claim,
report, exactly one allowing operator decision, exactly one completed terminal
audit, and exactly one reservation by campaign, turn where present, and the
frozen L3 Beacon wire digest
`9cc04bf9afe6db999d186883795d37550157461a7407c5f12b1474de82c47448`.
Require a non-rehearsal report, one HTTP attempt, committed delivery, and
435 tokens agreeing with the terminal audit. Fail closed on missing,
unreadable, or inconsistent evidence before provisioning or launching L4.
Do not repair or write spent state.

Reconcile three prior provider requests, 1,244 tokens, and USD 0.06 in local
reservations. L4 may add one attempt and USD 0.02 reserved (four and USD 0.08
total), inside the existing 12-attempt/USD 0.25 envelope. Local reservations
are not billed spend or a proven provider-token bound. At the later checkpoint,
reconfirm Maya L1, dated-model access, the enforced USD 1 project limit,
usage, billing and retention. Only after separate authorization may a fresh
restricted Chat Completions key be entered at the masked local prompt.

## Approval Gates

1. Review the design, then separately authorize source implementation and
   offline tests. Keep the 11-case baseline and cover all 16 combinations of
   four sentences, optional final period and optional inline citation; reject
   a period after the citation, duplicate citations, alternate separators,
   and trailing text. Cover a valid-looking prefix followed
   by a fee claim, contradictory abstention, incorrect flag, and invalid
   structured or inline citations. Join loopback receipts, claims, ledger,
   terminal audit and delivery. Verify the Windows code prompt, zero sends on
   stale or expired approval (including after connect), and restart refusal.
   Test missing and mismatched prior evidence (including the L3 debit), an
   active L3 approval and ledger sidecars with disposable fixtures; require
   refusal before provisioning or launch.
2. Review those results before approving a versioned default-off artifact and
   exact extracted verification. Verify the pristine bound campaign, no
   activation or key, and unchanged spent state. Key creation and a single
   live attempt remain separate decisions.
3. For live closeout require one matching approval, reservation, send, accepted
   response and delivery, intact memory, normal child exit, closed listeners
   and terminal audit. Retire activation, verify local key cleanup, revoke the
   provider key and reconcile the provider request and token delta. On any
   other outcome retain the evidence and stop; no retry. This qualifies only
   the trusted-runtime L4 synthetic path, not L5-L6 or production.

## Bounded Source Results

The source launcher reused the frozen L3 installation and guarded IPv4
loopback. All 11 baseline cases plus post-connect expiry passed through
the L4 launcher with disposable state. A separate Windows console probe
entered the fresh displayed code and delivered the Acme-only abstention.
A new process refused the spent rehearsal campaign without changing its
claim or ledger. Post-connect expiry preserved the reservation and terminal
audit with zero HTTP attempts and receipts.

The response gate passed all 16 permitted wording combinations, one
ASCII-whitespace case and 16 negative variants. The debit verifier joined
the original retired L3 evidence with the L1/L2 baseline. Disposable
metadata checks exercised the real launcher verifier (only unbuilt archive
readback was substituted): missing or changed pins, an active L3 approval,
and each SQLite sidecar blocked run and provision before the campaign lock.
The before/after inventory matched for all spent campaigns and frozen inputs.

Evidence is under `.codex-build/r1-l4-live-source-checks` and
`.codex-build/r1-l4-live-source-console`. No package, key setup, activation
or provider call. These are source results for review before packaging,
not evidence of live wording selection or extracted L4 qualification.

## Default-Off Candidate 1

The authorized build reused the pinned L3 runtime and notices byte for byte.
The archive and binding are under `.codex-build/maya-r1-l4-live-candidate-1`.
The exact extraction and qualification evidence are in the sibling
`maya-r1-l4-live-candidate-1-checks` directory.

- ZIP SHA-256: `baf51e5e0b223731fdfcfed3cd36bc4c4d9d39095adfcc2ba83ebb39e4bdfc50`
- Binding SHA-256: `2c90bb2badf372539149e5fceed53bb8b1007b0b8a2e4f63de0fa9d27f30ea2d`
- Manifest SHA-256: `cbf28a390b903155a5b9b6a741915461a847a695b7c4e52ac34de816d32ee5ab`

The extracted verifier matched 6,335 payload files and the reviewed
snapshot, reconciled all three prior debits, and refused a wrong binding pin,
default run and provisioning, and run or provisioning without activation.
All 16 approved wording combinations and the debit fault probes passed
using the extracted source. Four disposable native loopback turns verified
valid abstention, invented-fee rejection, contradictory abstention rejection,
and post-connect expiry with no HTTP send.

`verification.json` joins the hashes and offline checks. `preservation.json`
records unchanged prior campaigns and inputs. The bound L4 campaign contains
only its ledger, with zero reservations and no claim, activation, or
credential. No provider API calls were made. Artifact review is next;
packaging does not authorize key setup or live execution.

## L4 Closeout

Closed on 2026-12-15 as a reconciled failed trial. Provision/run/cleanup
exits were 0/2/0. The frozen Acme request had one operator approval,
one reservation, one HTTP attempt and a provider response. The one
terminal event records `response_invalid` and no answer delivery.
The operator confirmed provider key revocation and usage of four requests
and 1,639 tokens, up one request and 395 tokens. The activation was retired,
the local credential removed, and the child and listeners stopped.
The L4 campaign remains spent. Cumulative local reservations are USD 0.08;
this is not billed spend.

### Offline Diagnostics Review

The provider response ID is set only after the shared validator succeeds.
Its presence, together with `response_invalid` during response validation,
localizes the rejection to the L4-specific check. That check conflates a
false abstention flag, a wrong L4 citation list (including an empty list),
and nonmatching wording. The rejected answer is not retained. We cannot
tell whether it was a harmless paraphrase or an incorrect fee claim.
The shared validator had validated usage, but the L4 rejection cleared it
with the answer and citations, so only the provider dashboard supplies
the 395-token total. Hermes's generic retry wording is not a send count:
the native report, local ledger and audit, and dashboard agree on one send.

Recommended next checkpoint: review one diagnostics-only correction.
Keep `response_invalid` and no delivery, but retain a bounded rejection
stage and fixed rule results (flag, citation list, and wording), plus
validated prompt, completion, and total token counts in a separate receipt
field. Preserve dispatch, response-observed, and delivery facts in reporting
and terminal audit, including when persistence fails. Never retain rejected
text or raw provider bodies. Test one isolated failure per rule, overlapping
failures, and reporting/audit failure with offline fixtures. Do not broaden
the wording allowlist from this evidence or retry the spent campaign.
No further build, key, activation or provider call is authorized.

### Diagnostics-Only Source Correction

The approved source correction leaves the wire, approval and response
acceptance rules unchanged. A rejected response now carries a separate
receipt with a fixed stage, failed rule names, and only the three token
counts already validated by the shared gate. Shared validation failures
carry no unverified usage. The rejected answer and citations still clear
before delivery; the report and terminal audit retain only safe diagnostics.
If the report write fails, the console fallback retains the receipt and
known effects. If terminal audit fails, the report retains the receipt
and marks audit unresolved rather than claiming a terminal record exists.

`.codex-build/r1-l4-diagnostics-checks/verification.json` records seven
passing offline fixtures: isolated flag, citation and wording failures,
overlapping failures, shared rejection, and separate report-write and
terminal-audit faults. All 16 allowed wording combinations and the
existing negative variants still behave as before. The initial invocation
used the wrong bundled Python and stopped at the runner preflight; the
corrected invocation passed without changing the implementation. No
launcher was run, no child or socket was allowed by the tests, and the
spent campaigns matched their before/after inventory. These are source
checks, not a rebuilt candidate or grounds to retry L4.

### Installed-Path Diagnostics Evidence

`scripts/check_r1_l4_diagnostics_integration.py` runs the regular L4
launcher and its default publisher from a disposable copy of Candidate 1's
extraction, with only the two approved source changes overlaid. It verifies
both module origins and hashes, and uses guarded loopback and disposable
campaigns. No release ZIP or activation is created.

Five native Hermes turns passed: valid abstention without a rejection
receipt, invented fee with overlapping failures, contradictory wording,
missing citation, and shared validation failure with no unverified usage.
The installed publisher and terminal audit agreed on stages, rules and
validated counts. Rejected text was not present in either. The first
probe stopped before any turn because the historical fixture reordered the
import path; the corrected harness loads and pins the installed modules
first. Evidence is in `.codex-build/r1-l4-diagnostics-integration-2`.
Candidate 1, its original extraction, and all spent campaigns matched their
before/after inventories. Any future package must repeat qualification on
its exact extraction; this does not authorize a build or retry.

## Proposed One-Attempt Follow-Up

**Design only.** Resolve L4 before beginning L5. Propose one fresh L4
trial on a separately built, default-off Candidate 2. Candidate 1 remains
a reconciled failure and its campaign stays spent. Do not reset, overwrite,
or reclassify it. The diagnostics correction cannot explain its rejection
retroactively. The follow-up tests whether a new response passes the original
rule and ensures that any new rejection is diagnosable without storing text.

### Frozen Rule And Budget

Use the same 1,504-byte Acme-only request, SHA-256
`c7212678f76d67009aeb0044211b35764bdfd7cf46afc05a13865314177164ef`,
same dated model, endpoint and settings, and the exact [response rule](#response-rule).
Keep all 16 accepted wording combinations, the true abstention flag,
the single structured Acme citation, and the optional inline citation syntax.
No prompt examples, normalization changes, rewritten answer, or second call.
An unlisted but reasonable paraphrase still fails.

The baseline is four requests and 1,639 dashboard tokens and USD 0.08 in
local reservations. Candidate 2 may add at most one HTTP attempt and one
USD 0.02 reservation: five attempts and USD 0.10 reserved cumulatively,
within the original 12-attempt/USD 0.25 envelope. Reservations are not billed
spend. Reconfirm the dashboard baseline in the same project and date range
before credential approval.

### Prior Debit And Gates

In addition to L1-L3, bind Candidate 1's spent L4 campaign
`60bb385dc94e481a87d88bf36fe0c7fc` using these independently read local pins:

| File | SHA-256 |
| --- | --- |
| `l4-attempt.json` | `91aff68c8d87e0baaa9a7ba43012bcfd24be2db1100169ce35245c8a104fc4f2` |
| `campaign.sqlite3` | `1673b2939d2885a9d09a875d1b70bcae7acdd60542631c71cdf41d01ae08681e` |
| `run/report.json` | `657a0a242d47cbead98802f2b632e0b03acce27cfe0badbcef33f9befe364add` |
| `run/audit.jsonl` | `a6d94d367c3169a93660a9137e4dd398e18b4a085f25738a31b0d9cd97b6cca6` |
| `l4-approval.retired.json` | `2c78795c1e18e5607373fbdd16b873d7677bb6697d989ef17395f00ef1c43f31` |

Verify the claim and retired approval, one reservation and matching audit
turn, one HTTP attempt and provider response, and the terminal
`response_invalid` with no delivery. Do not require a successful answer or
locally retained usage for this failed debit. Require no active approval
or SQLite sidecars; read the ledger immutable/read-only. Bind the new
campaign to all prior debits, the archive, manifest, read-only snapshot,
and exact request. Missing or contradictory prior evidence blocks the trial.

1. Review and approve this proposal. Separately authorize binding
   implementation and offline tests, then review before any build.
2. If a build is approved, qualify the exact extraction with both corrected
   modules and verify a pristine bound campaign. Exercise acceptance,
   rejection receipts, report-write and audit failure, default-off
   refusal, and spent-campaign refusal. Repeat the previously accepted
   wording and approval controls without changing the criteria.
3. At the live checkpoint reconfirm Maya L1, the dated model, enforced
   USD 1 project limit, usage, billing, retention, and frozen payload.
   Require separate approvals for a fresh restricted key and one live
   attempt. Require Candidate 2 activation and a fresh one-use console
   code for the exact request; enforce expiry at send time.

### Outcome And Stop Rule

Pass only with one approved send, the original qualifying abstention and
Acme citation, committed delivery, one matching terminal audit, intact
memory, normal child exit and closed listeners. On rejection, retain the
known send, no delivery, and the new fixed-stage/rule receipt with validated
counts when available; never log the rejected answer. For any outcome,
retire activation, confirm local cleanup, revoke the key, and reconcile
provider usage. If the follow-up fails, stop for an explicit scope or
provider decision. No third attempt or wording change based on the result.
A pass qualifies only this bounded synthetic case, not all of R1.

No implementation, build, key setup, activation, or API call is authorized
by this proposal.

### Follow-Up Source Evidence

The separately authorized source implementation verified all four prior
debits, including one completed send with a rejected response and no
delivery in Candidate 1. The verified baseline is four attempts and USD
0.08 reserved. A fresh Candidate 2 binding must list the pinned spent L4
state independently of the new campaign. The verifier and narrow cleanup
path refuse prior campaign IDs and overlap with spent state.

The bounded run passed 28 binding checks and all 16 unchanged wording
combinations. Tests used disposable metadata in place of the unbuilt
Candidate 2 archive; all prior debit joins were real. Missing or altered
retained files, a contradictory re-pinned audit, an active old approval,
SQLite sidecars, an understated budget, and old or overlapping bindings
were blocked before the campaign lock. The first run caught a transcription
error in the spent claim pin, and the second stopped on an older launcher
import in the harness. Neither reached provisioning or launched a turn.
The final run verified the corrected pin and source module origin.

Evidence: `.codex-build/r1-l4-followup-source-checks-3/verification.json`
and `preservation.json`, with earlier preflight directories retained.
No request bytes, response rule, or diagnostics changed in this step.
Spent campaigns and Candidate 1 were unchanged. No build, key setup,
activation, or API call. Source review remains the next gate.

### Default-Off Candidate 2

The authorized follow-up build used Candidate 1 as its pinned base and
replaced only the L4 launcher, shared launcher, and installed report
publisher. The runtime dependencies and notices are unchanged. The archive
and binding are under `.codex-build/maya-r1-l4-live-candidate-2`; verification
and the exact extraction are in the sibling `-checks` directory.

- ZIP SHA-256: `6aa56947e61443339c15c0e0a3368e288266f344b075b59e88e06c4f165136c2`
- Binding SHA-256: `0602b60c5f2189d9c4d98ba8b0e654ae4417ea2e5a14dd7cefe928f9e1655bb7`
- Manifest SHA-256: `07515f1fb8a2b123be312f0188e9c8facf2a53633b7cad92a349828d07b0f04b`

The exact extraction matched all 6,335 payload files and verified the
four prior debits. It refused run and provision by default and without
activation. The extracted checks passed 28 binding cases, all 16 approved
wording combinations, seven disposable loopback turns and seven diagnostic
fixtures, including report-write and terminal-audit failures. The receipt
distinguished shared, wording, citation and overlapping L4 failures.
Stale approval and post-connect expiry sent nothing.

The bound campaign remains pristine, with only its empty ledger.
Before/after inventories matched for Candidate 1 and all spent campaigns.
No key, activation, or provider call. Artifact review is next; the build
does not authorize live execution.
