# W1 manual-operator runbook (Revision 5)

**Source implemented; operator authorized one fresh manual trial after
accepting the 18 bounded usability/source controls.** See the
[source evidence](maya_r2_w1_manual_source_evidence.md). No real data, package build, credentials,
activation or provider API calls. Do not run the previous automated W1 runner.

## 1. Frozen preparation

Use the same workspace, retained installed Hermes/Python, fixed synthetic
fixture, independent configuration pins and R1 history verification as the
previous gate. Freeze the manual runner, host, native probe, source modules,
runtime and dependency hashes, case order and expected effects. Reserve a
new output directory `.codex-build/r2-w1-manual-3` using exclusive creation;
refuse if already present. Preserve all four earlier W1 evidence roots,
standalone adapter results, source copies, nine spent R1 roots and every
previous synthetic campaign, including W06's committed debit in ordinary-4.
Before execution, review exact runner hash and evidence directory; no changes
to installed runtime, machine policy, dependencies or network configuration.

The runner is a source-only `scripts/check_r2_w1_manual.py`, using
the prior workflow/assertions and ordinary process handles. It must refuse
redirected/noninteractive input and use no console automation library. The
runner shall claim the fresh execution once, stop at first failed observation,
persist partial effects and refuse restart/reuse. Required controls are not
passable by a typed confirmation alone.

## 2. Exact proposed PowerShell invocation

After separate implementation review and execution approval, use an ordinary
non-elevated PowerShell window on the existing local machine. No second
machine or administrator privileges are required. The commands below are for
the later separately approved execution, not permission to execute now.

```powershell
Set-Location -LiteralPath 'C:\Users\tsere\OneDrive\Desktop\MyHermes\Project-MAYA'
Test-Path -LiteralPath '.\scripts\check_r2_w1_manual.py'
(Get-FileHash -LiteralPath '.\scripts\check_r2_w1_manual.py' -Algorithm SHA256).Hash
```

Require `True` and the separately reviewed exact SHA256 before proceeding.
The fresh-run source checkpoint hash is
`0EF0D1BF56F10A100B982DBCFB71657CAC76C3830541B29F31105F544245BE94`.
See [focused correction evidence](maya_r2_w1_manual_correction_evidence.md).
Start only once, after the later execution approval:

```powershell
& '.\.venv\Scripts\python.exe' -B '.\scripts\check_r2_w1_manual.py'
"W1 exit: $LASTEXITCODE"
```

Do not pipe stdin, redirect the launcher output, open another competing
session, or paste a sequence of answers. The launcher displays each case ID,
expected operator action and complete actual review before requesting input.
Wait for `Review displayed. Enter your decision now.` before typing. Only
the operator types the required input. Keep this console focused and
stay available for the next prompt; no pretyped responses. The launcher
records monotonic review opening, displayed prompt/notification, input
disposition, process-handle exit and capture-resource closure independently.
The deadline includes display delay; no pause/reset/extension is permitted.

## 3. Execution order and operator actions

| Observation | Exact operator action when instructed | Required evidence (in addition to original assertions) |
| --- | --- | --- |
| W01 | None | Fresh provisioning, independent schema/receipt readback |
| W02 | None | Unbound refusal, zero protected reads |
| W03 | Read actor/collection/destination/policy; type the displayed new 8-character code and Enter | Exact matching approval, binding, pending clearance |
| W04 | At first prompt enter the W03 code retained from the earlier review; at second prompt enter `n` and Enter | Both rejected, actual fresh code differs, zero binding writes, unchanged unbound state |
| W05 | None | Two explicit imports, exact IDs/hash/revisions and commits |
| W06 | Review full Acme request and loopback destination; type current code and Enter | One matching approval/reservation/receipt/delivery and cited answer |
| W07 | Review paraphrased Acme request; type new code and Enter | Independent host/session/turn/campaign/proof, matching cited answer |
| W08 | Review request; type `n` and Enter | Terminal denial, zero reservation/send/delivery/answer |
| W09 | Read review; do not press any key until expiry and cleanup complete | Zero input, 30-second expiry, displayed notification by 34 seconds, complete cleanup by 45 seconds |
| W10 | None; no approval prompt is expected | Stale snapshot refused before approval; zero effects |
| W11 | Review exact synthetic request; type current code and Enter | Required intent readback fault prevents reservation/send/delivery/answer |
| W12 | None | Independent source, audit, effect, receipt, ledger and historical R1 reconciliation |

All interactive approval windows remain 30 seconds. W03's stale code is
recorded in the synthetic transcript for W04, but must never be accepted as
authority by a later command. If the operator enters unexpected input, the
prompt expires, the wrong outcome occurs or a required observation cannot
be verified, stop the run; do not request another attempt or skip to W12.
W06/W07/W11 approval allows only the exact reviewed synthetic request, not
real provider dispatch. Successful W11 operator approval cannot override
the required audit verification. The native host verifies operator input;
the runner performs no keyboard automation or approval decision itself.

## 4. Exit, cleanup and evidence

The launcher owns each host through an ordinary process handle and waits
for natural exit, capturing the actual exit code. Its regular output files
allow independent prompt/expiry observation without a PTY, pipe reader
thread or socket bridge. Its per-command handles must close. The shared
PowerShell window intentionally remains open. Keep the absolute 90-second
host/child watchdogs, W09's earlier 34/45-second bounds, all existing
governance checks and independent cleanup/readback assertions. Verify no
subsequent turn while cleanup is pending or uncertain, including the
notification-time profile-lock probe and post-exit independent lock probe.

If any deadline or assertion fails, freeze partial evidence and stop. A
forced host stop cannot qualify natural exit. Preserve committed effects
and unresolved cleanup facts; do not retry or assume no debit. Only the
exact owned process may be stopped under the established bounded failure
path. No process-tree guarantees are claimed.

After the one approved execution, the operator provides the PowerShell exit
code and any unexpected observations. The launcher retains the detailed
machine-readable evidence locally. Proposed read-only report commands:

```powershell
Get-Content -LiteralPath '.\.codex-build\r2-w1-manual-3\results.json' -Raw
Get-Content -LiteralPath '.\.codex-build\r2-w1-manual-3\reconciliation.json' -Raw
```

`reconciliation.json` is required only after W12 executes; absence on an
earlier failure is not success. Review all 12 results before acceptance.
No automatic advance to W2 or another execution.
