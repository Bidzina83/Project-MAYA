# R1 L2: Live Restart Trial Design

**2026-12-14 | L2 closed as a bounded success.** The user accepted the bounded
[L2 offline results](maya_r1_l2_offline_design.md#rehearsal-evidence).
The user subsequently approved source implementation and bounded offline tests.
The user later approved one default-off package and offline extracted checks.
No key creation, activation, funding, or provider call is authorized.
L1 remains closed; L3-L6 are out of scope.

## What L2 Would Prove

After the completed L1 host and Hermes child have stopped, a newly started
Maya host and native Hermes child can recover the same authorized source from
persisted business memory, obtain fresh approval, and deliver a validated
OpenAI answer. This is an independent application restart, not an OS reboot,
and not a repeat of L1 using a newly seeded profile.

| Fixed input | Value |
| --- | --- |
| Question | What are Acme payment terms? |
| Source | Synthetic Acme PO1042, `acme.txt`; `business:6a6b5dd21200129f37bfef4cdb212be352fde39bb75f99d576d15c8d485f2d74:0` |
| Canonical provider body | 1,502 bytes; SHA-256 `8217947f9c2268ce63f0487ecd7e3d1c7e1a2270643ffcd96d7a3a151e2fd832` |
| Destination | `POST https://api.openai.com/v1/chat/completions` |
| Model and options | `gpt-5.4-mini-2026-03-17`; Standard, `store=false`, no streaming or tools, reasoning none, at most 1,024 completion tokens |
| Expected answer | Payment within 30 days of invoice; cite only the admitted Acme PO1042 record |

## Preserve Memory, Replace Execution State

1. Bind the future default-off L2 artifact to the reviewed Candidate 3 runtime
   and to an identified, verified copy of the completed L1 SQLite store and
   record manifest. Capture committed SQLite state, including any durable WAL
   data, only after host and child exit. Checkpoint the disposable copy,
   switch it to `journal_mode=DELETE`, close connections and verify its
   integrity, logical records and absence of sidecars before binding digests
   and provenance to the L2 manifest. The entry verifies, but does not modify,
   this format. Use
   Candidate 3's L1 claim only as read-only provenance for locating the store.
   Preserve both spent campaigns, archives and L1 evidence.
2. Open the copy read-only in the new host using the existing Retriever,
   policy gateway and Hermes MemoryProvider. Start a new Hermes child with an
   empty operational home. Do not run L1 initialization, import, seed,
   rebuild rows, carry over an answer, or copy credentials or approval
   state. Run fresh authorized search and recall; check the source ID, hash,
   extractor and context before constructing the wire body. Fail before send
   on missing or changed memory, policy denial, wrong body hash or wrong
   destination. Compare the whole logical business inventory before and after.

## Two Separate Approvals

- **Campaign activation:** Default-off artifact; one new L2 campaign ID,
  canonical state path, empty L2 attempt ledger and absent claim. A short-lived
  activation must explicitly name L2 and bind the artifact/manifest digests,
  persisted snapshot, model, endpoint, wire digest and one-attempt allowance.
  No L1 activation, path, claim, ledger or runtime session is valid for L2.
  Acquire an exclusive campaign claim before starting the turn. No launch,
  new profile or restart can reset it. Denial, timeout and pre-send failure
  do not restore the claim.
- **Per-turn consent:** Show the current complete provider payload, digest,
  model and destination after governed retrieval. Accept only a new explicit
  decision from the host-bound operator within the actual 30-second window.
  Use the same deadline for the prompt and enforcement; never display extra
  time. Bind and consume consent in the existing gateway for this campaign,
  identity, session, turn, exact body and destination, not by body hash alone.
  A prior affirmative decision cannot satisfy another turn, even if signed off
  on the same bytes. Do not load prior decisions as inputs to the live reviewer.

Before commitment, require the current authorization, unchanged source binding,
durable audit and reservation. Recheck activation, cancellation and transport
deadline at the existing pre-send boundary after DNS/TCP/TLS. Preserve any
committed dispatch and reservation if the send is prevented, uncertain or
followed by a reporting failure; count the actual HTTP attempt separately.
No fallback, redirect, retry, setup probe or second send. Keep the 30-second
upstream deadline and 90-second owned-turn watchdog.

## R1 Budget And Key Checkpoint

The new identifier separates authority; it does not replenish the R1 envelope.
Record L1 as **one actual attempt and USD 0.02 reserved** from its reconciled
ledger. Candidate 2's denied run consumed its own claim but had no reservation
or attempt. Bind the reconciled L1 debit into the reviewed L2 campaign baseline,
then use the existing durable L2 reservation ledger to admit at most one
additional USD 0.02 reservation. Do not edit L1 or count the offline fixtures as
live usage. Missing or conflicting baseline evidence is a no-go; no other R1
live campaign may be active concurrently. A successful L2 would bring R1 to two
attempts and USD 0.04 reserved within the 12-attempt/USD 0.25 envelope, with
L3-L6 and any corrective slots still requiring separate approval. A reservation
is not an invoice amount; keep the accepted framing assumption, not a claim of
a proven provider-billed token bound.

At a later approval checkpoint, reconfirm the dedicated Maya L1 project's dated
model, enforced USD 1 project limit, rates, billing and retention. The revoked
L1 key stays revoked. Any new key needs its own approval: restricted to Chat
Completions requests, short-lived, held only by the host via the existing
masked entry and DPAPI path. No raw key in configuration, logs or Hermes.
Provider-side limits and DPAPI do not establish same-user isolation.

## Gates Before And After A Live Run

1. **Implementation approval:** Extend the existing launcher and gateway
   contracts only as needed. Use frozen installed runtime inputs; no second
   engine, memory implementation or policy engine.
2. **Offline evidence review:** Exercise the actual proposed L2 entry and
   reviewer with loopback only. Prove defaults-off, wrong artifact/state/snapshot,
   old activation and spent campaign refusal, identical-wire stale decision
   rejection through the real L2 approval path, and one-shot claim across
   concurrent launch and restart. Join positive and negative results to the
   ledger, receiver, audit and report. Cover missing/denied memory, denial,
   real deadline expiry, cancellation/withdrawal before send after connection
   setup, and report failure after a committed effect. Verify exact digest,
   prompt timing and interactive approval on Windows. Preserve failures and
   stop after one evidence-driven correction if the same obstacle remains.
3. **Separate package and live decisions:** Review offline results before any
   approved package build. Review exact extracted verification before credential
   setup or one explicit activation decision. At the run, stop after the first
   terminal outcome, including denial, timeout, uncertainty or mismatch.
4. **L2 pass:** One fresh approval, one matching reservation, dispatch and HTTP
   attempt, validated provider response, correct answer and citation, one
   matching terminal audit, unchanged memory, and normal child exit and closed
   listeners. Reconcile returned usage and project dashboard delta to exactly one
   new request; verify credential removal, provider revocation and activation
   retirement. Do not infer provider receipt from the local hash, or zero
   effect from delayed billing. Preserve both L1 campaigns and the consumed L2
   record. Review before any further case.

The offline stale-turn check used a test reviewer; it did not qualify a live
L2 launcher. Likewise the accepted L1 provider result does not close R1. This
trial covers only the supported synthetic path of the trusted runtime, not
customer data, containment, tamper-proof audit or production activation.

## Source Verification Status

`scripts/r1_l2_entry.py` contains the source turn entry and reviewer. The
command-line entry is default-off; it has no packaged live binding or key
setup path. The installed Candidate 3 runtime was not modified.

- Binding and exclusive-claim checks passed. The corrected loopback batch
  passed approval, denial, full-window expiry, and stale consent. The
  stale test passed a prior affirmative decision with identical wire bytes
  through the actual L2 reviewer; it produced zero sends.
- The interactive Windows console passed y, n, and no-input checks using
  the L2 reviewer. The reviewer returned without approval at 30.057 s
  (including wake-up overhead); its authority cutoff remained 30 s.
- The first batch stopped before Hermes because the installed trial gate
  requires the exact existing campaign type. The corrected entry keeps
  that type and enforces one L2 reservation at the gate behind the exclusive
  claim. In the corrected batch, the missing-source fixture changed its WAL
  inventory after binding and was rejected as `l2_snapshot_mismatch` before
  native retrieval. This is not the intended missing-record test pass.
  Policy-denied recall, post-connect cancellation and withdrawal, and
  post-delivery report-failure cases were not reached.

Retained evidence is under `.codex-build/r1-l2-entry-20261214-checks`,
`.codex-build/r1-l2-entry-20261214-verified`, and
`.codex-build/r1-l2-console-20261214-checks`. Both runs recorded unchanged
spent campaigns and Candidate 3 payload. No real key, package or provider
call was made.

## Corrected Snapshot Rerun

The approved correction finalizes disposable snapshots before binding their
digests. The entry rejects WAL-format databases and rollback journal, WAL
or shared-memory sidecars before opening the retriever. It still requires
the exact two bound digests. The fixture verifies the logical tables
before binding and after read-only use. No installed runtime, original
database or spent campaign was changed.

One bounded rerun passed all nine cases. In particular, the legitimate
missing-record fixture reached native retrieval and returned `memory_empty`
without an approval prompt, reservation or send. Changed bound bytes, an
unexpected empty WAL, and a WAL-format database with matching hashes were
separately refused before launch. Stale approval, denial, expiry and forbidden
recall sent nothing. Post-connect cancellation and activation withdrawal
preserved dispatch commitment but had zero HTTP attempts and loopback receipts;
the fixture logged connection-abort/reset diagnostics. Forced report failure
after a loopback delivery retained the committed dispatch and HTTP attempt
without printing the answer. Earlier interactive console evidence remains
applicable because the reviewer and deadline did not change.

Evidence: `.codex-build/r1-l2-entry-20261214-snapshot-corrected/verification.json`,
`preservation.json` and per-case reports. Both spent campaigns, the original
L1 profile, both archives and the installed payload matched their before/after
hashes. No package, key setup, activation or provider request was made.
Review the bounded source results before considering packaging.

## Archive, Debit And Readback Follow-Up

The user accepted the nine snapshot-corrected results and approved two
source changes and affected offline checks. The verification command now
checks the reviewed ZIP digest, the manifest inside that ZIP, and the
extracted file hashes. Separately it verifies the reconciled Candidate 3
L1 claim, ledger, report and audit digests and joins the terminal turn to its
one durable reservation. It opens the spent ledger immutable/read-only.
The L2 source runner compares activation against that independently verified
archive and debit, not values asserted by activation. The CLI `run` still
refuses by default; the future packaged launcher must supply its own reviewed
bindings and call the verified path. No package integration is claimed here.

The eleven-case loopback batch passed, including new malformed Hermes
readback and SQLite readback failure cases after send. Both retained one
dispatch, one HTTP attempt, one receiver receipt and one terminal audit,
with overall outcome uncertain and no published answer. Known local delivery
commitment was preserved separately. Negative binding checks rejected wrong
digests, Candidate 2's denied campaign, a modified L1 ledger and a falsified
activation debit. The separate CLI check verified the actual Candidate 3
inputs and confirmed that live execution was disabled.

Evidence: `.codex-build/r1-l2-entry-20261214-binding-readback/verification.json`,
`preservation.json` and the per-case reports. Both spent campaigns, their
archives, the saved L1 profile and the installed Candidate 3 payload were
unchanged. No package, key setup, activation or provider request was made.

## Default-Off Package 1

The user accepted the eleven bounded source results and authorized default-off
packaging. The new archive retains Candidate 3's reviewed runtime files byte
for byte, removes its L1 entry, and adds the reviewed L2 source and a
package-facing verification launcher. The launcher independently checks the
descriptor digest, the new archive and extracted manifest/payload, the bound
snapshot, the reconciled L1 debit, and the fresh L2 campaign ledger.

- Archive: `.codex-build/r1-l2-default-off-1/Maya-R1-L2-Default-Off-1.zip`
- Archive SHA-256: `d6a9558d6c701d31419d47aaba1b710ef1af8d974582c6681f17b9ba8c4389e6`
- Manifest SHA-256: `f0b8834061b661a0952a4401c5c2a82cd596686f38377b394ea26fed2f26b957`
- Independently recorded `binding.json` SHA-256: `5b510432c213f6027279b5cb3ce038d4501e1e1467798153a0dae3fbee5864bd`
- L2 campaign: `f5a9e8f3c73f422681acece98e175c8c`; keep the archive, snapshot
  and campaign in their bound paths.

Seven exact-extraction checks passed: valid binding, wrong descriptor pin,
both spent L1 paths, run and provision without activation, and wrong archive
digest. The actual CMD wrapper also verified the exact binding successfully.
All 6,332 payload files were checked. Before/after inventories matched for
the new extraction, memory and campaign, both historical campaigns and
archives, the saved L1 profile and the Candidate 3 extraction. See
`.codex-build/r1-l2-default-off-1-checks/verification.json` and
`preservation.json`.

The package-facing launcher is verification-only; it cannot provision a key
or run a live turn even with an activation. No positive command-to-run path or
live provider result is qualified. The campaign has zero reservations and no
claim, activation or credential. No provider calls were made.

## Live-Capable Launcher Source

After accepting Default-Off 1, the user authorized a separate launcher source
and a bounded offline command-to-turn test. No new package was built.
`scripts/r1_l2_live_launcher.py` verifies the independently pinned package
binding, requires an explicitly live-capable manifest and `--live` for run or
provision, and checks activation plus interactive console before accessing
the Windows credential store. It serializes run, provisioning and cleanup
with a campaign lock. The durable attempt claim is not removed by cleanup.
The existing Default-Off 1 archive does not meet the live-capable manifest
requirement and remains read-only verification evidence.

`scripts/check_r1_l2_live_launcher.py` drove that command handler under a real
Windows console with the frozen installed runtime. It verified the original
descriptor, snapshot and L1 debit, then used a separate disposable ledger,
in-memory test authority and IPv4 loopback TLS. These test adapters are not
accessible through a CLI flag. A fresh y + Enter at the displayed payload
produced one exact 1,502-byte receipt, one reservation and one terminal audit,
with normal Hermes exit and both listeners closed. A second host process
refused the consumed campaign. Cleanup removed the dummy marker, was
idempotent and preserved the claim and ledger. Neither spent L1 campaign
nor Default-Off 1 archive, snapshot or campaign changed.

Evidence: `.codex-build/r1-l2-live-launcher-source-checks/verification.json`
and the saved report, audit and loopback receipt. This did not exercise live
activation, masked real-key provisioning, DPAPI deletion with a real key, or
provider transport. No activation file or provider credential was created
and no provider API call was made. Review the source before any packaging.

## Credential Lifecycle Corrections

The user accepted the bounded command rehearsal and authorized two source
fixes. Cleanup checks the independently pinned descriptor and exact campaign
path, then takes the campaign lock and checks the fixed credential path for
redirection. Cleanup no longer depends on the archive, memory, L1 evidence,
activation, or a readable ledger. It removes only the local credential;
provider revocation remains separate.

Provisioning still requires explicit live mode, verified binding, a current
activation and an interactive console. It checks that the same activation
is still valid immediately after masked input and before writing. Expiry,
withdrawal or replacement leaves the credential store untouched.

Focused offline checks in
`.codex-build/r1-l2-credential-lifecycle-checks/verification.json` passed.
Cleanup removed only a dummy file with unavailable run inputs, refused a
busy campaign, wrong pin, both spent L1 paths and simulated redirected
paths, and preserved the ledger, claim and unrelated file. A fake masked
input and in-memory store exercised valid, expired, withdrawn and replaced
activation fixtures; only the still-current case wrote the dummy value.
Both spent L1 campaigns and the Default-Off 1 baseline were unchanged.
No package, real credential, activation of a campaign or provider request
was made. Review the corrected source and evidence before packaging.

## Live-Capable Candidate 1

The user accepted the credential lifecycle corrections and approved one
default-off live-capable package with exact-extraction checks only.
Preserve Default-Off 1 and both spent L1 campaigns.

- Archive: `.codex-build/r1-l2-live-candidate-1/Maya-R1-L2-Live-Candidate-1.zip`
- Archive SHA-256: `fd8771b4b9aa440ca8038055b0548516adf93c4eeab498790c549be4eb52bcb7`
- Manifest SHA-256: `9a4b7d3fd8ff221e82e7e25882df84511beb6c1c020be7fecbbc3ac687cc7ae1`
- Independent binding SHA-256: `5d888c1819c0c19ee7b26a973d0860c9a9fdbbb2645cc483a96c3514a2dbfffd`
- Fresh campaign: `ca72483a436d443aabb438e292fb56ff`

All 6,333 extracted payload files matched the manifest, with 6,328 unchanged
from Default-Off 1. Thirteen extracted checks passed using bundled Python and
the shipped launcher. They covered binding and default-off refusals, locked
and idempotent cleanup without the archive, snapshot or L1 evidence, and
post-input activation revalidation. The activation fixtures were in memory
only, with fake masked input and a test store. Only the still-current fixture
permitted a dummy write. The shipped CMD wrapper also returned
`binding_verified=true` and `live_enabled=false`.

Evidence is in `.codex-build/r1-l2-live-candidate-1-checks/verification.json`
and `preservation.json`. Both spent L1 campaigns, saved L1 evidence and
prior baselines matched their before/after inventories. The new campaign has
zero reservations and no activation, claim or credential. No provider calls
were made. This exact-extraction check is not a live trial or a repeat of the
full offline turn rehearsal. Review the candidate and evidence before any
separate live-trial checkpoint.

## Fresh Console Approval Correction

Candidate 1 is not suitable for live approval: its prompt could interpret a
previously buffered y as consent. The corrected source displays the complete
payload, then generates and displays a random eight-hex-digit code for that
single review. Only the matching code in the same session and turn can approve;
n, a buffered y, or a wrong code fails closed. The gate still owns the 30-second
deadline. No changes were made to the packed Candidate 1 artifact or bindings.

The real Windows console checks under
`.codex-build/r1-l2-fresh-code-console-checks` rejected a y queued before the
payload, accepted the displayed code entered after the prompt, denied n, and
timed out without input. A separate command-to-turn rehearsal under
`.codex-build/r1-l2-fresh-code-launcher-checks` approved the exact Acme payload
with the displayed code, recorded one TLS loopback attempt, then rejected reuse
after restart and completed idempotent local dummy cleanup. No live activation,
provider key, package rebuild or provider request occurred.

## Live-Capable Candidate 2

The user accepted the corrected source evidence and approved a separate
default-off build. Candidate 1 and both spent L1 campaigns remain unchanged.

- Archive: `.codex-build/r1-l2-live-candidate-2/Maya-R1-L2-Live-Candidate-2.zip`
- Archive SHA-256: `78e84c98a4003d90c2b8b445780c09d484e025c0ead495fd6124638075a5d806`
- Manifest SHA-256: `bddb1bf0766d365a10f003d84fffd7ae411df7b8b2cb6fe728df9d2d4a3246c8`
- Independent binding SHA-256: `92cdbf9928d060206ffbe7c1f56a55c2188a48087931844fa116d41183d724ef`
- Fresh campaign: `b678209f9be448a89fb05c237aa50891`

All 6,333 extracted payload files matched and all 13 binding and lifecycle
checks passed. The CMD wrapper reported `live_enabled=false`. Separate
Windows console rehearsals used the exact extracted launcher and bundled
runtime with disposable authority, campaign state and TLS loopback only.
Queued y ended in operator denial with zero reservations, HTTP attempts or
receipts. The displayed code entered after the prompt led to one reservation,
one matching receipt and one terminal audit. Both cases checked restart
refusal and repeat dummy cleanup. An initial harness run stopped before
Hermes because its child-executable guard still pinned Candidate 3's Python;
the guard was corrected without changing or rebuilding the ZIP.

Evidence is under `.codex-build/r1-l2-live-candidate-2-checks`, including
`verification.json`, `preservation.json`, and the
`console-verified-buffered-y` and `console-verified-run` results. The bound
campaign was fresh at the end of offline verification, with no activation,
claim, reservation or credential. No provider request was made during those
checks.

## L2 Closeout

The separately authorized Candidate 2 live turn used a fresh host, Hermes
child, session and turn. It recovered the same persisted Acme PO1042 source
and reproduced the frozen 1,502-byte request. The saved report, ledger and
audit agree on one fresh operator approval, one reservation, one dispatch,
one HTTP attempt, validated response, committed delivery and one terminal
outcome. The answer cited Acme PO1042 and correctly stated payment within
30 days of invoice. The bound memory hashes remained unchanged.

Hermes exited normally. The recorded host and child were absent on readback,
the listener was closed, the local credential directory was empty and the
activation record was retired. The console exit codes were not supplied.
The operator confirmed key revocation and one additional provider request
with 403 tokens, matching the report (326 input, 77 output). No separate
charge amount was confirmed.

Preserve both L1 campaigns and the spent L2 campaign, claim, ledger and
audit. R1 now accounts for two live attempts and USD 0.04 in local
reservations, not a billed total. L2 qualifies only this synthetic restart
path; R1 and production qualification remain open. The proposed next
checkpoint is [offline design for L3 Beacon delivery](maya_r1_l3_offline_design.md): seven calendar days
from confirmation, citing only Beacon PO2001, with no Acme context or
citation. No further build, key, activation or provider call is authorized.
