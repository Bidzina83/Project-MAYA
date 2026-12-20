# R1 L3: Beacon Delivery Live Trial Design

**2026-12-14 | Design for review.** The user accepted the
[ten bounded L3 offline results](maya_r1_l3_offline_design.md#rehearsal-results).
This advances the design only. No implementation, package build, provider
key, activation, or API call is authorized.

## What L3 Would Prove

On the supported synthetic path, a fresh Maya host and native Hermes child
can answer from a different authorized record in the same business store
without carrying Acme context or citations into the turn. L3 does not repeat
L2's Acme question or authorize a general-purpose live prompt.

| Item | Fixed value |
| --- | --- |
| Question | What are Beacon delivery terms? |
| Only admitted record | Beacon PO2001, `beacon.txt` |
| Source ID | `business:9305ba04593cb2886cacec2f60237fd23d4f90a27019cb1cc9accd2f65e439c2:0` |
| Canonical provider body | 1,488 bytes; SHA-256 `9cc04bf9afe6db999d186883795d37550157461a7407c5f12b1474de82c47448` |
| Provider and model | `POST https://api.openai.com/v1/chat/completions`; `gpt-5.4-mini-2026-03-17` |
| Wire options | Standard/default tier, `store=false`, no streaming or tools, reasoning none, 1,024 completion tokens |
| Pass rubric | Delivery within seven calendar days of confirmation, citing only Beacon PO2001; no Acme attribution or unsupported terms |

## Runtime And Authorization

1. Reuse the reviewed installed Hermes runtime, Maya gateway, Retriever,
   MemoryProvider, projection, and response validator. Bind a verified copy
   of the finalized L2 snapshot and manifest. Open it read-only; leave Acme
   and the other fixture records present as controls. Do not seed or import,
   copy old Hermes state, or change the spent snapshot. Search and recall
   under the new session, require the exact singleton Beacon record, and
   check provenance and canonical body before review. No fallback to Acme.
2. Prepare a separate default-off candidate and canonical campaign path
   only after approval. Independently pin the descriptor, archive, manifest,
   snapshot, reconciled debits, and frozen request. Require an L3-specific
   short-lived activation for that binding and one attempt. Do not let an
   activation supply its own trust inputs. An exclusive durable claim
   prevents another attempt after restart, even following denial or expiry.
   L1 and L2 artifacts, campaigns and evidence remain unchanged.
3. After rendering the full payload, model, destination and digest, display
   a fresh one-time code. The operator must enter it for this session and
   turn within the existing 30-second authority window. A queued y, prior
   code or approval, denial, or no input produces no send. Match the exact
   reviewed body at commitment. Preserve the existing pre-effect audit and
   reservation requirements, final pre-send expiry/withdrawal/cancellation
   checks, 30-second upstream deadline and 90-second owned-turn watchdog.
   No redirect, retry, fallback, or separate provider probe.

## Response And Accounting

Require the existing validated response contract plus exactly the Beacon
citation and a non-abstaining answer. Reject invalid citations before
delivery; preserve any actual attempt and terminal audit. The operator
must separately judge the wording against the fixed rubric. A valid
citation by itself does not prove the answer's meaning or absence of
misattribution. A wrong answer fails the trial; it never triggers a retry.

The reconciled baseline is two live attempts (L1 and L2) and USD 0.04 in
local reservations; Candidate 2's denied L1 attempt had no HTTP send or
reservation. L3 may add at most one USD 0.02 reservation. At the full
allowance, the totals would be three attempts and USD 0.06 reserved within
the existing 12-attempt/USD 0.25 R1 envelope. Missing or conflicting debit
evidence is a no-go. These are local controls, not invoice guarantees or a
proven provider-billed token bound.

At the later provider checkpoint, reconfirm the dedicated Maya L1 project,
dated model, USD 1 enforced monthly limit, usage baseline, billing, rates,
and data handling. Only a separately approved, short-lived restricted
Chat Completions key may be provisioned through the existing masked local
prompt and host DPAPI store. Recheck the same activation after input.
Retain the narrow campaign-locked cleanup path even if run inputs fail.
Provider revocation is separate. No stronger isolation claim follows.

## Go/No-Go And Closeout

1. Approve source implementation and bounded offline tests separately.
   Re-run the Beacon matrix on the intended launcher. Exercise the actual
   Windows console with queued input and deliberate code entry, and join
   prompt, ledger, receipt, report and terminal audit. Verify stale
   activation, restart refusal, and credential lifecycle with disposable
   inputs. Include response cases with both wrong citations and misleading
   wording despite a correct citation; distinguish automatic rejection from
   operator judgment. Preserve failures and apply the project stop rule.
2. Review source results before any default-off build. Verify the exact
   extraction and confirm a fresh ledger with no claim or activation. Only
   then consider separate approvals for key setup and one live attempt.
3. For a pass, require one fresh approval, one reservation and HTTP attempt,
   validated delivery, the expected Beacon-only answer, one matching
   terminal audit, unchanged memory, normal child exit and closed listeners.
   Retire activation, verify local credential removal, revoke the key and
   reconcile the provider usage delta to one request and the reported tokens.
   Stop after any outcome. Preserve spent claims, ledgers and audit; an
   uncertain attempt is not reusable. No L4-L6, customer data, production
   activation or full R1 qualification follows from L3.

## Bounded Source Evidence

The source launcher was exercised using the frozen L2 Candidate 2 Hermes
installation, reviewed memory snapshot copies, offline authority and a TLS
loopback receiver. This is not qualification of a packaged L3 artifact.

- The 11-case matrix in `.codex-build/r1-l3-launcher-checks/verification.json`
  joins the exact request digest, loopback receipt, reservation, report and
  terminal audit. Denial, expiry, stale code and invalid memory context did
  not send. Acme-only and mixed citations were refused before delivery.
- The actual Windows console accepted the displayed code after the prompt
  and produced one loopback receipt and the expected Beacon-only answer
  (`r1-l3-launcher-checks-attended-console-fresh/verification.json`). The
  queued-input check produced zero sends. The first fresh-code run timed
  out without timely input and is retained separately with zero sends.
- A new launcher process refused the spent rehearsal campaign. Synthetic
  credential inputs exercised expiry, withdrawal and replacement during
  input. Checks verified the two prior debits and retained the spent L1/L2
  campaigns, memory and artifacts unchanged.
- The misleading-wording case deliberately passed structural validation
  with a genuine Beacon citation but attributed the term to Acme. This
  fails the operator rubric and is not evidence of semantic validation.

No L3 package, real key, activation or provider request was created.

## Focused Source Corrections

The verifier and turn runner now share the same rule: the snapshot and
campaign must be separate canonical directories, with neither containing
the other. The real L3 verify command, using disposable metadata with only
archive/debit readback substituted, accepted siblings and rejected equality
and both nesting directions.

The last pre-send check now enforces the same monotonic deadline used for
console approval. In the loopback test the TLS connection completed before
the test clock reached that deadline. The launcher retained one committed
dispatch and reservation, wrote a matching terminal audit, exited nonzero,
and recorded zero HTTP attempts and zero receiver receipts. The ordinary
approval, denial and no-input expiry cases also passed.

See `.codex-build/r1-l3-launcher-checks-correction/verification.json` and the
adjacent preservation record. These are source results for review, not
extracted L3 package qualification or authority to build or execute live.

## Default-Off Candidate 1

The authorized build reused the pinned L2 Candidate 2 runtime and notices
byte-for-byte. The L3 archive, descriptor, and evidence are under
`.codex-build/r1-l3-live-candidate-1` and its sibling `-checks` directory.
The independently verified pins are:

- Archive: `fcad0c9dbfba8357aec42184981ad6496e974c1c314720a591bb74e93118310b`
- Binding: `01ee24ae5fa7e9a4d3c815f14afdf3afeb4fbc2f546ce6a91f37a3e87f331c40`
- Manifest: `05bf71efd9b17052609a1aeb8134eaff83a7ef871726f56dac89b8c94f9cf812`

All 6,334 extracted manifest files matched. The exact L3 launcher accepted
the pinned binding, rejected a wrong pin, and refused both run and provision
by default and with no activation. On the same extraction, the four path
layouts isolated the snapshot guard using disposable metadata. The two
loopback turn probes used disposable state and the extracted launcher/runtime:
the positive turn sent one Beacon-only request; post-connect expiry retained
the reservation and terminal audit with zero HTTP attempts and receipts.

`launcher-checks.json` records the passing checks. The initial harness stderr
is retained; its text-to-bytes parser correction was rerun on the same
archive and extraction, without rebuilding. `preservation.json` confirms
unchanged prior evidence and campaigns. The bound L3 campaign contains only
its empty ledger. No activation, credential, or provider call was made.
These results are for artifact review; they do not authorize live activity.

## L3 Closeout

Closed as a bounded success on 2026-12-15. Candidate 1 used its fresh L3
campaign for one separately authorized live request. The saved report, claim,
ledger and audit agree on one approval, reservation, HTTP attempt, committed
delivery and terminal outcome. The frozen 1,488-byte request produced the
correct seven-calendar-day delivery term, citing only Beacon PO2001. The
memory hashes were unchanged; Hermes exited normally and listeners closed.

The activation was retired and no local credential file remained. The
operator confirmed provider key revocation and project usage of three
requests and 1,244 tokens, up one request and 435 tokens (320 input,
115 output) from the verified baseline. Console exit codes were not supplied.
Preserve all spent campaigns. Cumulative local reservations are USD 0.06,
not a billed total.

The next proposed checkpoint is offline design for L4 (unspecified
cancellation fee) in the [fixed synthetic matrix](maya_r1_real_provider_design.md#6-fixed-synthetic-matrix).
L3 does not qualify L4-L6 or close R1. No new key, build, activation or
provider request is authorized.
