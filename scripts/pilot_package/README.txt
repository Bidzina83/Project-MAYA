Maya Reset Pilot - internal synthetic evaluation only

Run from an ordinary, non-administrator PowerShell terminal.
First run:  & '.\Start-Maya.cmd' --initialize
Later runs: & '.\Start-Maya.cmd'

The first command refuses an existing data directory. It imports two synthetic
documents, then starts real Hermes with governed read-only business memory.
Type y or n and press Enter when the complete synthetic request is displayed.
No input, EOF or invalid input denies. Approval expires after 30 seconds.
Approval should return Payment within 30 days with a source reference and one
local fixture receipt. Denial should return no business answer and no receipt.

Data and audits stay outside this extracted package, under:
%LOCALAPPDATA%\MayaResetPilot\synthetic-v1
Each run has its own runs directory, audit, receiver receipts and native output.
Do not point this pilot at customer or production data. There is no real model
inference, Telegram connection, account setup or production activation here.

Exit 0 means a completed positive or deliberate negative result. Exit 2 means
a failure. Report-write failures preserve dispatch/delivery facts and evidence
paths in console output while withholding the business answer. A failed report
write does not undo a completed request; do not assume retry is safe.

Do not delete retained data to make a failed restart appear successful. If a
crash leaves .pilot-running, stop and inspect the owning process and retained
evidence before any manual recovery. There is no automatic stale-lock removal.

This is unsigned, experimental, trusted-runtime software with no OS containment.
Do not redistribute it or treat it as a customer release. See the proprietary
Maya notice and separate third-party notices. No customer license is issued.
Portable extraction tests do not constitute clean-machine or production proof.
