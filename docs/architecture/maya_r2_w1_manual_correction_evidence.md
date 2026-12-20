# Revision 5 focused source correction

The operator accepted eight bounded source controls and approved correction
of unused console input and process handle cleanup only. No W1 execution.

The host discards unused characters on every input-reader exit; the runner
also checks and discards pending input before spawning and after observed
exit. Counts and buffer-empty state are retained without interpreting the
discarded characters. Unexpected input or a nonempty bounded drain fails
the command, so it cannot become authority in a later command. The runner
explicitly closes its exact Windows Popen process handle only after observed
exit, verifies the handle's closed state, records it before accepting cleanup
and includes this time in the unchanged deadline. Missing or failed release
cannot qualify cleanup. This uses the existing CPython Windows Handle API;
no new process management framework or runtime changes.

Focused source gate: **15 passed**, including all eight previous tests and
seven added controls: trailing queued response discarded; between-command
discard; bounded continuous input; observed-exit handle release; unobserved
exit refusal; close failure propagation; unclosed handle refusal. These are
source fixtures, not an actual Windows-console or native workflow run.
AST syntax verification passed. W1 remains unexecuted and unaccepted.

New SHA256 checkpoint:

| Source | SHA256 |
| --- | --- |
| `scripts/check_r2_w1_manual.py` | `90e454a92c7d7bdd6e9c514986ff0e14ed461a9dbf4247b558fd6150c77de5e9` |
| `scripts/r2_w1_manual_input.py` | `2a6a14b6053772da4c5f307374d1dbc4c4aa53f2f1fd8f8fde9a9284b02fafe3` |

Pre-correction files and tests preserved at
`.codex-build/r2-w1-manual-correction-source-before`; both prior source hashes
match the checkpoint. All nine historical R1 ledger hashes unchanged.
The manual execution root does not exist. No real data, build, keys,
activation or API calls. Separate source review and trial approval required.
