# W2-C final 20-observation continuation

Status: source review only. The operator accepted the 74 completed cases and
approved an operator-readiness correction. No execution authorization.

The original gate `.codex-build/r2-w2c-completion-3` completed 74 cases, then
stopped at C05a after a missed manual approval. The child correctly expired
the review, committed no binding, naturally exited 2 and closed its process
handle and capture within 30.095 seconds after the challenge opened. The
original gate remains formally incomplete. Its last 19 cases were not run.

The accepted result is pinned at
`1886619ca83fdcba215f2d30ce8de456d7029905b0d6964a019e40caab1c505f`.
All 75 case evidence manifests (including the failed C05a) are indexed in
`maya_r2_w2c_gate_prefix_evidence.json`, SHA256
`11abfc123c7eeb3cd0e7f35389fb49f427d23cbad0a2cec0e341a557a04ca98d`.
The 12,700 listed evidence hashes, original run freeze, spent approval and
144-input gate source archive remain mandatory. The new continuation reads
and checks those files as evidence only; it never opens the old databases
with SQLite or reuses their state. All original qualifications and R1
campaigns also remain pinned. Prior source archive:
`.codex-build/r2-w2c-gate-before-manual-continuation`.

The new runner announces each case with START. At C05a, after initialization
and enrollment have closed and before launching the bind child, it visibly
pauses for the operator to type `READY` in Window A. This checkpoint is only
readiness, not approval. No challenge, child, approval deadline or cleanup
timer is active during the pause. The readiness record is retained and joined
to the fresh child start and challenge opening. Any other input or EOF stops
the continuation. After READY, the existing independent Window B submission
and 30-second deadline remain unchanged; no automated human approval.

The runner executes only the exact 20-case suffix C05a-C06o under a new
approval and output root `.codex-build/r2-w2c-gate-continuation-1`. The 74
accepted cases remain historical results, not newly executed cases. A complete
20-case suffix may yield a consolidated 94-case result only with verified
prefix and suffix evidence. No original stimulus or expected result changes.
Only the parent runner, scoped approval output locator, and historical prefix
binding are changed. No product mechanism, SQLite inspection, policy or
expiry change. Stop at the first failure; no automatic rerun. A separate
source review and run approval are required before launch.
