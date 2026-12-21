# Window B qualification source handoff

Status: implemented, frozen for source review; not executed or qualified.

The 150-input parent freeze and exact bytes are retained under
`.codex-build/r2-w2c-before-window-b-qualification`. No historical result,
spent R1 campaign, extracted runtime or product module is changed. Changes
to existing orchestration files are limited to the submitter bootstrap and
scope binding, shared command rendering, and the future inactive gate root
constant. The prior continuation runner still points at its spent directory.
It is not authorized for replay; adaptation to a new continuation requires
separate review and approval.

## Exact standalone path

- Entry: `scripts/check_r2_w2c_window_b.py`, with `--execute-reviewed` and
  a separate exact source-freeze approval. The approval is not provisioned.
- Root: `.codex-build/r2-w2c-window-b-qualification-1`, created only on
  authorized execution. It does not exist at freeze time.
- Submitter: `scripts/r2_w2c_submit.py`; pinned extracted Python and `-B`,
  absolute script and challenge paths, current decision argument. Both the
  standalone and later C05a display use `submission_command` from
  `scripts/r2_w2c_window_b_scope.py`. No `_pth` or environment changes.
- The submitter resolves its script directory before importing the existing
  approval module, checks its actual absolute origin and frozen SHA256, and
  requires the full approved run inventory. It accepts only the enumerated
  inert fixtures or separately authorized future C05a. A qualification grant
  cannot authorize the gate; the future gate approval and freeze do not exist.
- The parent starts an owned verifier process using the real approval-file
  `await_decision` routine. The fixture performs no business operation,
  SQLite connection or network call. Verifier subprocess creation is forbidden.
  Parent capture, process exit and handle closure are independently observed.

## Executable observations

The JSON mapping fixes the function dispatch and order; the runner checks it
before creating the fresh evidence root. Each observation stops on failure.

| ID | Evidence and acceptance |
| --- | --- |
| BQ01 | Exact embedded interpreter invokes submitter help; actual module path/hash, help arguments, natural exit, capture/handle closure and no decision. |
| BQ02 | Operator READY before review; exact displayed command and challenge bytes retained; human executes it in Window B; actual transcript lines and exit code reported after the review closes. Host independently checks exact decision/consumption/terminal hashes, nonce, timing and zero business effect. |
| BQ03 | Same BQ02 argument vector; explicit `review_unavailable` exit 2 with original decision/consumption/terminal hashes unchanged. |
| BQ04 | Fresh review and exact helper with `n`; submitted decision is consumed as denied, no approved result, natural closure. |
| BQ05 | Fresh review, no submission; expiry notification and closure within the approved bounds; runner invokes the displayed stale arguments and requires `review_unavailable`, no decision and unchanged terminal. |
| BQ06 | Explicit `qualification_scope` for a non-allowlisted challenge; a separate inert root has the complete inventory with exactly one deliberately false digest and receives `source_binding` from the actual approval helper. No live or historical source is altered and no decision is published. |

BQ02 is the only human command. After it closes, enter three actual Window B
output lines and the exit code requested by Window A; these are labeled
operator-reported, not parent-captured. BQ04-BQ06 helper subprocesses are
owned by the parent. None counts as product approval. The 30-second approval
window, 34-second expiry notification, 45-second cleanup and 90-second
per-command lifecycle bounds remain unchanged.

## Evidence preservation

The standalone preflight and postflight bind the accepted 74 observations
and 12,700 nested evidence hashes, both expired C05a attempts, earlier
standalone qualification evidence and source archives, and nine spent R1
ledger hashes. Historical SQLite files are read as bytes only. The Window B
`ModuleNotFoundError` is an operator-reported traceback, not parent output.
Q01 remains accepted mechanism only, not a passed historical run.

The source freeze is intentionally distinct from an execution grant. If the
six controls later pass, review them before any new 20-case continuation.
On failure stop, preserve the evidence, and reconsider the interface/scope;
no automatic rerun. No W2-C gate execution, W3 advance, build, key or API call.
