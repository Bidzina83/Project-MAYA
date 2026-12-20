# R1 L1 Trial Preparation

Status (2026-12-14): L1 closed as a bounded success on Candidate 3. See the
[closeout](maya_r1_l1_live_candidate_review.md#candidate-3-l1-closeout).
The campaign is spent. This runbook preserves the original preparation and
trial requirements; it does not authorize a new key, activation or request.

## Frozen Request

| Item | Required value |
| --- | --- |
| Case | L1 only: “What are Acme payment terms?” |
| Synthetic record | Acme PO1042, payment within 30 days of invoice |
| Allowed source ID | `business:6a6b5dd21200129f37bfef4cdb212be352fde39bb75f99d576d15c8d485f2d74:0` |
| Method and destination | `POST https://api.openai.com/v1/chat/completions` |
| Model | `gpt-5.4-mini-2026-03-17` |
| Wire options | `store=false`, nonstreaming, no tools, default tier, reasoning none, 1,024 completion tokens |
| Expected canonical body | 1,502 bytes; SHA256 `8217947f9c2268ce63f0487ecd7e3d1c7e1a2270643ffcd96d7a3a151e2fd832` |
| Accepted offline ZIP | `Maya-R1-Trial-Offline-1.zip`; SHA256 `ca32eadd40d10b677f840870b46fabc89c05c4eae1b5897057420e93ead15b14` |

The body hash was recomputed using Maya's canonical serializer and matched to
the installed payment receipt. It excludes the HTTPS Authorization header.
The operator must still see the complete effective body and the actual external
destination before choosing. A mismatch is a no-go, not permission to substitute
input. No real documents, free-text question, L2-L6 or discovery calls.

## Gate A: Review A Separate Default-Off Artifact

Candidate 1 intentionally refuses both live transport and key provisioning; it
has a loopback verification harness, not a live launcher. Do not edit the ZIP,
toggle a source constant in the extraction, or use the fixture auto-approval.
The next engineering deliverable is one separately versioned, default-off L1
runner using the existing native Hermes lifecycle, Maya gateway and provider
adapter. Before presenting it for trial approval, require the following:

1. One fixed synthetic L1 profile, one foreground turn, no batch, no retry,
   no redirect or alternate route. Bind the approved artifact/profile, exact
   body, endpoint and case to the persisted campaign. Its L1 allowance must be
   single use across restarts and concurrent launches. A second setup/run must
   not reset the allowance. Preserve the separate overall R1 ceiling.
2. Real interactive exact-request approval, deny on timeout or absent input,
   and durable intent/reservation before a possible send. Record separately
   reservation, dispatch commitment, HTTP attempt, response, delivery and audit
   status. Use the reviewed timeouts: 30 s approval, 30 s upstream including
   resolution, and 90 s owned-turn watchdog. No hidden authentication probe.
3. Offline extracted rehearsal of this actual launcher and its stop and recovery
   path with dummy credentials, local fixtures and no provider traffic. Prove
   startup refusal when disabled; denial and expiry produce zero upstream
   attempts; L1 approval admits exactly one; relaunch does not replay; interrupted
   runs preserve uncertainty and can be cleaned without deleting evidence.
   Candidate 1's abandoned dummy blob is why normal exit alone isn't enough.
4. Review the resulting ZIP/manifest hashes and supply exact operator commands
   for hash verification, extraction, isolated profile setup, masked provision,
   one run, stop and local credential removal. Those commands depend on the
   reviewed artifact; no placeholder live command is offered as executable.

## Gate B: Account And Explicit L1 Approval

Before a separate go decision, the operator confirms their actual project
settings without sending a test request: dedicated project, snapshot available,
applicable terms and retention, correct Standard rate, and billing already
authorized. Plan a dedicated restricted project key that can write Chat
Completions, with other permissions disabled where available. Confirm a USD 1
enforced key/project limit where supported and an alert; record actual settings.
An alert is not a cap, and enforcement can lag.
[OpenAI project controls](https://help.openai.com/en/articles/9186755-managing-projects-in-the-api-platform).

The [model card](https://developers.openai.com/api/docs/models/gpt-5.4-mini)
lists this snapshot and Chat Completions at USD 0.75 per million uncached input
tokens and USD 4.50 per million output tokens. At the assumed 8,192 input and
1,024 output envelope, L1 estimates USD 0.010752 before taxes or account
adjustments. Reserve USD 0.02 locally for the single permitted L1 attempt; the
USD 0.25 / 12-attempt R1 envelope is not approval to spend beyond L1. The
framing allowance is not a proved billed bound. No top-up, refund or automatic
retry. `store=false` is not Zero Data Retention; default abuse-monitoring
retention can be up to 30 days, subject to settings and exceptions.
[OpenAI data controls](https://developers.openai.com/api/docs/guides/your-data).

Only after explicit L1 authorization, the operator enters the dedicated key at
the reviewed masked local prompt. The host uses its DPAPI reference; never put
the key in chat, a command line, environment variables, or Hermes. DPAPI does
not isolate it from compromised same-user code.

## Execute Once, Then Stop

- Pass requires one approved attempt, payment due within 30 days of invoice,
  the allowed Acme citation, validated delivery and one matching terminal
  outcome. Confirm natural child exit and closed listeners. Keep only sanitized
  audit and report evidence: body hash/count, attempt status, provider IDs and
  usage when present. Local hashes are not independent provider receipts.
- On failure, expiry, timeout, cancellation, output mismatch or uncertain billed
  effect, stop with no retry. Preserve the ledger and audit. Do not report zero
  provider effect solely because no answer or billing record is visible yet.
  For an unresponsive runner, stop only the owned trial processes identified
  by the reviewed runbook; verify their exit and listener closure independently.
- After L1 or abandonment, revoke the dedicated provider key, remove the local
  DPAPI entry, verify absence without exposing its value, and reconcile the
  single attempt and reported usage against the dedicated project after
  reporting delay. Local deletion is not provider revocation. Stop for review
  before L2-L6, even on success.

No customer data, distribution, production activation, containment or
tamper-proof audit claim follows from this trial.

## Built Offline Rehearsal

Rehearsal 2 adds `Run-R1-L1.cmd` to the unchanged Candidate 1 runtime bytes.
Archive: `.codex-build/r1-l1-rehearsal-20261212-v2/Maya-R1-L1-Rehearsal-2.zip`.
SHA256: `e9cc8dd9718a9f1e399e07f94074a4a48bff26d5d62104a55bfccd08a06cd207`.
Evidence: `.codex-build/r1-l1-rehearsal-20261212-v2-checks/verification.json`.

Extracted verification used the bundled Python and the packaged entry script:
disabled invocation refused, denial and no-input expiry had zero attempts,
approval delivered one exact-wire loopback request, and replay and reinitializing
the same profile were blocked. Recovery from simulated interrupted state removed
only the local dummy credential, leaving the attempt marker and ledger intact.
Cleanup refused while a separate process held the profile ownership lock.
No process tree was force-killed in this recovery test.

The first version stopped at a fail-closed fixture ID mismatch before any Hermes
turn; its build and logs were retained. Version 2 corrects the ID and compares
it to the accepted payment receipt at assembly.

For an optional local replay, use PowerShell with `$package` set to the extracted
rehearsal root and `$profile` set to a fresh absolute path outside it:

```powershell
& "$package\Run-R1-L1.cmd" initialize --rehearse --profile $profile
& "$package\Run-R1-L1.cmd" run --rehearse --profile $profile
& "$package\Run-R1-L1.cmd" cleanup --rehearse --profile $profile
```

Answer only at the displayed review prompt. Use a new profile for a separate
offline test; never reset an existing profile to replay. The rehearsal marker
is single-use per profile; the future live path still needs a reviewed binding
to one authorized campaign, including preventing fresh-profile replays.
This ZIP has no usable live invocation or real-key setup command.

## Campaign Guard And Active Stop Follow-Up

The user accepted Rehearsal 2 as the offline baseline and approved this source
follow-up only. The accepted ZIP is unchanged. The updated launcher requires a
shared campaign directory and separate profiles. It binds the fixed L1 body,
model, destination and package manifest to that campaign. It exclusively records
one non-resettable claim before spawning Hermes; the reservation ledger is also
shared. A stopped or denied turn does not restore the campaign claim.

The corrected offline run used a disposable Candidate 1 extraction with the
updated launcher and bundled Python. Two profiles competed for one campaign;
exactly one reached the Hermes approval prompt. The separate stop command
cancelled that waiting turn. The launcher observed child exit, closed its
listeners, removed the dummy credential and recorded one terminal cancellation
with no dispatch or reservation. A fresh profile, relaunch and reinitializing
the same campaign all refused replay. Evidence:
`.codex-build/r1-l1-campaign-stop-20261212-corrected/verification.json`.

Retained failed evidence: one harness startup typo before any Hermes turn,
then a missing model constant in the stop command; the latter preserved one
encrypted dummy-only blob after the harness stopped. The corrected run left no
dummy credential in the winning profile. This tests cooperative stop before
approval, not forced termination of the host or interruption after dispatch.
Offline rehearsals may create independent campaigns. A future live entry must
authorize only one reviewed campaign, not accept a freely initialized campaign
as permission to send. No new ZIP, real credential or provider call.

## Bound Offline Candidate

The user accepted the campaign guard and pre-approval stop evidence and
authorized a separate default-off artifact and offline post-dispatch test.
The resulting host-bound ZIP is
`.codex-build/r1-l1-bound-offline-1/Maya-R1-L1-Bound-Offline-1.zip`
(SHA256 `2ad5ed7b87acb71d3f23fe68c19030ac28697885f438a460759428f97c4daf41`).
The manifest fixes one campaign ID and absolute state directory, model, endpoint
and exact request hash. The launcher verifies that campaign's descriptor and
ledger and refuses initialization of another campaign. Both live execution and
key provisioning stay disabled. Candidate 1 and Rehearsal 2 were not rebuilt.

The extracted launcher approved one local TLS request. The receiver durably
recorded the exact 1,502-byte body then held its response. A separate stop command
ran after that receipt. The result retained one reservation, one dispatch and
one HTTP attempt, `cancelled_after_dispatch` with an uncertain outcome, no
answer and no committed delivery. Hermes exited, both listeners closed, and
the dummy credential was removed. One terminal audit matched the reservation
and receipt; restart and a fresh profile could not resend. The extracted
payload was re-hashed and matched the original manifest.

Evidence: `.codex-build/r1-l1-bound-offline-1-checks/verification.json`.
This bound exercise consumed its offline campaign. Preserve the artifact and
state together; do not reset the marker or use this campaign for a paid run.
No provider calls or real key setup. Review this exact artifact and evidence
before any decision on a separately authorized live candidate. The result
does not qualify forced host termination or real provider behavior.
