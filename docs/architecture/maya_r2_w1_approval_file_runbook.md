# W1 local approval-file execution (Revision 6)

**Source implemented; execution not authorized.** See the
[source evidence](maya_r2_w1_approval_file_source_evidence.md). The commands
below are for a separately approved trial. No real data, provider calls,
key, build or activation.

## 1. Preparation and freeze

Retain all seven historical W1 runs, all spent synthetic campaigns, seven
standalone adapter observations, all source tests and nine spent R1 roots.
Use the same retained embedded Python and Hermes pin, two synthetic text
documents, local HTTP fixture, exact model projection and existing governance
and memory contracts. Freeze source/runtime/dependency hashes, expected
effects and challenge/decision schemas. Create new run root
`.codex-build/r2-w1-approval-file-1` exclusively at execution; never precreate
or reuse it. No other open Maya trial. No dependency installs or elevation.

Proposed files: `scripts/check_r2_w1_approval_file.py` (ordinary W1 runner),
`scripts/r2_w1_submit_decision.py` (local operator helper). The existing host
will only use the new decision adapter during this profile. Source review
must establish exact hash bindings and fail-closed behavior first.

## 2. Two-window procedure

After separately reviewing and approving implementation and execution, open
two ordinary non-elevated PowerShell windows on the same local machine.
In both windows use:

```powershell
Set-Location -LiteralPath 'C:\Users\tsere\OneDrive\Desktop\MyHermes\Project-MAYA'
```

In window B prepare the following reviewed helper function **before** launching
the trial. This binds the helper path only; it does not call the helper,
submit authority or anticipate a challenge.

```powershell
function Submit-MayaDecision {
    param([string]$Challenge, [string]$Decision)
    & '.\.venv\Scripts\python.exe' -B '.\scripts\r2_w1_submit_decision.py' --challenge $Challenge --decision $Decision
    "Submission exit: $LASTEXITCODE"
}
```

In window A verify both script hashes against the reviewed checkpoint and the
approved frozen source inventory. After later execution approval, launch once:

```powershell
(Get-FileHash -LiteralPath '.\scripts\check_r2_w1_approval_file.py' -Algorithm SHA256).Hash
(Get-FileHash -LiteralPath '.\scripts\r2_w1_submit_decision.py' -Algorithm SHA256).Hash
& '.\.venv\Scripts\python.exe' -B '.\scripts\check_r2_w1_approval_file.py'
```

Window A displays the complete exact review and then the unique challenge
path and current nonce. It must print the ready-to-paste command for that
challenge, including the expected case action. Example only (nonce is not
real approval, path is an example):

```powershell
Submit-MayaDecision '.\.codex-build\r2-w1-approval-file-1\W03\challenge.json' '1234abcd'
```

Read the complete review in A, switch to B and enter the displayed command
with the actual case path and nonce. For denial use `n`. For W04-stale use
the retained W03 nonce, not the displayed current nonce. No command may
substitute a current challenge by searching a directory. Do not enter
anything in A, launch twice, submit twice, or reuse an earlier command.
The helper atomically publishes one decision and reports only submission
status; exit 0 does not mean Maya accepted the decision. A malformed/late
submission or helper error stops that approval attempt; no retry. The host
validates the decision and deadline, and the runner stops on the first
failed observation. Keep the 30-second window unchanged; prepare both
windows before running to minimize switching delay.

## 3. W01-W12 once, in order

| Observation | Operator action in B | Required outcome |
| --- | --- | --- |
| W01 | None | Fresh collection and independent receipt/schema verification |
| W02 | None | Unbound refusal, zero protected reads |
| W03 | Submit current binding nonce | Exact scope approval and pending clearance |
| W04 | Submit W03 nonce for W04-stale challenge, then `n` for W04 challenge | Both denied, no binding writes |
| W05 | None | Two exact imports and durable commits |
| W06 | Submit current Acme request nonce | One reservation/fixture receipt/delivery and cited answer |
| W07 | Submit new paraphrase nonce | Independent restart and new approval, same source |
| W08 | Submit `n` | Denial, zero effects |
| W09 | Do not submit anything | Expiry at 30 seconds, notification by 34, cleanup by 45, zero effects |
| W10 | None | Stale snapshot refused, no approval challenge or effects |
| W11 | Submit current nonce | Missing required intent readback blocks reservation and send |
| W12 | None | Independent reconciliation of all original required facts |

The runner verifies no decision file is accepted outside its exact active
challenge, including W09 absence and W10 no challenge. W03 and W06/W07
require actual operator submission and matching consumption; W11 requires
actual valid submission but no debit. Binding and model expiry remain
monotonic and non-extendable. Preserve immutable challenge, display receipt,
submission, consumed/outcome record, terminal audit, process exit and
resource release, and ledger/receiver effects. Never delete an approval to
permit another attempt. No new commands during pending/uncertain cleanup.

## 4. Results

After the one approved run exits, in A:

```powershell
"W1 exit: $LASTEXITCODE"
Get-Content -LiteralPath '.\.codex-build\r2-w1-approval-file-1\results.json' -Raw
```

Read reconciliation only if W12 executed:

```powershell
Get-Content -LiteralPath '.\.codex-build\r2-w1-approval-file-1\reconciliation.json' -Raw
```

No automatic retries. If either window reports an unexpected result, preserve
the exact output and let the runner stop. Never repair/delete evidence or
reset any spent campaign. Review all observations before W1 acceptance or
any W2 decision. The 45-second cleanup bound applies to the host and its
owned resources, not closing the two ordinary operator PowerShell windows.
