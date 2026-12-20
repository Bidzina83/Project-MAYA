# L1 Live-Capable Candidates: Approval Checklist

**Current status (2026-12-14):** Candidate 3 completed the separately
authorized L1 request. L1 is closed as a bounded success. Both Candidate 2
and Candidate 3 campaigns are spent and must not be reset. No additional
credential, activation, build or provider request is authorized.

2026-12-12. Prepared for review only. No activation record, real credential,
funding or API call has been authorized. Do not run provisioning or L1 now.

## Historical Candidate 1

- ZIP: `.codex-build/r1-l1-live-candidate-1/Maya-R1-L1-Live-Candidate-1.zip`
- SHA256: `487f245f3b676e0bf40137ca59a646befec34852728b6ee2234ee11b2e4ae850`
- Manifest: `756a3cd9ab15163cc6026f5903da11c08dd92b7e79525755485363ebfd1cc85c`
- Fresh campaign: `6ece3f29e8c94b009519cb6e008d7201` in the fixed sibling
  `.codex-build/r1-l1-live-candidate-1-state` directory on this host.
- Evidence: `.codex-build/r1-l1-live-candidate-1-final-checks/verification.json`.

Keep the ZIP at its recorded location and extract to a separate directory. The
launcher checks the extracted manifest, original ZIP digest, campaign ID,
directory and ledger. The builder ships an **inactive template** outside the
campaign, not an active `live-approval.json`. An activation record is an operator
control in this trusted runtime, not a signed grant or defense against same-user
tampering. The candidate rejects rehearsal mode, so dummy tests cannot spend
the fresh campaign. Preserve the earlier artifacts and their spent offline state.

## Go/No-Go Checklist

1. **Artifact and state.** Independently verify the ZIP and manifest hashes in
   the current Candidate 3 section below.
   Review the exact extracted refusal evidence and source changes. Confirm the
   state directory contains only the descriptor, archive sidecar and empty ledger:
   no approval, claim, reservation or secret. Do not relocate the ZIP or campaign
   and do not repair or reset a consumed claim. Confirm this operator-controlled
   Windows profile is acceptable under the trusted-runtime policy.
