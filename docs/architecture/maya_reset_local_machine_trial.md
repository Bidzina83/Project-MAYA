# Stage 4: Local-Machine Trial

Date: 2026-12-11. The user accepted bounded Stage 4 package evidence and then
corrected the target from a clean VM to a local machine. This runbook supersedes
that proposed trial location. Trial execution and human-console results remain
pending until the user runs the commands and returns the evidence.

## Scope And Safety

Run on Windows x64 in ordinary, non-elevated 64-bit PowerShell. Do not use Run
as administrator. This pilot is not sandboxed and runs with your user account's
permissions; only its built-in synthetic documents/question are in scope.
Do not connect real accounts, supply real API keys or point it at personal or
business data. No real model inference, billing or Telegram integration occurs.

Do not uninstall Python, remove development software, change execution policy,
disable security controls, change firewall/networking or create a VM for this
trial. The package carries its own Python and dependencies. Existing software
can remain installed. Local compatibility results do not establish clean-VM
compatibility or bypass protection. No new test account is required if the
current PowerShell session passes the non-admin check below.

The ZIP is unchanged from the accepted artifact:

- File: `.codex-build/reset-stage4-packaging-20261211/Maya-Reset-Pilot-Internal.zip`
- Size: 48,479,049 bytes.
- SHA256: `636D3EDBCE8524F85B7DC5B649106EB228DD9056039C977C5ABF8E849478F7CA`
- Manifest SHA256: `49447E8850E1ACB3C99BBAAA9F585CD851E23487E4657FB04B0AE2AE2C4CEDDB`

Use one PowerShell window for all blocks, in order. If a block fails, stop; do
not continue, delete state, reinitialize or substitute an older executable.
Paste only one launch command at a time. Do not paste later commands while the
program is waiting for y/n: they could be consumed as console input. Paste exit
checks only after the normal PowerShell prompt returns.
These commands use the accepted ZIP already present on the shared local machine.
On a different physical PC, change only $zip to the actual location of that same
ZIP before checking its hash. Do not run any old MayaProtectedPython launcher.

## 1. Preparation And Identity

This block only checks the session, records basic Windows identity and chooses
new paths. It does not install software or modify accounts/settings.

```powershell
$ErrorActionPreference = 'Stop'
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = [Security.Principal.WindowsPrincipal]::new($identity)
if ($principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'STOP: Open ordinary PowerShell, not Run as administrator. Do not launch the pilot here.'
}
if (-not [Environment]::Is64BitOperatingSystem -or -not [Environment]::Is64BitProcess) {
    throw 'STOP: Use 64-bit PowerShell on Windows x64.'
}
$zip = 'C:\Users\tsere\OneDrive\Desktop\MyHermes\Project-MAYA\.codex-build\reset-stage4-packaging-20261211\Maya-Reset-Pilot-Internal.zip'
$dest = Join-Path $env:USERPROFILE 'MayaLocalTrial'
$state = Join-Path $env:LOCALAPPDATA 'MayaResetPilot\local-trial-20261211'
if ((Test-Path -LiteralPath $dest) -or (Test-Path -LiteralPath $state)) {
    throw 'STOP: A trial folder already exists. Retain it and report its path; do not delete or reuse it silently.'
}
Get-ItemProperty -LiteralPath 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion' |
    Select-Object ProductName, DisplayVersion, CurrentBuild, UBR
[pscustomobject]@{ Trial = 'local-machine'; Elevated = $false; PowerShell64Bit = [Environment]::Is64BitProcess; State = $state }
```

If the admin check fails, reopen an ordinary PowerShell window and repeat this
block. If it is still elevated, stop and report that fact; do not change UAC or
run the application elevated to get past the check.

## 2. File Hash And Extraction

```powershell
$expected = '636D3EDBCE8524F85B7DC5B649106EB228DD9056039C977C5ABF8E849478F7CA'
$actual = (Get-FileHash -LiteralPath $zip -Algorithm SHA256 -ErrorAction Stop).Hash
if ($actual -ne $expected) { throw 'STOP: ZIP SHA256 mismatch. Do not extract or launch.' }
"ZIP SHA256 verified: $actual"
Expand-Archive -LiteralPath $zip -DestinationPath $dest -ErrorAction Stop
$root = Join-Path $dest 'Maya-Reset-Pilot'
$py = Join-Path $root 'python\python.exe'
```

