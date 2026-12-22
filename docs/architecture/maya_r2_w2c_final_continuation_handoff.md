# W2-C final 20-observation continuation, Revision 2

Status: operator accepted BQ01-BQ06; continuation source prepared for review.
No execution authorization. Do not repeat any accepted cases or standalone
qualification. The next action is a consolidated source review.

## Accepted evidence

The second Window B standalone run passed all six controls. BQ02 was a human
approval submitted after 11.290 seconds, with verified natural verifier
closure after 11.450 seconds. BQ05 expired and notified after 30.030 seconds;
closure after 30.092 seconds. Eleven owned processes closed with their
expected natural exit codes and verified handle/capture closure. All four
verifier reviews reported zero business effects. The operator accepted the
bounded results. The two earlier source-review findings remain recorded in
`maya_r2_w2c_window_b_execution_authorization.md`; neither occurred here.

| Record | SHA256 |
| --- | --- |
| Accepted BQ01-BQ06 result, 79 evidence files | `848e39d2ba11ba02bae3decaa759654fe72a31032193e2ca5bf1336f01f1a10e` |
| Retained first BQ attempt, 21 evidence files | `303d468507cedc129e90f759ae893d9d60aebff585133e9793c4825e4d046447` |
| Window B source freeze, 157 inputs | `880e9eec23990ab24cc715fe337dd96a65ac826d9598777b63fd900da2640387` |
| Qualified standalone approval | `ee88e6cd8b629b842e6d77fda0f6da00e5b77b5b2dc423a55c915e0ebc2dcf57` |

The first BQ attempt remains failed at the transcript assertion; both C05a
expiry failures remain failed. The 74 accepted W2-C observations, earlier
standalone results, nine spent R1 campaigns, and 12,700 nested prefix evidence
hashes remain intact. Retain the full 157-input archive at
`.codex-build/r2-w2c-before-final-continuation`, including its original freeze.
No historical database is opened with SQLite by the evidence verifier.

## Minimal continuation changes

Reuse `scripts/check_r2_w2c.py` and the original frozen 20-case mapping
`maya_r2_w2c_gate_continuation_mapping.json` byte-for-byte. Its stimuli,
assertions and order C05a-C05e, C06a-C06o are unchanged. Only the runner's
fresh root, approval/freeze locators and historical evidence binding change.
The new read-only binder uses the exact accepted Window B and earlier evidence
pins, the original qualified runtime and all archived source bytes. This
replaces live-source comparisons that would otherwise reject the previously
approved submitter correction. It does not rerun standalone observations.

`r2_w2c_submit.py`, `r2_w2c_window_b_scope.py`, `r2_w1_approval_file.py`,
the real host and all product modules remain byte-for-byte as qualified.
The shared formatter uses the same extracted interpreter, `-B`, absolute
script path and challenge/decision flags. The host already selects the new
root through `W2C_OUT`. The exact human-only route is `C05a-003-bind` under
the new continuation; no other gate or old challenge is admitted by it.

The new entry checks a separate source-freeze approval and binds both BQ
results and the accepted prefix in its run freeze and final result. The old
74 cases contribute their original accepted IDs only. It retains the existing
per-case cleanup, evidence publication and first-failure stop. Incomplete
cleanup or missing consolidated evidence cannot qualify the remaining gate.

## Proposed execution boundary (not authorized yet)

New output: `.codex-build/r2-w2c-gate-continuation-2`, absent at freeze time.
New source freeze: `maya_r2_w2c_gate_continuation_source_freeze_v2.json`.
Separate approval: `maya_r2_w2c_gate_continuation_approval_v2.json`, absent.

When execution is separately authorized, the ordinary two-window run pauses
only at C05a after initialization/enrollment have closed. The operator types
READY before challenge opening and executes the single fresh displayed
submission command in Window B within 30 seconds. No BQ transcript-copying
step is required in this product continuation. Preserve the real output if
needed for review. Later observations are automatic. The 30/34/45/90-second
bounds and the existing product acceptance assertions are unchanged.

Stop at the first failure. No automatic retry, repair, W3 advance, real data,
package, key setup, activation or API call. Full acceptance is possible only
after separate review of the retained 94-observation consolidated evidence.
