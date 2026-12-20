# S-A Source Iteration: Stop Before Acceptance

The user requested completion and one full 111-case execution. The full gate
was not completed or executed. No qualification is claimed. Prior evidence and
the matrix remain unchanged.

Additional source changes include host-pinned profile/ownership configuration,
provisioning receipt validation, an enrollment helper, multi-target operation
journal registration, source context scope checks, a synthetic serialized HTTP
listener entry, owned-process supervisor cancellation and fixture command entry
points. The test module `test_r2_sa_configuration.py` adds source probes of
configuration and initialization. Actual console orchestration, clean supervisor
reconciliation, all maintenance/readback fault mappings and complete 111-case
execution remain unqualified or unfinished.

One source-probe execution (not S01-S07 acceptance): 17 passed, one failed,
zero skips. Failure: `test_supervised_initialize_enroll`, which reached
`win32job.CreateJobObject(None,None)` in `r2_snapshot_supervisor.py:28`.
The installed Windows binding raised `TypeError: None is not a valid string
in this context` before owner process creation. No further correction or rerun
was made. This is an early supervisor API contract mismatch, not evidence
about Hermes or immutable context. The repeated incomplete implementation
iterations and this pre-execution failure trigger a deliberate stop for review.

Evidence `.codex-build/r2-sa-source-probes-2.xml`, SHA256
`35f6e0a034ec65b57f59b9d77eefb7e24276ef4c37132492c3c1352452799643`.
Frozen matrix SHA256 unchanged:
`4893b2d309549d1363e433db9f6eb02481d8c7abf71e91d7433ba3284cb76f0f`.
Read-only R1 verification confirmed all nine spent roots, eight reservations,
prior debit pins and final ledger hashes; no active approvals or credentials.

No real data, builds, key setup, activation, native Hermes turn or provider
API calls. No S-B/S-C advance. Do not mistake this source work or its tests
for the full gate, and do not automatically resume an unbounded loop.
