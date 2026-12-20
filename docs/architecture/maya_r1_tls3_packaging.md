# R1 Corrected Internal Candidate 3

Date: 2026-12-12

Status: bounded source correction accepted by the user; the authorized single
candidate build and offline extracted qualification are complete. All planned
checks passed on this host. Installed-result review/acceptance remains pending;
this is not live-call approval or production qualification.

## Fixed Scope

Preserve the accepted runtime source and dependencies. Fix only the test harness's
worker-startup ownership gap, with fake-child regressions for second-spawn failure,
readiness timeout and cleanup failure preserving the primary error. Reuse that
bounded helper for installed load checks; two workers, eight seconds each, read/hash/
compress workload. Record monotonic worker spans to prove dispatch overlap.

Qualify the harness and context before building. Freeze packaging inputs, then
build version `0.0.0+r1.offline.tls.3` from cached inputs. Preserve original Stage 4
and candidate 2 ZIPs. Keep source-to-wheel hashes, third-party notices, tokenizer
provenance and proprietary Maya notice. No global install or trust-store changes.

Extract twice into independent paths containing spaces. Verify both manifests,
installed origins and poisoned-environment isolation. On the first extraction run
the 27 frozen real-Hermes cases, five TLS probes, then six fixed original slow-header
observations (three alone, three under load; actual order may put timing first).
Every timing observation retains the 0.15-second budget, 25-ms byte interval and
strict dispatch return below one second. Check exact receipts, reservation, no
delivery, uncertainty, one terminal outcome, unchanged memory and owned cleanup.
Stop and preserve evidence on any failure; do not rebuild/retry until green.

## Boundaries

Only IPv4 loopback, synthetic content and dummy keys. No external transport, real
API calls, real credentials, customer data, distribution or production activation.
Same-host extracted evidence is not a clean-Windows trial. Trusted-runtime limits
and unproved provider framing bound remain unchanged. Review consolidated results
before the next decision.

## Executed Evidence

The runtime transport was not changed during this packaging step. Its source and
packaged SHA256 both remain
`1e0920e826cd17d8403a1c4875f7a9696bcd44e695a79b6c7d6868e636fbe6d8`.
The test-only helper `scripts/r1_deadline_load.py` now owns workers during startup,
readiness and teardown. Three fake-child regressions cover the reviewed cleanup
gap, including preserving the startup error if cleanup also fails. The source
slow-header tests use the same helper, without changing the fixture or limits.

Before assembly, `scripts/qualify_r1_packaging.py` froze 96 inputs. Context
validation passed; the focused TLS, owner-deadline, cleanup, context and packaging
batch passed **65 tests and six subtests**, with no skips. Its only pytest warning
is the existing `cache_dir` configuration warning when the cache plugin is disabled.
This is a focused packaging prerequisite, not a new claim of replaying all 262
previously accepted source tests. All 96 frozen inputs still match after execution.

Evidence directories:

- `.codex-build/r1-tls3-packaging-source-20261212/`: freeze, completed marker,
  context output, test output and JUnit XML.
- `.codex-build/r1-installed-tls-20261212-candidate3/`: source snapshot, new wheel,
  build logs, input provenance, staging manifest, ZIP and assembly record.
- `.codex-build/r1-installed-tls-20261212-verification3/`: two extractions,
  independent import probes, complete case reports and final `verification.json`.

| Installed check | Result |
| --- | --- |
| Independent extracted trees | 2 verified, 6,324 payload files each, before/after hashes match |
| Runtime origins | Embedded Python 3.13.14, Hermes 0.17.0, reviewed commit unchanged; no editable checkout imports |
| Native real-Hermes matrix | 27/27 passed; all 27 owned children exited naturally with code 0 |
| TLS probes | 5/5: valid accepted; wrong name, expired and untrusted refused; stalled handshake bounded |
| Original slow headers | 6/6 passed; three alone and three under the defined two-worker load |
| Healthy terminal audits | 24 matching terminals; three intentional audit faults explicitly unresolved, not fabricated terminals |
| Resource/state checks | Owned load workers joined, TLS sockets/readers closed, listener ports closed, dummy credential entries removed, synthetic home sentinel unchanged |
| External inference | 0 real calls; no live transport, real key, system certificate change or dependency upgrade |

The slow-header observations retain the 0.15-second budget, 25-ms byte interval
and strict return below one second. Individual dispatch times, milliseconds:

| Observation | Alone | Loaded |
| --- | --- | --- |
| 1 | 157.888 | 305.664 |
| 2 | 152.534 | 153.049 |
| 3 | 153.264 | 157.242 |

Every observation records one exact reviewed-body receipt and reservation, no
answer/delivery, uncertainty, one matching terminal, unchanged business records
and closed transport resources. Both load workers' monotonic spans overlap each
loaded dispatch. These are measured bounds under the approved criterion, not
hard real-time scheduling guarantees. Disposable synthetic TLS fixture keys are
retained in the evidence folder; they are not provider credentials or installed
Windows trust anchors. Expected server-side TLS rejection alerts remain in stderr.

## Artifact Identity And Preservation

- ZIP: `Maya-R1-Offline-TLS-3.zip`, version `0.0.0+r1.offline.tls.3`.
- ZIP SHA256: `9433578697c67321f5c918c3f186379d0189e919bfe3723e65c8707cc3925f26`.
- Manifest SHA256: `3a4c3dd630b121791ab2a390893ae5ae0d7773133f002ea54a092a44e02cbc98`.
- Maya wheel SHA256: `ba8bfcfd80d5104471a3ce0b1620c42d8aa42fc8eb09aded924ec12d0295822a`.
- Verification JSON SHA256: `edfef48b32027dd089b8973b84c300bba509f09db4cca0a6bad79f399b018220`.
- Installed summary SHA256: `56508cea398654f25492766f6925e0f7ab5b0878493e9a073b941f96596d784e`.
- Pre-build test XML SHA256: `3cc55930a91ade686c94c26d9eaa0d61aee195b75d8d29f27bb2b9188fe9c068`.

All non-Maya base dependency bytes and the isolated tokenizer bundle were retained,
with component notices, hashes and provenance. Maya remains proprietary, copyright
Bidzina Tsereteli; no customer terms or commercial redistribution clearance issued.
The Hermes checkout remains clean at `b13e2fd6948a59eeb59fe618914147d97a2ee90a`.
Post-run readback confirms the original accepted Stage 4 ZIP, candidate 2 ZIP and
accepted source-summary hashes are unchanged. Candidate 2 remains defective;
these results qualify neither it nor a different extraction/version.

One assembly and one installed replay were executed. No failed case was rerun and
no input changed during qualification. The assembly record deliberately retains
`extracted_verification_complete=false`: it describes assembly-time knowledge.
The separate final verification record is the extracted-result evidence, not a
retroactive mutation of assembly provenance.

## Review Checkpoint

Review this exact ZIP, changes and retained evidence before accepting the bounded
installed results. A low-priority test-code hardening note remains: the standalone
deadline probe's SQLite reservation inspection uses a transaction context rather
than an explicit connection-close context; its final reference is released when
the probe returns, and its process subsequently exits. This does not affect the
transport deadline result, but explicit closure should be preferred in future
harness work. Do not silently rebuild the frozen candidate to tidy it.

No clean-machine, real-provider, usefulness, adversarial-runtime or commercial
qualification follows. `provider_prompt_bound_proven=false`, `live_enabled=false`
and `production_qualified=false` remain. The next step is consolidated installed
candidate review, not another diagnostic iteration or an automatic live trial.
