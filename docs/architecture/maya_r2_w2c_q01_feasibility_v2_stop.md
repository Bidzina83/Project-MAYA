# Q01 Version 2 - stopped after copy inspection

One authorized invocation, exit 2. No rerun. The historical loader passed
preflight. The worker naturally exited 2; parent observed process-handle and
capture closure before the original deadline. The overall qualification is
not passed. The operator's one-attempt approval is spent.

- Frozen source SHA256: `dde17d8031d075da685320bd01c8def129bc3fcd3aaf1d16f6dda7e4591f39a6`.
- Approval SHA256: `bd62d3faceefb26f53f2edfc3c376963376b8a27631ceaf640f068d8222db515`.
- Evidence root: `.codex-build/r2-w2c-q01-feasibility-2`.
- Results SHA256: `19a7aee57968325a68fa3e29720ae345fcf70e05555d2425780b7648b427669b`.
- Failure phase P6, worker `KeyError: 'destination_role'`; parent `worker_failed`.

The retained worker evidence reports successful WAL initialization, a clean
original after writer closure, valid access-boundary comparisons, a copy with
distinct file identity but equal 65,536-byte size and SHA256, one read-only
SQLite copy connection attempt/open/close, integrity `ok`, and no pending
records. Copy-only sidecars were observed: 0-byte WAL and 32,768-byte SHM.
The worker records successful copy cleanup, no residue and identical original
before/after inventory. The original SHA256 is
`efe9222c49023a95f5989dc85d020986beb883819e2113354a1c77c3646c9452`.

The frozen trace validator accesses `destination_role` unconditionally on
heterogeneous file events. Native probe and access-boundary observations
omit that field (ten recorded events); this yields the reported KeyError.
The parent did not reach its independent P7 original/readback qualification.
These are retained partial positive mechanism observations, not a completed
Q01 pass or W2-C acceptance. No validator correction or offline replay was
performed in this invocation.

Post-stop hash verification: all 22 result evidence entries, all 113 parent
source entries and nine spent R1 campaign ledgers match. No Q02-Q10 or W2-C
gate output exists. All previous evidence remains unchanged. No package,
credential or provider call. Stop for explicit review under the agreed rule.
