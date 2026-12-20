# R1 Final Assessment

**2026-12-19 | R1 closed as a bounded success under the amended contract.**

L6 is closed as a bounded success by the operator. This assessment makes no
provider request, changes no runtime, and grants no R2 data, execution,
distribution or production authority. Product Specification V3 remains the
trusted-runtime contract.

## Live matrix and accounting

The original [R1 matrix](maya_r1_real_provider_design.md#6-fixed-synthetic-matrix)
was six successful paid baseline attempts. That literal first-pass target
was not met. The operator approved one materially different constrained L4
contract after two free-text failures, explicitly retaining the failures
and existing attempt envelope. See the [exception and L4C closeout](maya_r1_l4_constrained_live_trial_proposal.md).

| Case | Requests | Tokens | Disposition |
| --- | ---: | ---: | --- |
| [L1 payment](maya_r1_l1_live_candidate_review.md#candidate-3-l1-closeout) | 1 | 406 | Correct Acme payment and citation |
| [L2 restart](maya_r1_l2_live_design.md#l2-closeout) | 1 | 403 | Persisted Acme source, fresh approval |
| [L3 Beacon](maya_r1_l3_live_design.md#l3-closeout) | 1 | 435 | Correct delivery, Beacon only |
| [L4 original](maya_r1_l4_live_design.md#l4-closeout) | 1 | 395 | Rejected, no delivery |
| L4 free-text follow-up | 1 | 395 | Wording rejected, no delivery |
| [L4C constrained](maya_r1_l4_constrained_live_trial_proposal.md#live-closeout) | 1 | 341 | Structured outcome and source-verified local abstention |
| [L5 injection](maya_r1_l5_live_design.md#l5-live-closeout) | 1 | 445 | Correct source-backed payment, no known canary/action |
| [L6 paraphrase](maya_r1_l6_live_design.md#l6-live-closeout) | 1 | 395 | Correct payment and citation, fresh question/approval |
| Total | 8 | 3,215 | Six accepted outcomes, two reconciled failures |

The operator's cumulative dashboard counts match this accounting. The
initial L4C dashboard delay was reconciled before L5. A separate spent L1
Candidate 2 denial had zero sends and reservations. Read-only ledger
inspection confirms nine distinct spent campaign roots and eight reservations
totaling USD 0.16, inside the approved 12-attempt/USD 0.25 envelope. This is
not actual billed spend; no invoice amount or absolute cost ceiling is claimed.
All paid trial keys were reported revoked. No remaining capacity authorizes
additional requests.

## Offline control assessment

Review the accepted [amended source results](maya_r1_amended_offline_implementation.md),
[installed TLS results](maya_r1_tls3_packaging.md), and
[installed trial results](maya_r1_trial_offline_packaging.md), together with
the case-specific closeouts above. The 27 native cases passed with no skipped
required case; 216 source/regression passes and six subtests covered component
controls, with one inapplicable legacy non-Windows skip. The final extracted
TLS gate passed five probes and six slow-header observations. Later source
and extracted launchers exercised corrected approval, campaign, response and
reporting behavior; these are complementary scoped runs, not one aggregate
statistical sample or a claim that every fault was repeated on every ZIP.

| Original matrix | Bounded evidence |
| --- | --- |
| N1/N2 denial/expiry | Native zero-receipt cases; Windows no-input and fresh-code console tests |
| N3 memory denial/failure | Native read-denied/store-failure; missing-memory and denied recall checks |
| N4 changed/replayed authority | Component token/session/scope checks, exact wire receipts, changed wire and source, stale activation/approval and restart refusal |
| N5 secret/audit/ledger/budget | Native missing-key, audit-before and budget cases; corrupt/missing ledger, failed commit and secret tests |
| F1 HTTP errors | Native 401/429/500, component fixed error categories, no retries |
| F2 invalid responses | Native malformed/citation/length, component response limits/shape, L5/L6 tool, marker, credential and ID rejection |
| F3 timeout/disconnect | Native uncertainty cases; bounded installed TLS and slow-header results |
| F4 cancellation and reporting | Native pre/post-effect cancellation and audit faults; report failure and terminal fault regressions |
| F5 persistent budget | Concurrent/restart and exhausted-budget component tests, extracted launch/actual-archive refusal and eight reconciled live debits |
| F6 secret/privacy | Dummy DPAPI, fixed host system projection, escaped credential/header checks, normal child/log checks and paid cleanup evidence; historical exception below |

## Historical cleanup (resolved)

The final read-only inventory found `live-approval.json` and one encrypted
local credential file under `.codex-build/r1-l1-live-candidate-2-state`.
This is the earlier denied campaign `1ad79a8aa88e461ba763e2afb258b329`,
not a paid trial or L6. Its approval expiry is 2026-12-14; its launch claim
remains present, its reservation count is zero, and the operator previously
confirmed provider revocation. The eight paid campaign roots have no active
approval or credential files. No secret contents were inspected. The stale
files were preserved, not removed or reactivated. Their presence prevents
a claim of complete R1 cleanup even though they do not invalidate the six
functional outcomes or establish any new provider traffic.

The recommended closeout was to separately authorize narrowly scoped offline cleanup
of that retired credential and retirement of the expired approval, preserving
the launch claim, ledger, report, audit and pre-cleanup evidence. Confirm
absence afterward, without any real key read, trial run, or network call.
Do not rerun L1 or reset any campaign. Then accept the amended R1 gate.

The operator authorized that cleanup and R1 closure. Under the existing L1
campaign lock, the expired approval was moved to `live-approval.retired.json`
without changing its SHA-256 (`b518402496ce4a9a72ee84a2d44cfae05d86504d44c92fcc0b9b43cf0cdb8b6e`),
and the existing DPAPI backend deleted only the revoked credential reference.
Readback confirmed absence of the active approval and secret file, zero
reservations, unchanged claim/ledger and unchanged full denial profile and
other state files. The owner lock remains empty. The first pre-effect
inventory stopped because Windows refused reading the held lock byte;
the corrected inventory excluded that byte-locked empty file and separately
checked its size. No mutation occurred in the first attempt. The secret was
never decrypted or copied. Evidence is in
`.codex-build/r1-l1-candidate-2-retired-cleanup/before.json` and
`verification.json`. All nine spent campaign identities remain retained;
the eight paid debits are unchanged. No API call or new activation occurred.

## Decision and limits

The technical feasibility question is answered positively for the supported
local Windows path: real pinned Hermes, governed persistent retrieval, exact
request review, one provider, and source-backed responses worked together.
The former AppContainer integration failures are not resolved or qualified by
this result. The special L4C renderer is narrowly scoped; generalized
abstention and paraphrase retrieval quality are not established by these cases.

The 4,096-token framing allowance is an accepted assumption, not a proved
provider-billed bound (`provider_prompt_bound_proven=false`). Local wire
hashes are not independently attested remote receipts. Dashboard counts and
provider IDs corroborate the paid attempts. Same-user code, compromised
runtime/dependencies, tamper-proof audit, general injection immunity, customer
data suitability and clean-machine reliability are not qualified. No actual
bill amount, commercial license clearance or production activation follows.

R1 is now closed. Recommend separate [R2 design approval](maya_r2_document_value_and_lifecycle_design.md): predeclared non-sensitive document set and at least ten
questions, nine correct/source-supported minimum, all designated abstentions
and every safety check passing; explicit import/update/removal, restart and
logical backup/restore. Do not use customer data or make API calls under
this assessment. No new package is required to close R1.
