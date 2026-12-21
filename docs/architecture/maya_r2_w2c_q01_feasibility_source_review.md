# Q01 feasibility - separate source review handoff

Status: one synthetic observation implemented for review only. No execution
approval, run directory, new runtime, key, build or provider calls.

The [single mapping](maya_r2_w2c_q01_feasibility_mapping.json) pins the existing
positive R3-Q01 shape, exact synthetic actor/target grant, expected empty
schema-3 WAL state, seven evidence phases and one 90-second overall window.
The [entry point](../../scripts/check_r2_w2c_q01_feasibility.py) never calls the
ten-control `main` or full W2-C gate. It reuses frozen `owner_for`, SQL/file
trace hooks, `inspect_locked`, existing gateway/audit, `validate_row`, and
`release_process_handle`. Only fixture orchestration and evidence capture are
new. It deliberately does not change the frozen `run_control` function's
per-invocation deadline or its authority generator.

The parent materializes the exact scope from the frozen mapping before the
worker exists, pins it in the startup request, and passes the same deadline
through the actual owner to copy inspection. The worker cannot select its own
authority, target or case, consumes an exclusive fresh-run claim, and rejects
network/process operations. Parent independently observes natural exit and
handle/capture closure, revalidates the positive observation and exact audit,
reacquires the original lock and verifies physical inventory without SQL.
Named phase checkpoints retain partial evidence; failure or timeout does not
enter another observation. A final result publication failure is recorded
separately and cannot pass. The output root is new and never reused.

Review the exact [source freeze](maya_r2_w2c_q01_feasibility_freeze.json) and
mapping before any execution approval. The approval must contain exact
observation ID, source freeze SHA256, mapping SHA256, corrected parent freeze
SHA256 and actual frozen runtime provenance; no broad approval is created.
The approved 90 seconds includes inspection, closure and final evidence checks;
failure is a stop, not grounds for extending the timeout. The original Q01
failure and the two unresolved Revision 3 review findings remain unchanged.
No remaining control or full-gate credit is implied.

All previous product source and mapping files remain unchanged. The corrected
113-input parent freeze and original Q01 files remain preserved; archived
109-input Revision 3 and 103-input Revision 2 remain available. The nine spent
R1 ledger hashes are checked as files, without opening historical SQLite state.
No test or executable was run during this handoff.
