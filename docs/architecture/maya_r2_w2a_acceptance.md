# W2-A accepted bounded authority evidence

The operator accepted W2-A after the consolidated review of its single
authorized execution. All **48/48** observations passed, with no failure or
unresolved final integrity check. DP-A is satisfied for the bounded synthetic
scope. W2-B design only is authorized; no implementation or execution follows
automatically. Do not repeat W2-A.

Evidence: `.codex-build/r2-w2a-authority-1`, run
`498ba0c8f03c43b79f10c88b5b46e77a`. The [corrected mapping](maya_r2_w2a_executable_mapping.json),
[source freeze](maya_r2_w2a_source_freeze.json) and
[correction record](maya_r2_w2a_corrected_source_review.md) remain unchanged.

| Evidence | SHA256 |
| --- | --- |
| `results.json` | `3fa14b350912a7a88c88807725db00b2feecf00e352a01106f282843a37996b3` |
| run `freeze.json` | `98742fae760179bd3da4d76dd59e7a22499cb1db6edb19687ed0e56b7915f8f1` |
| reviewed source freeze | `d2bd60e3348ad41d0a761a3a17b347d88e2f256f6378c427320a2f59389a0695` |
| executable mapping | `d23a03920ac69624fefa817b97d52e1507d8343c02023507b9dbdcf794eefcf1` |

Independent review verified 1,791 evidence hashes, 57 host commands, natural
exit, lock reacquisition, capture and handle closure, and all 77 frozen source
hashes. All nine spent R1 ledger hashes matched accepted W1. The original
W1 12/12 and earlier W1 failures remain unchanged. There were five observed
binding commits (S03.01, S03.10 first, S03.11, A01 and A02); the two required
human approvals in S03.01 and S03.11 led to independent Acme-only reads.
No model invocation or native child launch occurred in W2-A.

| Expiry observation | Notification from opening | Capture closed from opening |
| --- | ---: | ---: |
| S03.03 | 30.039 s | 30.083 s |
| S03.11 first | 30.026 s | 30.092 s |
| A05a | 30.416 s | 30.481 s |

All remained within the unchanged 30/34/45/90-second contract. Duplicate
submission had one winner; late publication was refused in both A05 cases.
Four named persistence fault substeps left the collection unchanged. V1 and
the explicitly approved synthetic schema-2 marker fixture were refused with
unchanged file hashes. This does not qualify historical V2 migration.

W2-A qualifies 37 historical S01-S03 entries plus 11 additional approval
observations. It does not qualify memory lifecycle, restore enrollment,
cross-process ownership failure, general crash recovery, native Hermes or
production readiness. Trusted-runtime limitations remain unchanged.

Next: [W2-B lifecycle and independent ownership design](maya_r2_w2b_lifecycle_ownership_design.md).
No real data, package build, credential setup, activation or API calls.
