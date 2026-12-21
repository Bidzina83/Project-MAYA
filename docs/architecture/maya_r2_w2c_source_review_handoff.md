# W2-C source and mapping handoff for review

Status: source candidate and mappings only. The operator approved the four
clarifications and implementation, not execution. All 94 identifiers are
represented in the dispatcher and frozen JSON mapping; no observation has
been executed or qualified. The separate SQLite read-only qualification
also remains disabled. No provider, key, build, activation or real data.

## Source candidate

- `src/project_maya/memory/r2_recovery.py`: versioned complete affected-set
  manifest, retained origin/tip references, original authority/audit joins,
  started/closed and ACK evidence, effect readback, completion publication,
  exact maintenance authorization and read-only reconciliation.
- `r2_snapshot_owner.py`, `r2_business.py`: connect existing bind, provision,
  enrollment, mutation and publication paths to the reviewed journal factory
  at the trusted composition root; retain the historical factory default.
- `scripts/r2_w2c_host.py`, `scripts/check_r2_w2c.py`: ordinary child process,
  bounded approval-file exchange, observed exit/handle release, deterministic
  fault hooks and independent effect inspection. No Hermes runtime changes.
- `scripts/r2_w2c_cases.py` and
  [94-case mapping](maya_r2_w2c_executable_mapping.json): explicit case,
  fixture, fault, dispatch and expected classification/checkpoint.

## Approved clarifications

1. Read-only SQLite qualification is a separate default-off source gate in
   `scripts/check_r2_w2c_readonly.py`. Q01 exercises actual quiescent WAL-mode
   initialization and read-only observation with unchanged DB and no sidecars;
   Q02-Q04 exercise refusal for each retained WAL/SHM/journal artifact and
   check unchanged physical bytes. The qualification must precede W2-C.
2. Historical completion joins operate on operation-time evidence; the current
   target's latest tip/fingerprint is checked separately, rather than comparing
   current DB contents to obsolete restore/backup snapshots. Cross-profile
   history is not rewritten to match the current profile.
3. C01/C02 mappings pin the intended refusal checkpoint independently of the
   common `operation_unresolved` result. Corruption stimulus and earlier
   unmodified fixture bytes are retained separately.
4. Binding expiry at the precommit check emits notification independently of
   whether the file decision was already consumed. S05.11 waits for the actual
   deadline and verifies the 34/45/90-second limits.

## Review limits

This is a sizable first source candidate, not acceptance evidence. Static
parsing and the exact 94-entry inventory check do not demonstrate that each
case will reach its intended fault boundary. Review the actual mappings and
implementation, including the correctness of fault isolation, collective
history checks, observer and inspection authority, before any qualification.
In particular the quiescent read-only Windows SQLite behavior is an explicit
unverified prerequisite. Do not interpret it as proof of generic crash
recovery or power-loss durability. No source freeze should be treated as a
grant to execute; both qualification and gate require separate exact approval
records that have not been created.

The old W2-B freeze and 85 input bytes were archived and verified under
`.codex-build/r2-w2c-w2b-source-before`; previous evidence files and spent R1
ledgers have not been edited. The frozen design and 94-observation matrix have
not been modified. A later authorized run uses only a new output directory
and stops at the first failure under the existing stop rule.
