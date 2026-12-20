# R1 Trial Transport: Offline Implementation

2026-12-12. Source implementation and bounded offline execution complete;
review pending. External execution is disabled in source and no installed
entry point, real credential or external request was enabled.

- The separate trial gate reuses Maya's exact wire projection, authorization,
  memory, ledger implementation, native HTTP parser, TLS deadline and response
  validation. A different ledger manifest binds the trial model, endpoint,
  secret reference, rates and limits. The admitted user-message hashes are
  checked against the six frozen candidate 3 fixtures (five unique messages).
- The provider name stays fixed for TLS identity and HTTP Host. The production-
  intended connection uses Windows ROOT server-auth trust and a single IPv4
  result from an owned resolver subprocess. Offline tests checked refusal and
  cleanup with controlled local peers and dummy resolver workers, not actual
  public DNS. A local read-only smoke check loaded Windows roots with hostname
  verification enabled. No platform certificate stores were modified.
- Masked provisioning was exercised only with a synthetic value in a temporary
  DPAPI store; existing entries are not overwritten. The trial credential is
  distinct from the offline reference and the public provisioning path is locked.
- Explicit SQLite connection closure addresses the candidate 3 harness finding
  in source only. The accepted ZIP was not rebuilt.

## Evidence

- Guarded source batch: **205 tests and six subtests passed**. Includes the
  focused trial cases, TLS/owner deadline, offline R1, token/privacy amendments,
  existing report-failure regressions, and context checks. The first focused
  invocation stopped because its simulated native completion omitted the
  required explicit `failed=false`; the test input was corrected. The first
  native runner invocation hit the known module-style metadata discovery error
  before any fixture ran; the runner was launched as a file after correcting
  the imports. No provider or timing failure was rerun.
- Six real-Hermes synthetic cases passed through the trial gate using loopback
  TLS, including full restart, and without replacing the accepted native fixture.
  Evidence: `.codex-build/r1-trial-native-20261212/`. Freeze SHA256:
  `12e90f755e73ee7cc569f8adcf228f52bb81a6a010ab2792cb63042120424bca`.
  Results SHA256:
  `0ed319633dbf1d774c62f38fc84f58d69aa99ffae89cc428f2c95ac456a602cc`.
- The accepted candidate 3 ZIP hash is unchanged; Hermes remained at
  `b13e2fd6948a59eeb59fe618914147d97a2ee90a`. Zero live API calls.

Review the bounded source results before proposing the versioned trial artifact,
installed entry point and launch instructions. Public TLS/account compatibility,
the billed framing allowance and real-model behavior remain unproven. Separate
approval is required before provisioning a real key or sending L1. Trusted-runtime
limitations, customer-data and production blocks are unchanged.

## Focused Review Corrections

The user accepted the original six loopback results as evidence and authorized
one correction batch, with no packaging, real key setup or live calls.

- Check decoded response fields and the decoded nested answer before accepting
  an answer, usage or response ID. Both escaped-credential variants were rejected
  over local TLS; the attempt remained visible, with no delivery or credential in
  the audit.
- Defer the trial fixture report write until resources have closed and use the
  existing effect-preserving publisher. One separate real-Hermes fault case
  deliberately failed that write after dispatch and delivery. Its fallback showed
  one dispatch and verified receipt, committed delivery, a healthy terminal
  audit and closed listeners, without an answer or a durable-report claim.
- The affected guarded source batches passed 104 and 74 tests. All six native
  loopback cases then passed with the corrected publisher. The 65 frozen inputs
  matched after each native run; no dummy secret files remained.

New evidence is in `.codex-build/r1-trial-corrected-native-20261212/` (six cases;
results SHA256 `45772ad7a86d6685b55320e4212fdc50941e61c48b2c72598beaff70a55ccc2e`)
and `.codex-build/r1-trial-report-fix-20261212/` (one deliberate report fault;
`report-failure.json`). The original evidence and candidate 3 ZIP are unchanged.
No package was built. Corrected bounded results await review.
