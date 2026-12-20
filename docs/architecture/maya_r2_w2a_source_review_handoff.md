# W2-A source review handoff

The previously incomplete source inventory is superseded for review by the
[executable mapping](maya_r2_w2a_executable_mapping.json) and
[source freeze](maya_r2_w2a_source_freeze.json). The earlier
[incomplete status](maya_r2_w2a_source_status.md) remains historical evidence.
The 48 observations have executable mappings, not passing results. No W2-A
command, fixture, approval helper or acceptance case has been executed.

## Implementation and evidence

- S01 (19): independent pinned configuration, target checks, legacy schema
  refusal, restored identity, initialization/enrollment/normal-read sequence,
  altered receipts and incomplete journals. Restored-state preparation uses
  an isolated distinct snapshot, not W2-B product restore qualification.
- S02 (7): exact administrative grant, prospective policy, direct legacy
  call refusal, first-match deny, malformed policy and review cancellation.
- S03 (11): actual operator approval in S03.01 and S03.11, synthetic decisions
  in the other mapped cases, denial/expiry, stale and early decisions, scope
  changes after consumption, cancellation and consumed-decision replay.
- A (11): evidence join, two independently started competing helpers,
  foreign challenge variants, a genuine disposable junction, serialized late
  submission, four persistence/readback fault substeps and replay refusal.

`scripts/check_r2_w2a.py` is the entry point for the later gate. Every tested
command uses a fresh host process and an independently pinned config/policy.
The harness records fixture identity, readback, process exit, cleanup, lock
reacquisition, audit/journal facts and per-observation evidence hashes. A
successful binding requires an independent join of the review bytes,
challenge, display receipt, accepted decision, consumption, terminal,
business-marker write, audit and receipt. Independent protected content
readback by the fixture is separate from the tested command's trace.

The V1 fixture uses the existing V1 retriever. The V2 case deliberately uses
the prior schema-version marker fixture approach found in
`tests/test_r2_sa_configuration.py`; it tests refusal of a schema-2 marker,
not compatibility with a historical V2 database layout. This is a specific
review limitation, not evidence of a successful migration or restore.
A03d has two expected diagnostics: helper `redirected_path`, host `cancelled`.
S01.09/.10 emit `wrong_r2_schema`; S01.13 emits `missing_r2_authority`;
S01.19 emits `operation_unresolved`. These exact branches are pinned in the
source mapping and must be reviewed against the semantic matrix.

## Static verification only

- Four modified Python source files parsed without syntax errors.
- Mapping inventory returned 48 rows in the approved order and no unmapped IDs.
- All nine spent R1 ledger SHA256 values matched the accepted W1 freeze.
- The accepted W1 result remains 12/12; no new W2-A output root exists.
- The execution-approval record does not exist. The runner requires separate
  affirmative approval bound to the exact source-freeze SHA256 and checks
  the frozen files before running anything.

Next: consolidated source and mapping review, including the V2 fixture
limitation and all timing/fault assertions. Do not run the gate until the
review and separate execution authorization are complete. No real data,
build, credentials, activation or provider calls are authorized.
