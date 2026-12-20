# W2-A source implementation status (not complete)

The operator authorized source implementation and freezing all 48 executable
mappings for review, explicitly prohibiting gate execution. Implementation is
partial; the source runner is deliberately disabled while its mapping contains
unqualified entries. No authority test or W2-A fixture was executed.

Added `scripts/r2_w2a_authority.py` (isolated fixture and host-command source),
`scripts/check_r2_w2a.py` (inventory and preliminary orchestration),
`scripts/r2_w2a_submit.py` (operator-only helper), and
`docs/architecture/maya_r2_w2a_executable_mapping.json` (48-row candidate
inventory with proposed raw diagnostics). The approval-file adapter has an
explicit W2-A scope and required source inventory; existing W1 scope remains
separate. Prior source files were copied to `.codex-build/r2-w2a-source-before`.

The entire inventory remains `executable:false`. The rows specify proposed
fixture/action/stimulus and expected reason, not complete executable
acceptance assertions. Remaining blockers before a real mapping freeze:

- Complete fixture identity/readback validation, including authentic V1/V2
  test fixtures, independent restored-state fixture equivalence, and correct
  source receipt reuse against a different restored collection.
- Complete S01.15 positive enrollment/read refusal and S01.16-.19 independent
  no-grant verification. S02.01 must exercise an actual manufactured exact
  grant, and S02.07 must verify eligibility and cancellation distinctly.
- Complete S03.01 independent positive read, S03.10 actual consumed-decision
  replay, S03.11 fresh independent review and exact deadline/notification
  assertions. S03.08 must change valid independently pinned prospective
  policy bytes at the named barrier, not merely append malformed bytes.
- A01 exact displayed/challenge/decision/binding audit join; A02 two genuine
  independent helper processes (current scaffold uses threads); A03d actual
  redirected path rather than wrong filename; A05a/b independently observed
  publication/terminal races rather than simple timeout/cancel; A06a/b both
  persistence and post-persistence readback substeps.
- Complete runtime/source/fixture freeze and separate pre/post effect counts,
  cleanup, no protected content read, durable terminal/receipt validation and
  branch-specific diagnostic assertions for every row. The current preliminary
  reason/effect checks are not a qualification gate.

Source syntax verification passed and `--inventory` returned 48 IDs in
the approved order, all explicitly unmapped. No gate execution, no actual
W2-A output root, no real data, builds, keys, activation or provider API calls.
All nine historical R1 ledger hashes match the accepted W1 freeze. Accepted
W1 evidence remains intact. Do not authorize the current runner for execution.