Do not add -Force or reuse another extracted folder. The longest ZIP member is
131 characters; the selected user-profile extraction location keeps paths short
without requiring administrator-created folders or registry changes.

## 3. Extracted-File Verification

This independently checks the manifest and every extracted member before running
the packaged interpreter. It can take a minute. No .ps1 script file or execution
policy change is needed; paste the block directly into the same PowerShell.

```powershell
$manifestPath = Join-Path $root 'manifest.json'
$manifestHash = (Get-FileHash -LiteralPath $manifestPath -Algorithm SHA256).Hash
if ($manifestHash -ne '49447E8850E1ACB3C99BBAAA9F585CD851E23487E4657FB04B0AE2AE2C4CEDDB') {
    throw 'STOP: Extracted manifest SHA256 mismatch.'
}
$manifest = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
$entries = @($manifest.files.PSObject.Properties)
foreach ($entry in $entries) {
    $path = Join-Path $root $entry.Name
    if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $entry.Value) {
        throw "STOP: Extracted file mismatch: $($entry.Name)"
    }
}
$files = @(Get-ChildItem -LiteralPath $root -Recurse -Force -File)
if ($entries.Count -ne 6280 -or $files.Count -ne 6281) { throw 'STOP: Unexpected package file inventory.' }
"Verified $($entries.Count) payload files and manifest."
```

## 4. Packaged Runtime Probe

```powershell
& $py -I -B -c "import json; from project_maya.pilot_entry import verify_runtime; print(json.dumps(verify_runtime(), indent=2))"
if ($LASTEXITCODE -ne 0) { throw 'STOP: Packaged runtime probe failed. Retain the full console error.' }
```

Expected: Python 3.13.14, Hermes 0.17.0, reviewed commit
b13e2fd6948a59eeb59fe618914147d97a2ee90a and four verified native source seams.
This probe is not the turn itself; initialization and execution are checked next.

## 5. First Run: Approve

The explicit module command below is the same installed entry point used by
Start-Maya.cmd, but selects a dedicated local-trial data directory rather than
the launcher's default synthetic-v1 directory. It was already covered by the
accepted extracted-package tests. Do not use the system python command.

```powershell
& $py -I -B -m project_maya.pilot_entry --synthetic-pilot --data-dir $state --initialize
```

Type y and press Enter when prompted. After the PowerShell prompt returns:

```powershell
$approveExit = $LASTEXITCODE
"Exit code: $approveExit"
if ($approveExit -ne 0) { throw 'STOP: First run failed. Preserve the console output and trial state.' }
$importHashBefore = (Get-FileHash -LiteralPath (Join-Path $state 'import-audit.jsonl') -Algorithm SHA256).Hash
```

When the complete synthetic request is displayed, type y and press Enter within
30 seconds. Expected result: completed; Payment within 30 days.; one source;
dispatches 1; one receiver receipt; delivery_committed true; audit_unresolved
false; natural child exit 0. Retain the full JSON output including report_path.

If the approval prompt is not visible or there is no genuine opportunity to type,
stop and report that instead of repeatedly relaunching. If you accidentally deny
or miss the deadline, retain that real outcome; do not call it an approved pass.

## 6. Restart: Deny

```powershell
& $py -I -B -m project_maya.pilot_entry --synthetic-pilot --data-dir $state
```

Type n and press Enter. After the PowerShell prompt returns:

```powershell
$denyExit = $LASTEXITCODE
"Exit code: $denyExit"
if ($denyExit -ne 0) { throw 'STOP: Denial run failed unexpectedly.' }
```

Type n and press Enter. Expected: operator_denied, answer null, zero dispatches,
zero receipts, no sources, exit 0. native.failed=true is expected for a denied
Hermes turn; it is not a positive answer or an application startup failure.

## 7. Restart: No Input

```powershell
& $py -I -B -m project_maya.pilot_entry --synthetic-pilot --data-dir $state
```

Leave the prompt untouched. After the deadline and return to PowerShell:

```powershell
$timeoutExit = $LASTEXITCODE
"Exit code: $timeoutExit"
if ($timeoutExit -ne 0) { throw 'STOP: No-input run failed unexpectedly.' }
```

Do not type or press Enter at the prompt. Wait for the 30-second deadline.
Expected: approval_expired, no answer, zero dispatches/receipts, exit 0.

## 8. Restart: Approve Again

```powershell
& $py -I -B -m project_maya.pilot_entry --synthetic-pilot --data-dir $state
```

Type y and press Enter. After the PowerShell prompt returns:

