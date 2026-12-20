# R1 Frozen-Candidate Timing Trace

Date: 2026-12-11

Status: the user approved one bounded observational trace, with no rebuild,
runtime-behavior change, threshold relaxation or real API calls. All three
planned observations completed. The slow-header failure is reproduced and
localized. Readiness remains unaccepted; no runtime fix was made.

## Scope And Preservation

Used the existing extracted candidate `0.0.0+r1.offline.tls.2` and its bundled
Python, dependencies, tokenizer and TLS adapter. No methods were replaced,
monkey-patched or edited. The external observer
`scripts/trace_maya_r1_timing.py` uses Python's call/C-call profiling callbacks
and in-memory timestamps; trace files are written only after the operation.
Profiling adds overhead, so these are diagnostic observations, not acceptance.

Exactly three observations ran, with no automatic repeats:

1. Normal response, existing two-second control budget.
2. Slow headers alone, existing 0.15-second transport budget and strict
   less-than-one-second dispatch criterion.
3. The same slow headers under two explicitly bounded read/hash/compress worker
   processes. They ran for 8.051 and 8.440 seconds, using 7.859 and 8.203 CPU
   seconds respectively. This is a defined workload, not a recreation of the
   unrecorded load during the original failure.

This traces the actual Maya gate and the local fixture used by the failing unit
path, including the existing policy, memory receipt, tokenizer, approval and
campaign checks. It does not run another Hermes acceptance matrix: Hermes was
not executing inside the failing unit case. The normal control validates a
synthetic response, not a delivered/native conversation completion. All cases
make one local request; no response is delivered to a user or Hermes in this trace.

Evidence: `.codex-build/r1-timing-trace-20261211/`, with `freeze.json`, three
`trace.json` files, `analysis.json` and `completion.json`. The completion receipt
confirms all 6,322 extracted payload files, the ZIP and the reused disposable
certificate files are unchanged. Original failed evidence is unchanged.

ZIP SHA256 remains:
`f6400020a5027ef1432cb882fdf072964be338ba1752f2932dccf85b9f3803eb`.
Manifest SHA256 remains:
`4907f5a5b57773c202b096ef3d69b47ac1dff4ac8b883844dd584aca8a717705`.

## Measured Localization

Durations are milliseconds. Connection includes TLS; status/header spans contain
nested status-line and header-line reads and must not be added to them again.

| Phase | Normal | Slow alone | Slow with load |
| --- | ---: | ---: | ---: |
| Whole dispatch | 76.323 | 1057.428 | 1083.335 |
| Context/connection construction | 3.607 | 2.235 | 2.772 |
| TCP connection plus TLS | 49.299 | 32.960 | 40.134 |
| TLS handshake itself | 10.263 | 8.957 | 13.463 |
| Request write | 7.891 | 5.575 | 5.887 |
| Response status/header reading | 5.911 | 1014.349 | 1031.828 |
| Watchdog lateness after recorded deadline | Not fired | 1.950 | 11.037 |
| Watchdog interruption routine | Not fired | 0.607 | 0.437 |
| Owner finish/cleanup routine | 1.854 | 1.102 | 0.973 |

Both slow observations fail the unchanged one-second criterion. The expected
`upstream_uncertain` result is preserved, with one dispatch, no answer delivery
and no retry. Tokenizer/policy preflight occurs outside these dispatch spans.

### Decisive Sequence

Slow headers alone, relative to dispatch entry:

- Recorded deadline: 151.887 ms (150 ms after connection-object setup).
- Watchdog `abort()` entry: 153.837 ms.
- `interrupt_socket.shutdown(SHUT_RDWR)` call: 153.958 ms.
- That native call emits a profiling **c_exception**: 154.400 ms.
- `abort()` returns: 154.443 ms. The existing `except OSError: pass` swallowed
  the interruption failure; no successful interruption is established.
- The fixture continues sending its header bytes after the attempted shutdown.
- Status/header reading returns at 1056.218 ms, about 902 ms after abort returned.
- `finish()` takes only 1.102 ms; dispatch returns at 1057.428 ms.

The loaded observation shows the same pattern: shutdown raises, header reading
continues approximately 918 ms beyond abort, and cleanup remains below 1 ms.
Load adds some latency but is not necessary to reproduce the failure.

## Conclusion And Limits

The main delay is in `HTTPConnection.getresponse()` / `HTTPResponse.begin()` /
`_read_status()` / `_read_headers()` **after the watchdog's interruption failed**.
It is not delayed watchdog startup, credential resolution, tokenizer work, TLS
handshake or owner cleanup. The adapter sets a socket inactivity timeout before
entering that header reader, but does not recheck its absolute deadline within
the library's multi-read header operation. The fixture supplies another byte
every 25 ms, so individual reads continue while the overall deadline is expired.
The next explicit `remaining()` check rejects only after headers finish.

Relevant frozen-source locations, identical to the working-tree source:

- `src/project_maya/r1_offline_tls.py:49`: cancellation socket duplicated before
  connection/TLS setup. This ordering is a fact, not yet a proved explanation
  for the native shutdown error.
- `src/project_maya/r1_offline_tls.py:61`: interruption call.
- `src/project_maya/r1_offline_tls.py:62`: interruption error ignored.
- `src/project_maya/r1_offline_tls.py:139`: blocking status/header operation.
- `src/project_maya/r1_offline_tls.py:145`: next explicit absolute-deadline check.

The trace captures that shutdown raises, but not its numeric Winsock error or
the exact cause of that native failure. Do not claim a specific Windows error,
invalid-handle cause, or that moving the duplication will necessarily fix it.
No fourth experiment was made to obtain that code.

This identifies a Maya timeout-handling defect on the tested Windows transport
path, not a Hermes compatibility failure or a fundamental product infeasibility.
The approximately one-second delay follows the fixture's completed header stream,
not a demonstrated universal maximum; a longer trickle could extend it further.
The source gate and previous failure remain open. No acceptance labels, deadline
values, runtime files, production gate or accepted package were changed.

## Proposed Next Decision

Review a focused correction contract for (1) a demonstrably effective, safely
owned interruption path whose failures cannot disappear, and (2) an absolute
deadline that remains effective while status/headers are parsed. Preserve
single-attempt/uncertainty semantics and the same acceptance criteria. Include
the native interruption error in bounded, secret-safe diagnostic evidence.
Do not replace Hermes, return to AppContainer work, loosen the limit or issue
another candidate without that explicit correction decision.
