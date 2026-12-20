# R1 L2: Offline Restart Design

**2026-12-14 | Bounded offline rehearsal passed and accepted.**
The user approved the offline harness and rehearsal only. No package build,
activation, real credential setup or provider request is authorized here.
[L1 is closed as a bounded success](maya_r1_l1_live_candidate_review.md#candidate-3-l1-closeout).
L2 is a different qualification case, not an L1 retry.

## Question And Existing Evidence

Can a fresh Maya host and native Hermes child retrieve the same authorized Acme
PO1042 record from L1's persisted business memory, rebuild the same request,
and require a new approval even though the request bytes match?

The earlier offline `payment_restart` case in
`scripts/accept_maya_r1_offline.py` already used separate host processes and
reopened a shared synthetic database. It did not start from the actual
Candidate 3 L1 memory or prove separation from its spent campaign. Candidate 3's
launcher opens memory read-only during a turn, but its `initialize` action
**seeds** a new fixture and its `run` claims the L1 campaign. Neither action
should be used for L2. Reuse the existing Retriever, Hermes MemoryProvider,
policy gateway, final-wire review, and guarded IPv4-loopback TLS fixture.
Do not add a second memory database format, authorization gateway or runtime.

## Rehearsal Design

1. **Recover the persisted input, not the old execution state.** Use Candidate
   3's saved L1 claim only to locate the completed profile. Capture the closed
   SQLite database and record manifest (`business.sqlite3` and `records.json`),
   with any durable WAL data, into a new disposable offline workspace. Verify
   that the original host is stopped and the snapshot is stable. Open SQLite
   only on the copy, verify integrity and complete logical records, and stop if
   a consistent capture cannot be established. Do not copy any credential,
   campaign ledger, claim, activation, session, old answer, or Hermes state.
   Do not call seed/import or reconstruct rows from source text. Hash the L1
   inputs and preserve both L1 campaigns and their evidence unchanged.
2. **Reopen in an independent process.** Launch a new host process with bundled
   Python and a new native Hermes child from the verified Candidate 3 extraction.
   Record fresh process identities, session and turn; no OS reboot is required
   for this application-restart test. Use an empty Hermes home and the copied
   store read-only. Run the same fixed question and normal governed search and
   recall. Require Acme's stable source ID and content hash, `acme.txt`, and
   provenance to match L1. Compare the full logical record inventory before
   and after, not just the count or SQLite file size.
3. **Separate memory from authority.** Use a new disposable offline campaign
   per scenario with an empty ledger and no external transport. Bind review
   to the new host session, turn, exact bytes, destination and deadline.
   Before fresh approval, require zero reservations, HTTP attempts and
   loopback receipts. Never use the L1 approval or ledger to authorize even an
   offline send. Keep any replay inputs in isolated test context, never an
   active approval file. Guard parent and child network paths; use only IPv4
   loopback, disposable TLS trust and a dummy fixture credential, with no
   public DNS, provider access, or positive live-launch path.

## Acceptance Matrix

| Case | Required result |
| --- | --- |
| Restart and approve | Native retrieval and policy checks precede the new prompt. The 1,502-byte canonical body equals L1 SHA-256 `8217947f9c2268ce63f0487ecd7e3d1c7e1a2270643ffcd96d7a3a151e2fd832`. Only after fresh approval: exactly one reservation, dispatch, HTTP attempt and matching loopback receipt. Deliver the fixture's 30-day answer citing Acme PO1042. |
| Restart and deny or expire | Separate denial and no-input expiry cases. Same authorized retrieval, distinct terminal reason per case, zero reservations, dispatches, HTTP attempts, receipts or delivery. Use the gate's actual 30-second deadline; do not extend it to the displayed 31 seconds. |
| Old authority rejected | Exercise both boundaries: the old L1 activation/claim and campaign cannot authorize the new run; an earlier turn's approval cannot satisfy this turn despite identical wire bytes. Require rejection before effect, zero reservations/sends, and no old campaign mutation. Do not rewrite the old record to make it look current. |
| Persisted memory missing or no longer authorized | In disposable copies, remove the required record or deny its policy; run separate cases. Fail without reimport, fallback, approval of incomplete context, reservation, send or answer. |

Acme source ID:
`business:6a6b5dd21200129f37bfef4cdb212be352fde39bb75f99d576d15c8d485f2d74:0`.
The source hash is the hex digest in that ID. A loopback fixture response is
evidence of wiring, not a second real-provider result. No customer data,
production qualification, or stronger trust boundary follows.

Retain the before/after artifact and state inventory, process identities and
exit status, redacted approval/audit events, per-case counters, fixture
receipts and terminal reports. Require one matching terminal outcome per
started turn, owned child exit, closed listeners, no dummy credential left,
and byte-for-byte preservation of the spent claims and ledgers. Any failure
preserves evidence and stops the gate. After at most one separately reviewed
evidence-driven correction, stop for a scope/runtime decision rather than
repeat diagnostics.

## Decision

The user accepted the bounded results and requested the
[live L2 design](maya_r1_l2_live_design.md). It is a design checkpoint only:
no build, provider key, activation, live request, or L3-L6 case is authorized.

## Rehearsal Evidence

`scripts/check_r1_l2_restart.py` ran against the exact installed Candidate 3
payload in six independent Windows host processes with six native Hermes
children. The harness copied the verified L1 SQLite database, zero-length WAL
and record manifest. It did not run L1 initialize, seed or import. The original
profile, both spent campaigns, both ZIPs and the Candidate 3 extraction matched
their before/after hashes. See
`.codex-build/r1-l2-restart-20261214-verified/verification.json` and
`preservation.json` in that directory, along with per-case reports and audits.

- Fresh test approval: retrieved the same authorized source and context,
  matched the complete 1,502-byte wire hash, and produced exactly one
  reservation, HTTP attempt and validated TLS loopback receipt. The synthetic
  fixture's 30-day answer cited the same Acme record and provenance.
- Denial, 30-second gate expiry and stale test approval: no reservations,
  dispatches, HTTP attempts, receipts or delivery. The stale case used the
  prior rehearsal approval binding and identical bytes, but a different
  session and turn; the test reviewer rejected the binding rather than
  treating matching bytes as authority.
- Missing and policy-denied recall: failed before review with zero sends.
- Direct validator checks: the retired L1 activation was rejected against a
  fresh test binding even inside the original validity window; the spent
  path and descriptor were rejected. No live launcher was invoked.

Each case kept the logical memory inventory unchanged during the turn, wrote
one terminal audit, exited Hermes normally, closed its listeners and removed
its local dummy secret. These are fixture results, not provider response or
interactive live approval evidence. An initial preflight stopped before
copying memory because timed Windows loopback connect reported would-block
for the old closed listener. The corrected harness required the explicit
connection-refused result from a blocking loopback probe. No runtime or
timing-policy changes, package build, real key or provider call were involved.
