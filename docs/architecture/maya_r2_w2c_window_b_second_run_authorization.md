# Window B qualification: first-run archive and second-run authorization

The operator expressly authorized archiving the first run and repeating
BQ01-BQ06 once without changing the frozen implementation. Stop at the first
failure. No W2-C gate or continuation execution is authorized.

The first run is preserved in
`.codex-build/r2-w2c-window-b-qualification-1-first-run`. Its original
result SHA256 is
`303d468507cedc129e90f759ae893d9d60aebff585133e9793c4825e4d046447`.
All 21 listed evidence files and the result itself were hash-verified before
and after relocation; the archive retains the recorded original absolute paths
as historical evidence rather than rewriting them.

BQ01 passed. BQ02's human decision was submitted after 11.524 seconds,
consumed after 11.556 seconds and recorded as approved. Its verifier exited
naturally with code zero and verified handle/capture closure after 11.672
seconds. The operator reported helper exit zero, but copied the PowerShell
exit-code interaction instead of the three submitter output lines. The
frozen BQ02 transcript assertion failed, so BQ02 remains formally failed;
BQ03-BQ06 were not executed. No business effect was performed.

The operator requested the same six-control run after understanding the
transcript procedure. All 157 frozen inputs and nine R1 campaign ledger hashes
were checked before archival. The source freeze is unchanged:
`880e9eec23990ab24cc715fe337dd96a65ac826d9598777b63fd900da2640387`.
The original fixed run root is absent and the original standalone approval
record remains unchanged. The separate future gate approval is absent.

Both source-review findings in
`maya_r2_w2c_window_b_execution_authorization.md` remain open. The repeated
trial is an explicit operator decision about the manual evidence failure,
not a source correction or relabeling of the first result. No further retry
is implicit. Preserve the archive, all 74 accepted W2-C observations, both
historical C05a failures and the nine spent R1 campaigns.
