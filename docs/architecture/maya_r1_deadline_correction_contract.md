# R1 Owner-Thread Deadline Correction Contract

Date: 2026-12-12

Status: the user explicitly approved this contract and its implementation on
2026-12-12. One scoped source implementation and the fixed offline targeted gate
are authorized; broad source regressions follow only if that gate passes. No new
package, real key or real API call is authorized. Source-result review and later
packaging approval remain separate. Previous failures and the frozen candidate
remain unchanged; approval is not result acceptance.

Source execution is now complete: 46 targeted passes followed by 216 broad
passes, one inapplicable legacy skip and six passing subtests. The original six
slow-header observations returned in 150.967-164.576 ms under the unchanged
criterion. See [implementation and retained evidence](maya_r1_owner_deadline_implementation.md).
The user subsequently reviewed and accepted bounded source correction on 2026-12-12
and authorized proceeding to one new internal candidate and offline installed tests.
The test-only worker-startup cleanup gap must be repaired and qualified before
freezing/building. Runtime source, criteria, prior artifacts and live prohibition
stay unchanged. DP3 results still require review; no live approval follows.

## 1. Evidence And Decision

[The bounded trace](maya_r1_timing_trace.md) reproduces slow-header dispatch at
1057.428 ms alone and 1083.335 ms under defined load. The watchdog wakes near
its deadline, but its shutdown call raises and the adapter ignores that error.
Native HTTP status/header parsing continues for approximately another 900 ms.
TLS setup and cleanup are not the dominant delay.

The trace does not capture a numeric Winsock error or prove why shutdown failed.
Do not claim an invalid handle or that moving socket duplication fixes it.

Recommendation: remove the adapter's **cross-thread shutdown dependency** and
enforce the same absolute deadline in owner-thread I/O, including raw reads
beneath the existing HTTP parser. Preserve the separate owned-process watchdog;
removing the adapter timer does not remove the outer lifecycle safeguard.
This is a focused Maya transport correction, not a Hermes/governance/memory
replacement or another native interruption experiment.

## 2. Narrow Implementation Boundary

After approval, changes may touch `r1_offline_tls.py`, its focused tests and
necessary test-driver assumptions about the removed timer. Preserve the existing
gateway, memory receipt, projection/approval, secrets, reservations, audit/report
semantics and real Hermes construction.

Do not change Hermes, runtime/dependency pins, accepted ZIPs, frozen candidate 2,
tokenizer assets, production activation, endpoint/model, spend/request caps,
TLS verification or system trust stores. Keep literal IPv4 loopback, dummy keys
and immutable CA/port binding. No external provider path, retry, fallback,
streaming, containment work, second agent loop or new protocol dependency.

Record a separate source-correction identity and use explicitly new synthetic
qualification state. No silent campaign migration, reservation refund, repair or
replay. Packaging is a later approval checkpoint, not part of the initial fix.

## 3. Owner-Thread Deadline Mechanics

### One Clock And Budget

Capture one monotonic deadline at dispatch entry, before TLS-context/connection
construction. Pass it through setup, connect, handshake, each native send,
status/header reads, body reads and validation completion. Never restart the full
timeout on progress, another status block or another phase. Starting earlier is
stricter, not a relaxation. Approval expiry and the outer process watchdog remain
separate.

Before each blocking I/O operation, compute the remaining time. If nonpositive,
raise without performing it; otherwise set that operation's socket timeout to the
remaining budget. Check again after return and before accepting data or advancing.
Check around noninterruptible setup work too. Do not promise hard real-time OS
scheduling; the existing measured wall-time acceptance criterion still applies.

### Keep The Native HTTP Parser

Use a connection-scoped `HTTPResponse` adapter/factory and deadline-aware raw
reader beneath its buffered file interface. Keep Python's existing status,
header, content-length, chunking and body parser. **Do not write a new HTTP
parser**, globally monkey-patch libraries or allow an unguarded fallback reader.

Static inspection of actual bundled CPython 3.13.14 bytecode establishes:

- `HTTPResponse.__init__` obtains `fp` using `sock.makefile('rb')`.
- `SocketIO.readinto` performs socket `recv_into` calls.
- `HTTPConnection.getresponse` constructs `response_class`, then calls `begin`.
- For closing responses, `getresponse` may close the connection before the caller
  consumes the body. Preserving that native reference lifetime is a required test.

Proposed composition: the response constructor receives a scoped socket view
whose read-only `makefile` supplies `io.BufferedReader` over a deadline-aware
raw-reader adapter. Wrap the native unbuffered socket file, retaining native
file/socket reference semantics. Each underlying `readinto` sets the remaining
timeout and checks the deadline before/after calling that native reader. Internal
`readline` operations then cannot renew an inactivity timeout on every byte.
Already-buffered data and completed headers still require a phase-exit check.

All supported response reads, including chunked and EOF/close framing, must use
that guarded stream. Unsupported construction or missing binding denies, never
silently returns a native file without the guard. Preserve current parser limits
and the 64-KiB response-body cap; changing framing/size policy is outside scope.
Interim status blocks share the same original deadline.

Apply the same rule to each native send, not just once before the compound
`connection.request` call. Connect and handshake receive the remaining budget
at their own entry. Small frequent peer progress must not extend the deadline.

