# Revision 5 manual W1 source implementation

Operator approved implementation and source-only verification, not W1
execution. The entry `scripts/check_r2_w1_manual.py` uses ordinary process
handles and inherited real console stdin, regular output files and one
polling loop, not an automated console adapter. The previous W1 acceptance
assertions are reused with a new exclusive output root. An atomic display
receipt binds review and prompt hashes and display time; it contains no
approval decision. The host refuses queued input before opening its input
window and independently records count, timing and answer hash, with no
authority extension. The runner checks the expected actual operator decision,
including the exact stale code in W04 and zero input in W09, natural exit,
lock release and the earlier applicable deadlines. Failure preserves evidence
and stops; no next command is admitted after uncertain cleanup.

Eight source-only unit controls passed: current code, denial, stale code,
buffered-code refusal, missing display expiry, invalid display receipt,
no-input expiry and native review prompt parsing. These use injected clock
and input functions; they do not qualify a real Windows console, process
exit or native Hermes turn. AST syntax checks passed on all four source
modules. No W1 command/fixture was launched. The intended fresh root
`.codex-build/r2-w1-manual-1` remains absent.

Exact source SHA256 at source review checkpoint:

| File | SHA256 |
| --- | --- |
| `scripts/check_r2_w1_manual.py` | `982efbd3eae1c329751b92b1e9b799103893ae4d230bf693f26a63b87eca6ce5` |
| `scripts/r2_w1_manual_input.py` | `4067d436535995f2f5cbfd2b11fa3eb052c7cccfc9c4b06a7fb33a9eb808e36a` |
| `scripts/check_r2_w1.py` | `d22dea66c26dcbf0b39e6d4a4624c012c353607e246d6b04a9dde341cdb99075` |
| `scripts/r2_w1_workflow.py` | `21db37b0ba080ce3351f4996a916cce7da08d8d0a4ca966c9f43b83fda10d482` |

Previous two changed source files copied before editing to
`.codex-build/r2-w1-manual-source-before`; both match their earlier frozen
hashes. Read-only comparison found zero changes to nine spent R1 ledgers.
All prior evidence retained. No real data, build, credentials or provider API
calls. Review source and limitations before authorizing the manual run.