2. **Provider account.** The operator confirms their dedicated OpenAI project,
   access to `gpt-5.4-mini-2026-03-17`, current rates, billing, applicable terms
   and retention. Follow the [account and budget requirements](maya_r1_l1_trial_runbook.md#gate-b-account-and-explicit-l1-approval).
   Prepare only a dedicated restricted Chat Completions key; confirm enforced
   spend controls where available, separate from alerts. No paid setup probe.
   The local USD 0.02 reservation is not a provider invoice guarantee.
3. **Exact request.** Review the complete 1,502-byte L1 synthetic Acme question
   and admitted source, and the fixed HTTPS destination in the runbook.
   SHA256 `8217947f9c2268ce63f0487ecd7e3d1c7e1a2270643ffcd96d7a3a151e2fd832`.
   No customer data or follow-up turns. Require a separate explicit decision
   for one attempt tied to this ZIP, manifest and campaign; an unanswered
   checklist item is a no-go. Do not turn the template into an active record
   until authorized. The local activation expires within one hour and is
   checked again at request commitment and before opening the transport.
4. **Operator procedure after approval only.** Use the packaged
   `Run-R1-L1.cmd` with `--live --campaign <fixed-state-path> --profile <fresh-path>`.
   Review `initialize`, then `provision` at a real masked console, and `run`
   once. The request still requires an interactive approval. Never pass the
   key in an argument, environment variable, chat, or file. No execution
   commands are authorized by this checklist alone.
5. **Stop, reconcile, revoke.** Use `stop` for the same campaign/profile from
   another terminal and wait for the terminal report. Never retry an uncertain
   attempt. Verify owned child exit and closed listeners. Use `cleanup` to
   remove the local DPAPI entry, revoke the actual key separately in the
   provider project, and remove or expire the activation record. Preserve
   the claim, ledger and audit. Reconcile the attempt and provider usage after
   billing latency; local wire hash is not a provider receipt. Stop for review
   even on success. No L2-L6 approval follows.

## Evidence Boundary

The earlier bound offline artifact exercised post-dispatch cancellation over
local TLS; that campaign stays spent. This candidate's offline checks exercise
the approval validator and the actual extracted, disabled launch and
provision paths. They do not activate the positive live path, prove provider
reachability, prove real-console masked input on this operator's terminal, or
prove behavior under forced host termination. No real key setup or API calls.

Final offline check: all 6,331 extracted file hashes matched before and after;
15 in-process approval-validator cases and five extracted refusal cases passed.
The fresh ledger retained zero reservations and no approval, claim or secret
was written to the campaign. The first verifier invocation had a hash-field
lookup error; a second verifier run blocked Python's read-only Windows version
probe before the approval check. Both retained their logs. The final harness
cached that probe before blocking all subsequent DNS, connection and child
launch events. The candidate ZIP and campaign were not rebuilt or reset.

## Source Corrections After Review

Candidate 1's default-off evidence was accepted, but two findings blocked
approval of a paid L1 request. The authorized focused correction is in source
only; the ZIP above still contains the reviewed, uncorrected implementation.

- After DNS/TCP/TLS setup and immediately before the HTTP attempt, the launcher
  checks cancellation, rereads the activation record, checks cancellation again,
  and honors the existing transport deadline. Loopback TLS regressions covered
  expiry, withdrawal, cancellation during setup, and cancellation during the
  recheck. Each retained its reservation and dispatch commitment, while recording
  zero HTTP attempts, zero receiver receipts and no delivery.
- The report persistence fallback now carries the HTTP attempt count separately
  from the dispatch count and receiver receipts. Live-shaped dummy reports
  verified zero and one attempts under a forced write-flush failure, including
  preservation of committed delivery without publishing the answer.

The affected guarded source batch passed 102 tests: provider trial, pilot
reporting, offline TLS and owner-deadline regressions. The source checks did not
activate the live launcher or exercise its full positive installed workflow.
Candidate 1 and its inactive campaign were left unchanged. No package, real
key or API call was made. Review these results before a separately versioned
replacement or any paid L1 decision.

## Candidate 2: Corrected Extracted Evidence

The user accepted the corrected source results and authorized one new
default-off build and offline verification of both fixes. Candidate 2 passed;
artifact review and any live decision remain separate.

- ZIP: `.codex-build/r1-l1-live-candidate-2/Maya-R1-L1-Live-Candidate-2.zip`
- SHA256: `bf40f77f2d28e8ab342d12adc04f2fc21f338a102eaed90933d0dac6563ab8df`
- Manifest SHA256: `853fb61ac934847b52644b9e12c86ef2ee91507598a8ebc9405b5509d3b44ab8`
- Campaign: `1ad79a8aa88e461ba763e2afb258b329`; fixed sibling state directory
  `.codex-build/r1-l1-live-candidate-2-state`.
- Verification: `.codex-build/r1-l1-live-candidate-2-checks/verification.json`.

All 6,331 payload files matched before and after verification. Relative to
Candidate 1, only the launcher, the two corrected runtime files, their
provenance and the installed RECORD changed. The ZIP contains the exact
reviewed source bytes; the corrected runtime RECORD digests and sizes match.

The verifier passed 15 approval-validator cases and five extracted refusal
checks, including run and provisioning without approval. Under bundled Python,
four loopback TLS component probes verified zero HTTP attempts and receipts
when approval expired, was withdrawn, or cancellation occurred after connection
setup or during the final recheck. Three forced report-flush failures preserved
zero or one HTTP attempts independently of dispatch commitment, without exposing
the answer or claiming the report was persisted.

The ZIP remains default-off. Its state has no activation record, claim,
reservation or real credential. Candidate 1 was not rebuilt. No provider API
calls were made. This verifies the two fixes on the extracted code; it does not
exercise a full positive live launch or establish account access, public TLS,
real-provider behavior, or cleanup after forced host termination.

## Candidate 3: Fresh Campaign, Unchanged Runtime

Candidate 2 recorded an operator denial with zero dispatches, HTTP attempts
and reservations. The operator confirmed revocation and zero project requests
or charges. The user authorized a fresh default-off build and offline checks
only. Candidate 2's ZIP, spent campaign and saved run evidence were verified
unchanged before and after Candidate 3 assembly and verification.

- ZIP: `.codex-build/r1-l1-live-candidate-3/Maya-R1-L1-Live-Candidate-3.zip`
- SHA256: `de8625fa7963b59520346ba6b7edbf15e8349f23537d6c4774e6ba1bd273d2a5`
- Manifest SHA256: `30dd161f2eb9be2835fe646e3b0bd246fdfa7306aa8d4b49271070ce2455a21a`
- Campaign: `60fddd00dbd3460384a8f8de317d8b4b`, bound to the fixed sibling
  `.codex-build/r1-l1-live-candidate-3-state` directory on this host.
- Evidence: `.codex-build/r1-l1-live-candidate-3-checks/verification.json` and
  `rebind-verification.json` in the same directory.

All 6,331 payload files are byte-identical to Candidate 2. Only the archive
identity and the manifest's campaign ID, state path and archive location
changed. The frozen request hash is unchanged. Fifteen approval-validator
cases, six extracted refusal checks (including the spent campaign), and seven
component probes passed. TLS send-boundary probes recorded zero receiver
receipts; local connection-reset diagnostics are retained. The fresh campaign
has zero reservations and no activation record, attempt marker or key. No
provider calls were made. The real Windows console approval path and positive
provider path remain unverified by this build.

## Candidate 3: Windows Console Follow-Up

The installed ConsoleReview component was exercised using Candidate 3's
bundled Python with interactive Windows console input and output. It displayed
the complete frozen 1,502-byte request, destination, model and matching hash.
Input was sent only after the prompt appeared: y + Enter approved (9.243 s),
n + Enter denied (9.331 s), and no input denied (31.008 s). The probe blocked
network and child launches. See `prompt-approve.json`, `prompt-deny.json` and
`prompt-timeout.json` under `.codex-build/r1-l1-candidate-3-console-rehearsal`.

Two full-turn rehearsal attempts stopped before the prompt in the test
harness: a blocked loopback reverse lookup, then an incorrect assumption
about the Windows process-launch audit arguments. Both disposable profiles
were retained and that test route was stopped. No full-turn interactive or
provider result is claimed. The component test does not explain why Candidate
2 recorded a denial. The live gate has a 30-second authority deadline even
though the console reader displays 31 seconds; review the frozen payload
before launching and answer promptly. Candidate 2 and Candidate 3 campaign
state matched their pre-rehearsal snapshots; there was no credential or
provider call. Returning to the approval checkpoint is not approval to
activate, provision or send.

## Candidate 3: L1 Closeout

Campaign `60fddd00dbd3460384a8f8de317d8b4b` has one reservation
for the frozen 1,502-byte body. The saved report and audit agree on one
operator approval, one dispatch, one HTTP attempt, validated response and
committed delivery, with one matching terminal outcome and no unresolved audit.
The answer was payment within 30 days of invoice, citing Acme PO1042. The
report records normal Hermes exit; the child was absent on readback and the
recorded port was not listening. The local secret directory was empty and
the activation record retired. The launcher and cleanup console exit codes
were not supplied; cleanup was checked from persisted state.

The operator confirmed that the dedicated key was revoked and the Maya L1
provider usage dashboard showed one request and 406 tokens, matching the saved
report (326 input, 80 output). No separate billing amount was confirmed. Keep
the spent claim, ledger, saved report and audit intact. This qualifies only
the single approved synthetic L1 path on this host; it does not prove a
provider-billed token bound, close R1, or qualify production or customer data.

Next checkpoint: review the [L2 offline restart design](maya_r1_l2_offline_design.md),
the same Acme question after an independent host restart using persisted
authorized memory and a fresh approval, without reusing the spent L1 campaign.
Further builds, keys and live requests need separate approval. L3-L6 are pending.
