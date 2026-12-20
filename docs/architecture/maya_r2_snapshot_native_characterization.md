# R2 Path B Native Characterization: Stopped At Discovery

The operator approved the bounded P01-P06 experiment, not a production
implementation. The existing R2 source, Hermes pin, extracted package and
all earlier evidence remain unchanged. A disposable harness is at
`scripts/r2_snapshot_probe.py`. It uses governed synthetic R2 retrieval,
an in-memory context passed via child stdin, the real native memory plugin
loader, an existing offline request gate and a dummy-only loopback receiver.
No real data, key, activation, provider API or package build occurred.

## Retained execution

1. `.codex-build/r2-snapshot-native-1`: pre-child setup failure. Windows
   subprocess audit event supplied `None` for executable because it was not
   explicitly passed to Popen. The guard rejected launch; no native turn.
   Freeze SHA-256: `2e04c52c0672adf2bde9241573a2e68c6a3c3fc1c14215dadf3307ed299c5182`.
2. `.codex-build/r2-snapshot-native-2`: explicit frozen interpreter argument;
   the native child started and created/closed its SDK client, but the memory
   manager was absent. The positive control failed at P01 with child exit 1.
   Freeze SHA-256: `737e114f9dfd9c5494179eccc7abed72e5fd787f4963021acf61a95431d103e9`.
   Positive report SHA-256: `295c6402b6c3faa64ff22b7014fc8f12eb0fd3498e0207a482bf5a99d2107c62`.

Host retrieval did succeed: the audit proves denied candidate refusal and
authorized Acme recall; the frozen context was prepared, logical business
contents unchanged. Native requests, reviews, reservations, receiver sends
and delivery all zero. No successful model turn is claimed. The native report
is empty because the manager lookup failed before result fields were populated.

## Localized cause and proposed bounded correction

The installed `plugins/memory/__init__.py` function `_is_memory_provider_dir`
accepts a user plugin only if its `__init__.py` contains the literal
`MemoryProvider` or `register_memory_provider`. The experimental entry was
`from maya_snapshot_probe_provider import SnapshotProvider`, which contains
neither. This explains why the native loader did not recognize the plugin.
The previously accepted Stage 3 entry imports `PilotMemoryProvider` and
meets this discovery condition.

Propose naming the experimental provider `SnapshotMemoryProvider` and
updating its generated import, with a discovery diagnostic before the turn.
No Hermes or existing Maya runtime change is necessary for this correction.
Preserve both earlier runs and use one new versioned evidence directory only
after explicit approval. Do not change the fixed case expectations. The
experiment is not the authority/ownership/audit redesign; those requirements
remain unqualified.

At the original stop P01 failed; P02-P06 were not executed as acceptance controls.
Read-only R1 verification
passed: nine spent roots, eight reservations, prior debit bindings and final
ledger hashes, with no active approval or credential.

## Approved discovery correction and rerun

The operator subsequently approved the discovery-only correction and one rerun.
Only the disposable harness changed: `SnapshotMemoryProvider` replaced the
old experimental class/import name, a native discovery diagnostic was added,
and a fresh output directory was selected. Source SHA-256:
`d8ebcd3bbc3bf75c887509fcb6cf42c55db67488445c38028cc157136b49ae22`.
No change to the frozen Hermes package, Maya runtime or fixed expectations.

One run completed with all eight fixed cases passing, no retries. Evidence
directory `.codex-build/r2-snapshot-native-3`; freeze SHA-256
`5f2877dcd15f2aeb1ffc32643959e56f89de9786ef642bc5656f4e8157256448`;
results SHA-256 `8386161ee3388f8bfecd640aed415948fb220e19f49a42022351b4ebcc5d7561`.

| Case | Reason | Reviews | Fixture sends | Delivery |
| --- | --- | ---: | ---: | --- |
| positive | completed | 1 | 1 | yes |
| paraphrase | completed | 1 | 1 | yes |
| missing | memory_context_mismatch | 0 | 0 | no |
| changed | memory_context_mismatch | 0 | 0 | no |
| foreign | memory_context_mismatch | 0 | 0 | no |
| expired | memory_context_mismatch | 0 | 0 | no |
| cancel | cancelled | 1 | 0 | no |
| restart | memory_context_mismatch | 0 | 0 | no |

P01: native discovery and initialization observed in all cases. P02-P03:
positive and paraphrase returned the exact prepared text digest, passed native
context/wire checks and completed with admitted citation. P04: intentionally
missing, changed, foreign and expired child context prevented fixture send.
P05: one native request per child, no tools, retry or business-memory change;
child audit hook prohibited SQLite connections; no denied canary in native
request. P06: cancellation before send and old-context re-use in a fresh
Hermes child both blocked. All children exited naturally with code 0; closed
listener probes passed, reservations equal sends, and input hashes were
rechecked at completion. Existing R1 audit and paid trials are unchanged;
read-only verification again passed for nine spent roots/eight reservations,
no active approval or credentials.

These are bounded compatibility results, not R2 acceptance. Model and binding
approval use synthetic fixture responses, not independent human approval.
Restart is a fresh child/session/turn in the same host experiment, not an
independent host reboot. Expiry tests an already-expired child context, not
expiry between every effect. The harness retains collection ownership but
does not qualify pre-open locking, durable pre-effect audit readback, source
proof freshness through all effects or the complete cancellation matrix.
Transport is local HTTP fixture only, not TLS readiness. No real data, builds,
key setup, activation or provider API calls. Review before adopting Path B.