### Ownership And Cleanup

One thread owns connection I/O and TLS close. Remove the adapter's duplicated
cancellation socket, `threading.Timer`, cross-thread shutdown and timer join.
Do not just move duplication or swallow a different shutdown error. Normal
deadline enforcement no longer depends on another thread interrupting Winsock.

On timeout/error the owner exits parsing and closes the response stream and
connection, preserving native file references. Test early connection close,
partial construction, handshake/read failure and body consumption following
`Connection: close`. No reader may retain a usable connection after cleanup.
No concurrent SSL close, cleanup retry loop or wait for the peer to finish.
The outer process watchdog is a last resort, not proof the inner deadline passed.

## 4. Outcome And Diagnostics

- Precommit denial, expiry, policy/source revocation and required audit failure
  still prevent sending on this supported path.
- A committed timeout/error keeps `dispatches=1`, no validated delivery,
  retained reservation and explicit uncertainty. Zero receipts do not establish
  zero-effect certainty. No automatic retry or refund.
- Deadline expiry takes precedence over a secondary parser error caused by
  interruption. Never treat the expired response as successful or validated.
- Preserve the primary outcome if cleanup also fails; expose cleanup failure
  separately through the existing outcome/audit path, without hiding effects.
- Diagnostics may include bounded phase IDs, elapsed/remaining milliseconds,
  exception class and numeric `errno`/`winerror` when available. No raw exception
  text, headers, bodies, paths or credentials. Do not invent the earlier native code.
- One healthy terminal outcome remains required; failed audit stays explicitly
  unresolved, without fabricated durable success.

## 5. Fixed Offline Qualification

Freeze implementation, test inventory, fixtures, timing/load settings,
interpreter and dependency identities before execution. Record phase timing,
dispatch/receipt counts, outcome, cleanup and hashes. Profiling is diagnostic,
not a replacement for ordinary unprofiled acceptance. Missing cases/skips do not
count as passes.

The original slow-header test retains its **0.15-second budget**, 25-ms byte
spacing and dispatch return strictly **below one second**. Do not increase
limits, subtract cleanup, move the stopwatch past setup, average observations
or shorten the fixture. The normal two-second control and all existing size,
request and spend caps remain unchanged.

### Targeted Gate Before Broad Replay

| Case | Required evidence |
| --- | --- |
| Normal response | Exact reviewed bytes, one receipt, valid response/source IDs; unchanged approval/budget semantics |
| Original slow status/header stream | Uncertain, under one second, no delivery; need not wait for finished headers |
| Fast status then slow header line | Same bound while the native parser reads header lines |
| Nonterminating headers | Bounded server fixture; client exits under the same limit, not only on EOF/final blank line |
| Repeated interim status blocks | Shared deadline, no renewed timeout or second request |
| Silent response / trickled body | Timeout without deadline reset on progress |
| Stalled handshake / blocked write | Existing phase tests stay bounded, with no cross-thread SSL close/native crash |
| HTTP/1.0 close, explicit close, supported chunked response | Native parsing and file/socket ownership preserved within the original deadline |
| EOF/truncation, malformed response, HTTP errors/redirects | Existing fixed failures, no redirect/retry |
| Certificate/hostname/trust change | Existing refusal and immutable binding remain effective |
| Cleanup and audit/report faults | Committed facts remain visible, no fabricated delivery/rollback/durability |

Freeze three sequential original slow-header observations without load and three
with the trace's defined two-worker/eight-second read/hash/compress load. Every
observation must meet the same criterion. Run this targeted batch once; any
failed observation ends the gate. Preserve it, finish owned cleanup and stop
before broad replay or packaging.

If it passes, run the existing complete bounded source-regression inventory,
adding these cases without dropping the historical regression. Retain the known
inapplicable legacy platform skip. No dependency upgrade is implied.

## 6. Decision Points And Stop Rule

**DP0 - Contract approval:** approve this owner-thread correction before coding,
or retain the candidate and blocked readiness. Preparing this proposal is not
implementation approval or a reset of the failed-iteration history.

**DP1 - Source failure:** if the targeted gate or reader ownership fails, stop
and report it. No automatic alternate implementation, threshold change,
rerun-until-green, watchdog experiment or package. Decide explicitly whether to
authorize one narrowly justified correction or review another transport strategy.
This proposal does not grant another open-ended initial-plus-correction cycle.

**DP2 - Source passes:** review consolidated targeted/broad results first.
Only after explicit result acceptance and packaging approval build one separately
versioned internal candidate. Freeze final passing code/tests before building;
do not overlap packaging with unfinished qualification or change inputs mid-run.
Preserve candidate 2 and all failures.

**DP3 - Installed gate:** after that later approval, repeat the 27 native Hermes
cases and five TLS probes on the exact extracted artifact, plus the original
slow-header-alone/load gate on installed libraries. Verify hashes/receipts,
restart, secret cleanup, audits and resource ownership. Review the complete
results; source passes or the old artifact's passes do not qualify a new ZIP.

**DP4 - Live boundary:** passing offline gates still does not authorize an
external transport, real credentials, spending, customer data or real calls.
Those need their own reviewed checkpoint. Trusted-runtime limitations and the
unproved provider framing allowance remain unchanged.
