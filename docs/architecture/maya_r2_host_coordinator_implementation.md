# R2 Host Coordinator: Partial Source Evidence

2026-12-19. The operator approved the host integration contract and its fixed
offline sequence. This execution is **not** acceptance of that contract.
No real documents, provider calls, keys, activation or package builds occurred.

## Source changes

- `memory/r2_store.py`: fresh schema 3 and persistent random collection ID;
  restore renews the ID, leaves authority unbound and preserves logical data.
- `memory/r2_business.py`: old caller-supplied binding route refuses; collection
  binding includes the persistent ID and destination.
- `memory/r2_host.py`: pinned host policy review, exact administrative grant,
  fresh console challenge, pending operation and binding receipt; dedicated
  owner command queue and adapter for the existing loopback prefetch handler.
- `tests/test_r2_host_coordinator.py`: seven initial bounded probes.

## Observed evidence

One execution, in H01-H07 order, with `pytest -x` on the Windows host:
7 passed, 0 failed, 0 skipped, 44.72 seconds. The H03 test drives a Windows
pseudoconsole including approval, denial, stale input and no input. The H06
probe uses the actual existing loopback prefetch HTTP handler, not Hermes.
H07 exercises cancellation while the owner is blocked and refusal of competing
maintenance before that owner exits. These are individual probes, not full
coverage of every clause in the approved table.

Frozen SHA-256 values at execution:

| File | SHA-256 |
| --- | --- |
| r2_host.py | 52609b325208ff862ad3c948092c89020993417a1a167a5dba1600a2ada86eae |
| r2_business.py | ac24d27a335a52d566ac84f2047655ac92e1df95a75eada144eaf931bb6c79c9 |
| r2_store.py | b294ebb1abcd9ee256bd8438202ee96758edca1d47e54013648e714e3ef2a9ab |
| test_r2_host_coordinator.py | 73d891c8017690c813468370b6af2ac56fc886f412760be30e9db83da9a16625 |
| .codex-build/r2-host-coordinator-1.xml | abcd07190366b883c0ea3901a0ed2a0987da95732da52e3438f98666b808f3f1 |

Read-only R1 verifier separately succeeded: nine spent roots, eight reservations,
no active approvals or credentials, prior debit bindings and final ledger hashes
verified. No spent state was changed.

## Gate disposition: incomplete; stop before native turns

The initial probes did not establish the whole contract. In particular:

- H01-H02: missing full malformed-config, fresh/restored scope and prospective
  self-grant cases. The host composition root is not yet fully integrated.
- H03-H04: real console probe passed, but complete moved-path, missing-marker,
  restart and joined durable receipt coverage is absent. Maintenance bind still
  uses a caller-owned service rather than the dedicated owner opening the store.
- H05: only terminal fault tested; complete intent, decision, commit, readback,
  receipt/report and reopen matrix remains unexecuted.
- H06-H07: existing HTTP handler, proof lookup, cancellation and competing-lock
  probes passed; full identity/late-request, deadline, unresolved-join and
  release-order matrix is missing.
- H08-H13: native R2 gate profile, proof checks through send and delivery,
  strict response protection and full end-to-end cases are not completed or run.
- H14: old regression fixtures still invoke the now-retired bind method and
  require adaptation to independently reviewed synthetic policy. The 42+49
  regressions and context validation were not run in this gate.

Do not treat the seven green tests as H01-H07 clearance. The fixed integrated
gate remains incomplete; H08-H14 are withheld. Preserve this execution and
review the remaining implementation and evidence obligations before any further
gate execution. Batch B, real data and production activation remain blocked.
