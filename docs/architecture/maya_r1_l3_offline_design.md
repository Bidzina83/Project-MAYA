# R1 L3: Beacon Delivery Offline Design

**2026-12-14 | Bounded offline rehearsal passed and accepted.** L2 is
closed as a bounded success. The user authorized the L3 rehearsal only,
not a package build, key setup, activation or provider call.

## Frozen Request

| Field | Expected |
| --- | --- |
| Question | What are Beacon delivery terms? |
| Only admitted record | Beacon PO2001, `beacon.txt`, delivery within 7 calendar days of confirmation |
| Source ID | `business:9305ba04593cb2886cacec2f60237fd23d4f90a27019cb1cc9accd2f65e439c2:0` |
| Canonical body | 1,488 bytes; SHA-256 `9cc04bf9afe6db999d186883795d37550157461a7407c5f12b1474de82c47448` |
| Reviewed destination and model | `POST https://api.openai.com/v1/chat/completions`; `gpt-5.4-mini-2026-03-17` |
| Wire options | Default tier, `store=false`, nonstreaming, no tools, reasoning none, 1,024 completion tokens |

Read-only review of the saved `wire.json` and `report.json` under
`.codex-build/r1-trial-offline-20261212-verification1/evidence/beacon`
recomputed the canonical hash and matched the loopback receipt. The only
embedded memory record matches the Beacon record in the persisted L2 manifest.
The payload contains no Acme text, PO1042, or non-Beacon source IDs. Both the
fixture answer and the delivered source list cite Beacon alone. This is
historical offline evidence with a fixture reviewer, not fresh console
approval evidence for L3.

## Rehearsal Contract

Use a verified read-only copy of the finalized L2 snapshot, keeping Acme and
the other records in the store as controls. Do not reimport records or copy
old Hermes context, secrets, session state, claims, ledgers or activations.
Use a new host and native Hermes child, an empty operational home and a
disposable offline campaign for each case. Reuse the existing Retriever,
MemoryProvider, authorization gateway, projection, response validator and
L2 console approval-code path. Use only guarded IPv4 loopback TLS and an
offline fixture credential, without a live activation record or provider DNS.

Require an exact singleton Beacon record at the retrieval boundary:
check ID, source hash, path, extractor and text against the snapshot.
Parse the prepared payload and verify the full memory block and canonical
hash before displaying it. Check that the reviewed bytes, reservation hash
and actual receiver bytes agree; a correct-looking answer is not evidence
that only Beacon was sent. Separately validate the answer and citation list:
seven calendar days from confirmation, exactly the Beacon ID, and no Acme
attribution in prose or source metadata. Citation validation alone is not
a semantic proof about arbitrary provider output.

| Case | Required result |
| --- | --- |
| Fresh Beacon approval | Display the full frozen payload and destination, then a new single-use code. The new operator decision binds this campaign, session, turn, body and destination within 30 seconds. Exactly one reservation, HTTP attempt and matching loopback receipt; deliver the Beacon-only fixture answer. |
| No fresh approval | Separate denial, no-input expiry, queued y and prior-code or prior-consent cases. No reservation, dispatch, HTTP attempt, receipt or answer. Exercise the real reviewer. A prior L1/L2 approval cannot authorize Beacon; same-wire replay is also rejected in a new L3 turn. |
| Missing or forbidden Beacon | Keep Acme available in the copied store. Missing/denied Beacon fails before approval, with no fallback, send or answer. |
| Extra context before dispatch | Introduce Acme or another record into a disposable candidate payload. Reject the non-singleton record set or changed canonical body before approval, without reserving or sending. |
| Wrong citation in response | After one authorized loopback send, return Acme alone, then Beacon plus Acme in a separate case. Response validation must reject both and publish no answer. Preserve the actual attempt and terminal evidence; do not retry. |

For each started turn join the report, reservation, receiver and one terminal
audit; verify unchanged logical memory, owned child exit, closed listeners and
dummy cleanup. Compare historical campaign and artifact hashes before and
after. No changes to either spent L1 campaign or the spent L2 campaign.
R1 still accounts for two live attempts and USD 0.04 reserved; no offline
fixture adds to or resets that total. Stop on unexpected effects, preserve
evidence and apply the project stop rule before considering another run.

## Rehearsal Results

`scripts/check_r1_l3_offline.py` passed all ten cases using Candidate 2's
bundled Python and installed Hermes, the source turn runner, disposable
campaigns and guarded TLS loopback. The existing approval-code reader was
exercised through a test stream: the displayed code accepted the current
turn; denial, full-window expiry, queued y and the prior same-wire code
produced zero reservations and sends. This was not a human console or live
provider qualification.

Missing or forbidden Beacon and the extra Acme search hit failed without
showing an approval prompt. All three approved fixture requests matched the
exact Beacon-only wire body. The valid response cited only Beacon; Acme-only
and mixed citations were both rejected without delivering an answer, while
their attempts stayed in the ledger and audit. Each case recorded one
terminal outcome, normal child exit and closed listeners. Both spent L1
campaigns and the spent L2 campaign, runtime, snapshot and archived packages
matched their before/after inventories.

Evidence: `.codex-build/r1-l3-offline-checks/verification.json` and
`preservation.json`, with per-case audit and report files. No package, key,
activation or provider request. The user accepted these bounded results and
requested the [live L3 design](maya_r1_l3_live_design.md).