```powershell
$restartExit = $LASTEXITCODE
"Exit code: $restartExit"
if ($restartExit -ne 0) { throw 'STOP: Approved restart failed.' }
```

Type y and press Enter. Expected: the same source-backed answer as the first
approved run, one new receipt, natural child exit 0. Never pass --initialize
on these restart runs.

## 9. Evidence Summary And Read-Only Inspection

Only run this after the four expected runs above. It refuses missing reports
instead of silently excluding them. It reads only the dedicated synthetic data.

```powershell
$runs = @(Get-ChildItem -LiteralPath (Join-Path $state 'runs') -Directory | Sort-Object CreationTimeUtc)
if ($runs.Count -ne 4) { throw 'STOP: Expected exactly four trial runs. Retain the actual evidence.' }
$reports = @()
$rows = foreach ($run in $runs) {
    $reportPath = Join-Path $run.FullName 'report.json'
    $r = Get-Content -LiteralPath $reportPath -Raw -Encoding UTF8 | ConvertFrom-Json
    $reports += $r
    $events = @(Get-Content -LiteralPath (Join-Path $run.FullName 'audit.jsonl') -Encoding UTF8 | ForEach-Object { $_ | ConvertFrom-Json })
    $terminal = @($events | Where-Object { $_.event_type -eq 'pilot.terminal_outcome' })
    if ($terminal.Count -ne 1 -or $terminal[0].metadata.terminal_reason -ne $r.result.reason) {
        throw "STOP: Terminal audit mismatch in $($run.Name)"
    }
    if ($r.child_exit -ne 0 -or $r.child_stop -ne 'natural' -or $r.result.audit_unresolved -or -not $r.receipts_joined) {
        throw "STOP: Unconfirmed child, audit or receiver evidence in $($run.Name)"
    }
    [pscustomobject]@{ Run = $run.Name; Reason = $r.result.reason; Dispatches = $r.result.dispatches; Receipts = @($r.receipts).Count; Sources = @($r.result.sources).Count; ChildExit = $r.child_exit }
}
$rows | Format-Table -AutoSize
$importHashAfter = (Get-FileHash -LiteralPath (Join-Path $state 'import-audit.jsonl') -Algorithm SHA256).Hash
if ($importHashBefore -ne $importHashAfter) { throw 'STOP: Import audit changed on restart.' }
if ($reports[0].result.sources[0].id -ne $reports[3].result.sources[0].id -or $reports[0].result.sources[0].source_hash -ne $reports[3].result.sources[0].source_hash) {
    throw 'STOP: Approved restart source identity changed.'
}
if (Test-Path -LiteralPath (Join-Path $state '.pilot-running')) { throw 'STOP: Active marker remains. Do not delete it.' }
& $py -I -B -c "import json,sys; from pathlib import Path; from project_maya.memory.sqlite_vector import inspect_local_vector_store; print(json.dumps(inspect_local_vector_store(Path(sys.argv[1]) / 'business.sqlite3'), indent=2))" $state
if ($LASTEXITCODE -ne 0) { throw 'STOP: Read-only memory inspection failed.' }
```

Expected row reasons: completed, operator_denied, approval_expired, completed.
Expected dispatches and receiver counts: 1, 0, 0, 1. Source counts: 1, 0, 0, 1.
Inspector: status ready, integrity ok, schema 1, records 2 and vectors 0.
Re-run section 3's file verification afterwards: package bytes should be unchanged.

Return the preparation identity/OS output, verified ZIP hash, runtime probe,
four exit codes, four report JSON outputs or the summary plus their report paths,
and inspector output. Do not send passwords, credentials or unrelated machine
files. Reports/audits remain under the explicit $state directory, not the ZIP.

## Stop Rule And Disposition

If any result differs, do not reset data or try multiple builds. Retain the first
failing console output, its exact command, report_path/run directory and exit
code. Report-write failure may mean dispatch/delivery already happened: retain
those visible facts and do not assume retry is safe. If the process has not
finished after two minutes, do not start another instance or kill all Python
processes; report the last visible stage so ownership can be checked first.

No trial success is recorded until human results arrive. Passing qualifies this
artifact's bounded local compatibility, input handling and persistence only.
Clean-machine compatibility, malicious-runtime bypass prevention, real inference,
commercial customer licensing and production use remain unqualified. Follow the
existing one-corrective-cycle rule for an actual blocker rather than reentering
an open-ended launcher or diagnostics loop.
