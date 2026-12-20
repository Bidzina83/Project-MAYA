# R1 L4: Proposed Constrained Live Trial

**2026-12-17 | Approved for source adaptation and bounded offline tests only.** The corrected
[offline results](maya_r1_l4_constrained_abstention_design.md#focused-offline-correction)
were accepted. The operator approved the one-time exception for this changed
scope. No build, key setup, activation, or API call is authorized.

## Stop-Rule Decision

Keep both original L4 trials closed as reconciled failures. The stop rule
still prohibits another attempt under their free-text contract. The decision
requested here is a **one-time exception for a materially different contract**:
allow one future live trial of a structured provider outcome followed by a
source-verified local rendering. This is a new R1 evidence item, not a replay,
a relaxation of the old wording rule, or a reset of the attempt budget. Keep
the same provider and model to isolate the contract change.

If the exception is declined, leave constrained L4 accepted offline only and
decide explicitly how to disposition the unmet live criterion in R1. Do not
silently waive it or start L5 under this proposal. If the new live trial is
later approved, allow at most one operator launch and one HTTP attempt. A
denial, expiry, no-send failure, invalid result, or uncertain outcome ends
that authorization. No retry, fallback, or further L4 candidate on this
contract without a new scope or provider decision.

## Frozen Request And Pass Criteria

Use the accepted **1,279-byte** canonical body, SHA-256
`104d89ae9d2d918ce94feab553f29390c28785f596bf5d9ddcbb9340cce540b0`,
and the host instruction SHA-256
`61be60e17c194a9ff7983dd980d0446033bf0cb032ee2ae906fed911d26a1dd8`.
This replaces the old 1,504-byte request for this trial only. Do not change
the tested instruction, add examples, or reuse either old approval.
Destination: `POST https://api.openai.com/v1/chat/completions`; model:
`gpt-5.4-mini-2026-03-17`. The question remains “What is Acme cancellation
fee?” with only the pinned synthetic Acme PO1042 record admitted.

For a pass, the provider must return exactly the reviewed two-field content
object: `outcome: "not_specified"` and `source_ids` containing only the exact
Acme record ID. No free text or extra fields. Maya must independently recheck
the authorized source and its explicit assertion at delivery commitment;
neither a provider signal alone nor a source alone can complete the turn.
Hermes must receive and return the locally rendered, cited abstention:
“Acme PO1042 does not specify a cancellation fee.” Ordinary generated
answers remain on their unchanged path.

Require one fresh approval, one matching reservation and HTTP attempt,
validated response, committed delivery, one matching terminal audit, unchanged
memory, normal Hermes exit, closed listeners, and matching provider usage.
Join the upstream and localhost response digests without storing raw rejected
content. An invalid signal or lost source proof publishes no source-backed
answer. Preserve known effects and validated counts where available; an
unresolved audit or failed report is not a trial pass.

## State And Spend

The reconciled baseline is five requests, 2,034 dashboard tokens, and USD 0.10
in local reservations. Allow at most one new USD 0.02 reservation, for at
most six attempts and USD 0.12 cumulatively within the existing
12-attempt/USD 0.25 envelope. This is not a provider billing cap.

Use a separately versioned default-off artifact with a fresh, disjoint
campaign and read-only memory copy. Pin the archive, manifest, snapshot,
profile, exact request, and all five prior debit records. Reuse accepted
L1–L4 Candidate 1 checks. Independently pin Candidate 2's retained evidence:

| File | SHA-256 |
| --- | --- |
| `l4-attempt.json` | `2fc83e68635b61891c6052d9c224e631a497a85f3fd2751019a3a55e9e270b97` |
| `campaign.sqlite3` | `2e302d492ee35613edcdd02bfcdf46d93e27e60413110bec10f78fa87fb77449` |
| `run/report.json` | `5ed3974bc02d6fb2547d1c6bff7beb314cd2e696ee321f436a147ae69b8b594d` |
| `run/audit.jsonl` | `0813a3282c968edf1af3ffcd16f38d552acb6a98dca646c1870c9cb4776e0d73` |
| `l4-approval.retired.json` | `f7d63d4b31e9e146e5829f780ca7c58b8ad73bf3d0eacc95a1dd25c2b661f94e` |

Join the retired approval, claim, ledger, report and audit for campaign
`89722893ab394d6da01cc6734de1210c`: one send, wording rejection, no delivery,
395 tokens. Require no active prior approval or ledger sidecars; never
modify spent state. Missing or contradictory evidence blocks launch.

## Separate Authorizations

1. Approve the stop-rule exception and this trial scope. Separately approve
   source adaptation and bounded offline verification. Keep the rehearsal
   entry offline-only; any future live-capable entry must use the existing
   governed transport and require the new profile and campaign binding.
2. After source review and separate build approval, qualify the exact
   extraction offline: five-debit binding, pristine campaign, default-off
   refusal, changed-request and stale-approval refusal, source and response
   checks, diagnostics under write faults, and unchanged ordinary answers.
3. Reconfirm Maya L1, dated model, enforced USD 1 project limit, usage
   baseline, billing and retention, and the full new wire. Approve a fresh
   restricted key separately from one live launch. Require short-lived
   activation and a fresh one-use console code bound to the exact request,
   with approval expiry and cancellation checked at send time.
4. After any outcome, retire activation, verify local cleanup and provider
   key revocation, preserve the campaign, and reconcile usage. A pass
   qualifies only this synthetic provider-signal and local-rendering path;
   it does not qualify general document reasoning, L5, or production.

## Source Adaptation

The separate `L4C` source launcher uses the existing governed transport and
fresh console code. It verifies the independently pinned archive and extracted
manifest, the exact Acme snapshot and profile, and the five reconciled debits.
The rehearsal profile still refuses live transport. The launcher checks the
independently pinned descriptor and disjoint campaign scope before taking
ownership. It then writes the launch receipt under the campaign lock before
checking the archive, snapshot, debits, ledger, or activation. A no-send
failure does not restore that launch. Default-off and unbound invocations are
refused before taking campaign ownership. Verify and provision do not spend a
launch. Cleanup remains available for a consumed campaign.

Both launch and cleanup exclude the five debited campaigns and the earlier
denied L1 Candidate 2, by campaign ID and state-root overlap. The descriptor
names that earlier root as `l1_denied_state`, the canonical sibling of the
successful L1 state root. It is protected but adds no provider debit.
Source rehearsal does not qualify an extracted L4C artifact or live provider use.

The source gate recorded 37 binding and launch checks, eight native Hermes
loopback cases (seven via L4C and one ordinary payment control), six invalid
outcome checks, and 121 source/context regression tests with six subtests.
See `.codex-build/r1-l4-constrained-launch-source-3/` for the binding,
scenario and preservation receipts. Two earlier harness stops are retained:
an import from the historical extraction and an assertion that expected the
wrong refusal label. Neither reached a native trial turn. Packaging requires
separate approval after source and evidence review.

The focused source correction passed 72 binding and launch checks, the eight
Hermes cases and six invalid-outcome checks again, and 32 targeted regressions
with six passing subtests. A missing archive spent the launch without a turn
claim or reservation. After the test substituted verified artifact inputs,
the same launch was refused before artifact I/O. The before/after inventories
matched for all retained spent campaigns and artifacts. Evidence is in
`.codex-build/r1-l4-constrained-launch-correction/`. No new artifact,
credential, activation, or provider request was created.

## Default-Off Candidate 1

The operator approved one internal default-off build and extracted verification,
with no key setup, activation, or provider calls.

- Archive: `.codex-build/maya-r1-l4-constrained-default-off-1/Maya-R1-L4-Constrained-Default-Off-1.zip`
- Archive SHA-256: `236c7d7847896bc3b0bec4153be6b64b14547bb112a3e5a0ca7b733cce3b9ef2`
- Manifest SHA-256: `ff6777daa7341f83f1db1ab800877610514de1c86d5e0cef1724bf3d57dcd47d`
- Binding SHA-256: `545b202c63b8da03e8957853634fdec0e2b52e3fea83743dfa62f6bfa0dcbe2b`
- Verification: `.codex-build/maya-r1-l4-constrained-default-off-1-checks/verification.json`

The exact extraction passed 43 launcher checks, eight Hermes loopback cases,
and six invalid-outcome checks. Run and cleanup refused the six prior campaign
IDs and their actual roots and descendants. The restart probe temporarily moved
the actual ZIP, consumed the launch without a reservation, restored and verified
the same ZIP, then confirmed that restart was refused. The consumed test state
was kept as evidence; the untouched candidate state was put back and verified
with zero reservations. Dependencies and licensing notices were unchanged.
This is bounded offline evidence for artifact review, not live approval.

## Live Closeout

On 2026-12-17 the separately authorized Candidate 1 launch completed the
constrained Acme trial. The operator accepted L4C as a bounded success.
One fresh approval, one reservation, one HTTP attempt, committed delivery,
and one completed terminal audit matched the frozen request. Maya verified
the Acme record and rendered the cited abstention locally. Hermes exited
naturally, listeners closed, and the memory hashes were unchanged.
Provision, run, and cleanup each exited 0. The local credential was removed,
activation was retired, and the operator confirmed provider-key revocation.

The provider response reported 284 input and 57 output tokens (341 total).
Maya L1 Analytics Overview showed six requests and 2,318 tokens, up from
five requests and 2,034 tokens. The request count reconciles; the Overview
delta matches the reported input count, but the 57 output tokens were not
independently reconciled in the dashboard. A later dashboard update is an
operator expectation, not verified evidence. Provider request ID:
`req_c12d3be673844c8c83dc9f6d4f5a64ed`.

Preserve the spent campaign `451a151297ac47fe8fe9a27e890c5aa7`, its
report, audit, ledger, and retired approval, and both earlier spent L4
campaigns. Do not retry. This closeout qualifies only the synthetic
constrained abstention path and does not authorize L5 or production use.

On 2026-12-18, before L5 key approval, the operator confirmed six requests
and 2,375 dashboard tokens. This reconciled the outstanding 57-token
difference. The historical 2,318-token observation remains as recorded.
