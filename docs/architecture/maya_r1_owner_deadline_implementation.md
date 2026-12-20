# R1 Owner-Thread Deadline Source Implementation

Date: 2026-12-12

Status: the user approved the [correction contract](maya_r1_deadline_correction_contract.md)
and source implementation. The targeted gate and subsequent broad regressions
passed. **Results await review and acceptance.** No package was built; corrected
installed-artifact qualification, real-provider transport and live approval remain
separate. No real calls, real keys, new dependencies or production activation.

## Implementation

`src/project_maya/r1_offline_tls.py` now uses one dispatch-entry monotonic deadline
through TLS-context construction, TCP connect, handshake, every native send,
status/header parsing, body reads and validation completion. Deadline expiration
takes precedence over a secondary parser/transport error. The budget is never
renewed by progress or another interim status block.

The adapter retains `http.client.HTTPResponse` and its existing HTTP parser.
A connection-scoped response factory supplies a buffered, deadline-aware raw
reader around the native unbuffered socket file. Each raw read sets only the
remaining timeout and checks the deadline before/after it. This reaches the
reads inside native status/header parsing, not merely the outside of `getresponse`.
Native file references remain in force when HTTP closes a connection before
the response body has been consumed.

Request writes likewise check the budget around each native TLS send; they do
not rely on `SSLSocket.sendall` giving one deadline to its internal partial sends.
One thread owns I/O and cleanup. The adapter timer, duplicated cancellation
socket, cross-thread shutdown and timer join are removed. The separate existing
owned-process watchdog remains unchanged.

Cleanup attempts each owned resource, records failures and preserves the primary
timeout/error and committed facts. A cleanup failure after otherwise valid input
blocks successful return. Fixed diagnostics expose phase, phase/total timings,
exception class and numeric OS error fields without exception text, headers,
payloads, keys or host paths. Existing audit metadata stores this bounded
diagnostic as a JSON string; no new audit engine or policy authority.

Source identity is `maya.r1.offline-tls.owner-deadline.v1` with transport audit
label `offline-loopback-tls-owner-v1`. Model/payload projection, immutable CA/port,
certificate/hostname checks, gateway, memory, secrets and campaign limits remain.
The source test driver removes only its obsolete timer assumptions; frozen
installed copies and their old behavior were not changed.

## Frozen Execution

Evidence: `.codex-build/r1-owner-deadline-20261212-source/`.
The runner freezes 79 inputs, interpreter/dependency inventory and preserved
artifact hashes before execution. It records collected node IDs, per-test
outcomes and JUnit XML. Cooperative audit hooks deny non-loopback connections
and external DNS; this is a test safeguard, not product containment.

The targeted batch ran once, fail-fast, and passed **46 tests with no skips**.
Only then did a separate process run the remaining broad inventory: **216 passed,
one skipped, six subtests passed**. The union is **262 passing tests**, with no
duplicated targeted batch, one legacy skip and six passing subtests. The skip
is `test_platform_secret_store_reports_unavailable_when_not_supported`, whose
non-Windows fallback is not used on Windows. The existing disabled-cache pytest
configuration warning is retained and is not a runtime failure.

The source files/tests/scripts and all frozen inputs were unchanged during both
executed phases. Source-result/context status documents were updated only after
the runner completed and verified its input hashes; its pre-execution freeze
is retained, not rewritten to adopt those later status updates.

### Original Slow-Header Criterion

All six observations retain 0.15 seconds, the original 25-ms byte stream, and
strictly less than one second measured from dispatch entry through cleanup:

| Observation | Load | Dispatch (ms) |
| --- | --- | ---: |
| 1 | None | 156.841 |
| 2 | None | 158.648 |
| 3 | None | 164.576 |
| 4 | Two eight-second read/hash/compress workers | 152.370 |
| 5 | Same defined load | 150.967 |
| 6 | Same defined load | 157.711 |

Every case reports `upstream_uncertain`, one committed/reserved attempt, one
receipt matching reviewed bytes, no answer/delivery, no cleanup failure and one
healthy terminal outcome. The client returns before the fixture finishes its
headers. Reader files and actual socket descriptors are closed. Each pair of
bounded load workers is observed exiting; no owned worker remains running.

Additional targeted cases cover fast status/slow headers, unterminated headers,
interim statuses, silent reads, trickled body, stalled handshake, blocked writes,
normal HTTP/1.0, HTTP/1.1, explicit connection close, chunked and EOF framing,
redirect/error/malformed/truncated responses, certificate refusal and trust
changes, wrong-owner/unbound reader denial, late raw reads, partial writes,
cleanup faults and pre/post-effect/terminal audit faults. The broad suite keeps
the existing policy, reservation/replay/process contention, secrets, memory,
report-failure, packaging/entry, SQLite inspection and context regressions.

## Harness Startup Failures (Retained, Not Passes)

Before any runtime test observation, two setup problems occurred:

1. The first runner launched its child as a file, omitting the repository import
   path. Pytest collection failed on `scripts.r1_tls_fixture`; its outcomes list
   is empty and no test observation executed. Retain
   `.codex-build/r1-owner-deadline-20261212/` with that failure and stopped receipt.
2. A module-style parent launch exposed repository-local distribution metadata
   without a name, causing inventory sorting to fail before the freeze/phase.
   Retain `.codex-build/r1-owner-deadline-20261212-collected/` as the empty setup
   directory and the recorded command failure; no tests ran there.

The successful runner retains the original file-style parent launch and uses
module-style child phase launches. Comparing the first and final freezes shows
only `scripts/qualify_r1_owner_deadline.py` changed before observations. Runtime
and test bytes did not change across these setup corrections. The actual
46-case targeted runtime batch was executed once; neither startup error counts
as a transport pass or as qualifying missing cases. No transport failure was
rerun or hidden.

## Provenance And Preservation

- Corrected runtime source SHA256:
  `1e0920e826cd17d8403a1c4875f7a9696bcd44e695a79b6c7d6868e636fbe6d8`.
- Source summary SHA256:
  `c2334c5fb1cc85de621f9aee1c010ae374cf17797ae2d7fc054925bba17a13f0`.
- `freeze.json`, `targeted-inventory.json`, `targeted-outcomes.json`,
  `targeted.xml`, `broad-inventory.json`, `broad-outcomes.json`, `broad.xml`,
  `completed.json`, six observation files and `summary.json` retain inputs,
  timings, phase diagnostics, outcomes and evidence hashes.
- Original accepted Stage 4 ZIP, frozen candidate 2 ZIP, tokenizer manifest,
  previous failed source XML, timing trace and prior reports remain unchanged.
- Hermes source, reviewed commit, dependency inventory and production gate are
  unchanged. No package assembly, installation replacement or global upgrade.

## Next Gate

Review this consolidated source implementation and evidence before explicit
result acceptance. Only after acceptance and separate packaging approval may a
new versioned artifact be built and tested. Frozen candidate 2 still contains
the old defective transport; these source passes do not qualify or repair it.
The later installed gate must replay native Hermes/TLS checks and the corrected
slow-header-alone/load criterion on the exact new extraction. Live transport,
credentials, spending and customer data remain separately unauthorized.
