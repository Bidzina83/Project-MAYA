# R2 Host Coordinator Correction: Bounded H01-H07 Evidence

The operator approved one focused correction and one H01-H07 execution.
The original seven-test run and its hashes remain intact. This record is
source evidence, not product acceptance or authority to execute H08-H14.

## Correction

- HostCoordinator loads a pinned administration configuration at startup;
  bind accepts only collection ID, prospective version and canonical policy
  bytes. The former binding API still denies. Schema validation rejects
  malformed rules, self-binding and wildcard disclosure rules.
- A dedicated maintenance thread opens the store and performs console review
  and binding under its lease. Turn owner and maintenance bind close their
  store before returning the operating-system ownership lock.
- Binding intent, decision and terminal use matching collection, actor,
  operation and review hashes. Durable audit readback and receipt readback
  precede acknowledgement. Faults retain pending and committed/uncertain facts.
- Existing loopback prefetch handler calls the R2 publication guard immediately
  before granting context; cancellation or admission of the model turn denies
  publication. Command timeout stops the owner and signals cancellation.
- Prior regression fixture sources were adapted to the new bind entry and
  explicit synthetic read permissions. Their execution belongs to H14.

## Fixed gate results

One ordered execution with `pytest -x`, no corrective retry: **15 passed,
0 failed, 0 skipped**, 63.11 seconds. Evidence:
`.codex-build/r2-host-coordinator-2.xml`. SHA-256:
`ace409cf4f7a3f066d578a1afe016f9fd6976ebc090fd6e171193b9fd11b7dd0`.

| Control | Tests | Observations |
| --- | ---: | --- |
| H01 | 1 | Unbound denied; missing, changed, malformed and wrong-actor config denied; candidate/record access guard |
| H02 | 1 | Manufactured legacy grant, empty/wildcard admin, prospective self-grant and wildcard recall refused |
| H03 | 1 | Actual Windows pseudoconsole deny, timeout, stale and approval; displayed rights, measured 30-second window, cancellation and consumed coordinator |
| H04 | 1 | Bound marker, matched durable audit, receipt, repeated bind refused, reopened policy, restored identity/logical equality, moved and missing marker refusal |
| H05 | 7 | Intent, decision, commit, readback, terminal, receipt and audit-readback faults; pending reopen denial where applicable |
| H06 | 2 | Actual HTTP prefetch, proof check, wrong identity/route/question, foreign facade, competing mutation and cancellation before HTTP context publication |
| H07 | 2 | Full one-command slot, cancellation and deadline, unresolved join retains ownership, subsequent successful release |

Frozen file hashes before execution:

| File | SHA-256 |
| --- | --- |
| r2_host.py | ef68f5b5d69a916d913bc1af13473f8f3d835d2f63e20f4d2fa2768e9861c58b |
| r2_business.py | 5df5176bc2e34fd985cf5497aac4336e10f655ecdcc2dc06f7a7e94fd03d590f |
| r2_store.py | b294ebb1abcd9ee256bd8438202ee96758edca1d47e54013648e714e3ef2a9ab |
| pilot_model_gate.py | 0c9feb5e79324e12597acc48d970b92693e834156c1b91eb0b94dc15b8681353 |
| test_r2_host_coordinator.py | d377383d4c913c9f0f14e1853b3b4e630305e5d99cccbbb4dc2da15b6266feb8 |
| test_r2_batch_a.py | 3528ee6e85f42997e38955d9af3429539526de5967d906709b7c5bfb8eaae72e |
| test_r2_collection_boundary.py | 62308ea4229ce9b663a2092ace58b845f69a5346e748ff35fd2ef084c55bf952 |

Read-only R1 verification passed: all nine spent roots, eight reservations,
prior debit bindings and final ledger hashes verified, no active approvals
or credentials. No spent campaign modified.

## Limits and disposition

This run does not demonstrate actual native Hermes callbacks, model send,
delivery or child-stop behavior. Maintenance bind uses the owner thread;
other lifecycle methods remain to be composed into the host workflow for H13.
The startup configuration is synthetic fixture provisioning, not production
provisioning. H06/H07 do not independently instrument every lock-release
ordering or late-handler interleaving. H14 regression fixtures and context
validation are not executed in this gate. Review exact clause coverage before
any advance; do not imply architecture qualification from the green count.
No real data, package build, key setup, activation or provider API calls.
