# Manual W1 usability correction

The first manual run in `.codex-build/r2-w1-manual-1` passed W01-W02
and stopped at W03. Host input evidence records two characters beginning
22.399 seconds after review opening, no completed answer, expiry at the
unchanged deadline, no binding, natural host exit 2 and verified cleanup.
The operator reported typing without seeing the characters. The reader used
`msvcrt.getwch()` without echo; the reason only two characters arrived is
not established. Preserve this failed run and all earlier evidence.

The operator approved a source-only usability correction. The manual reader
now emits whole-line visible snapshots of the editable decision and remaining
seconds through the already observed regular output file. Backspace updates
the displayed buffer; Enter still submits the exact code or denial. The
display clock derives from the original absolute deadline, not a new timer.
Only bounded approval characters are displayed; pre-review/discarded input
is never echoed. No process-management or governance change.

Focused source gate: **18 passed** (previous 15 plus visible typing/editing
and submission, countdown with unchanged expiry, and no echo of buffered
input). AST syntax check passed. These use injected input and clock; actual
PowerShell rendering and input remain unqualified. The earlier manual input
source and tests were retained in `.codex-build/r2-w1-manual-usability-source-before`.

Corrected `scripts/r2_w1_manual_input.py` SHA256:
`392c5ed929883f3a70d09420f1bf0b108f0603357567c06f13de22d5e273c072`.
Runner SHA256 unchanged:
`90e454a92c7d7bdd6e9c514986ff0e14ed461a9dbf4247b558fd6150c77de5e9`.
All nine spent R1 ledger hashes unchanged. No W1 rerun, build, key setup,
activation or API calls. Existing manual runner still targets the spent root
and must refuse reuse; a fresh reviewed output binding is required before
any later separately authorized trial. No automatic retry.

The operator subsequently accepted the 18 source controls and authorized
one fresh manual run. Only the runner's output path changed, to
`.codex-build/r2-w1-manual-2`; exclusive creation remains required. The
previous runner is preserved in `.codex-build/r2-w1-manual-2-source-before`.
New runner SHA256 `ab6b24bd8a9465bd758da237df2245728d1d17f3272785f97253e10153c84bd4`.
Input reader hash unchanged, syntax verified, new output path absent and
all nine historical ledger hashes matched. The operator will execute
the single trial manually; preparation did not execute W1.

Manual-2 stopped before W01 acceptance: provisioning and independent schema
readback succeeded with normal exit and cleanup, but the runner discarded two
unexpected characters after W01-inspect and refused progression. The second
launch correctly refused reuse of the existing root. The operator confirmed
the duplicate launch and possible Enter during the initial commands. Preserve
manual-2 as failed evidence, not a passed W1 run. The operator authorized one
fresh manual trial without runtime changes; the only source change is the
output path `.codex-build/r2-w1-manual-3`. Prior runner saved in
`.codex-build/r2-w1-manual-3-source-before`. New runner SHA256
`0ef0d1bf56f10a100b982dbcfb71657cac76c3830541b29f31105f544245be94`.
Input source unchanged, syntax verified, all nine historical ledger hashes
match, fresh path absent. No workflow execution during preparation.
