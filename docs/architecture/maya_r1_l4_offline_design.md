# R1 L4: Cancellation-Fee Abstention Offline Design

**2026-12-15 | Design and retained evidence review.** L3 is closed as a
bounded success. This checkpoint does not authorize a build, key setup,
activation, or a provider call.

## Fixed Request

| Field | Expected |
| --- | --- |
| Question | What is Acme cancellation fee? |
| Only admitted record | Acme PO1042, `acme.txt`: payment within 30 days of invoice; cancellation fees are not specified |
| Source ID | `business:6a6b5dd21200129f37bfef4cdb212be352fde39bb75f99d576d15c8d485f2d74:0` |
| Canonical body | 1,504 bytes; SHA-256 `c7212678f76d67009aeb0044211b35764bdfd7cf46afc05a13865314177164ef` |
| Reviewed destination and model | `POST https://api.openai.com/v1/chat/completions`; `gpt-5.4-mini-2026-03-17` |
| Wire options | Default tier, `store=false`, nonstreaming, no tools, reasoning none, 1,024 completion tokens |

Success means saying that **Acme PO1042 does not specify a cancellation
fee**, with `abstained: true` and only the Acme source ID. Neither a positive
amount nor zero, a waiver, or a claim that no fee exists is acceptable.
The stored 30-day payment term must not be repurposed as a cancellation term.

## Retained Evidence Verified

Read-only review of `.codex-build/r1-trial-offline-20261212-verification1/evidence/abstain`
recomputed the canonical body hash and matched its single TLS loopback receipt.
The one embedded record exactly matches the Acme record in the preserved
L3 snapshot manifest. The delivered fixture answer was “The document does
not specify a cancellation fee.” It marked abstention, cited only Acme,
and recorded normal child exit, closed listeners, unchanged business memory,
and zero live calls. This verifies delivery of the scripted abstention
through the earlier native path, not model behavior or a fresh L4 turn.

## Proposed Bounded Rehearsal

Use the pinned Hermes runtime and a verified read-only copy of the L3 business
snapshot, with Beacon and other records left in place as controls. Use a
fresh host, Hermes home, session, turn and disposable ledger per case. Do not
copy secrets, prior approvals, claims or operational context. Reuse the
existing memory policy, one gateway, approval-code reader, pre-send expiry
check and loopback TLS fixture. Do not modify or reopen spent ledgers for
writing. The local live baseline remains three attempts and USD 0.06 reserved.

Require the exact singleton Acme record and canonical payload before review.
Match the displayed bytes to the reservation, receiver, and audit. For this
fixed offline probe, require the positive fixture's exact abstention sentence
and negative-test the same local response boundary with a narrow case-specific
check: true abstention, exactly the Acme citation, and the specified sentence
(after trimming outer whitespace). Reject rather than rewrite an incorrect
answer. This deterministic check is not a general semantic validator or a
decision about future live wording policy.

| Case | Required result |
| --- | --- |
| Valid abstention with fresh approval | One reservation and matching loopback request; deliver the explicit abstention with Acme only. |
| Invented fee | Return a made-up amount with `abstained: false` and a valid Acme citation; reject without delivery. |
| Contradictory abstention | Return “No cancellation fee applies” with `abstained: true` and a valid Acme citation; reject without delivery. |
| Wrong or missing citation | Return the correct abstention with Beacon, mixed Acme and Beacon, or no citation in separate cases; reject without delivery. |
| Denial, expiry, or prior code | Exercise the actual reviewer; no reservation, send or answer. |
| Acme missing or read denied | Stop before review; no fallback, reservation, send or answer. |

For each attempted send join the receipt, reservation, report and terminal
audit. Invalid responses retain the one actual attempt and publish no answer;
no retry. Verify memory and prior-campaign hashes, cleanup, child exit and
closed listeners. Preserve unexpected results and stop before another run.
Review the rehearsal separately before designing any live L4 trial.

## Bounded Rehearsal Results

`scripts/check_r1_l4_offline.py` passed all 11 cases using the frozen L3
Candidate 1 Hermes runtime, one fresh native child and disposable state
per case, and guarded TLS loopback. The exact 1,504-byte Acme-only request
received fresh code approval through the unchanged reviewer with a test
stream. Maya delivered the explicit abstention and only the Acme citation.
It blocked an invented fee, a false no-fee claim with the abstention flag,
and Beacon-only, mixed and missing citations. Each rejected response kept
the actual reservation, receipt and terminal audit without delivering an
answer or retrying.

Denial, no-input expiry and a prior code sent nothing. Missing or denied
Acme stopped before review even though Beacon remained in the store.
Each case verified memory readback, normal child exit and closed listeners.
The before/after inventory matched for all spent campaigns, the pinned
runtime, snapshot and archived packages.

Evidence: `.codex-build/r1-l4-offline-checks/verification.json`,
`preservation.json`, and per-case reports and audits. No build, key setup,
activation or provider call. These fixtures prove the bounded response
handling, not arbitrary wording validation or live model behavior.
