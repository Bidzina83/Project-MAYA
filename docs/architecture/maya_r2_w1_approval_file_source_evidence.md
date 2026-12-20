# Revision 6 approval-file source implementation

Operator approved implementation and focused source-only tests, not W1
execution. The new source runner uses ordinary process handles, DEVNULL
stdin and regular output files. It reuses the W1 sequence and assertions.
The host publishes an immutable review challenge and the runner independently
checks the displayed review against it. The human-only helper publishes an
exclusive decision. Host checks the frozen run/command/config binding, exact
challenge bytes, display, nonce, timing and cancellation, durably consumes
the decision and records the terminal decision before returning authority
to the existing model/binding gate. No new provider or business DB path.

Final source-only gate: **34 passed** (16 new approval-file controls and
18 retained manual-input regressions). New controls cover approval, denial,
stale nonce, malformed file, foreign binding, early submission, expired
submission, missing submission, cancellation, changed challenge, duplicate,
consumption write failure, wrong path, wrong run, no overwrite and changed
configuration. AST syntax checks passed. Fixtures use synthetic local files,
injected clock and cancellation, not actual human input or native Hermes.
Integrated W1, real helper/runner timing and abnormal lifecycle remain
unqualified. No W1 process or fixture collection was started.

Source checkpoint SHA256:

| Source | SHA256 |
| --- | --- |
| `check_r2_w1_approval_file.py` | `45bb900f0602a193e6f6e2cc97a9a77941cbe83d4b418b58a7202686172da920` |
| `r2_w1_approval_file.py` | `ea20dde4ed85f17eb89689df23d97d3deba67f3f24a68d4dfd1c20d1c6840126` |
| `r2_w1_submit_decision.py` | `8d1e13d5bf5f6294007d3d7270f00a5429eda25b2b7712d7c0bea2096e7af6ec` |
| `check_r2_w1.py` | `5759617b05831b3b20a371a6f86168bc204f101ca7466172750cb1c5d53653b3` |
| `r2_w1_workflow.py` | `2c156216b7788f6f035a73ae5e341cf7d8ccd505ccb0705d204b785fff573ff7` |

Prior sources preserved in `.codex-build/r2-w1-approval-file-source-before`.
Read-only check found zero changes to nine historical R1 ledger hashes;
the fresh approval-file run root remains absent. No W1 execution, package
build, credentials, activation or provider API calls. Review source and
evidence before separately approving W1.
