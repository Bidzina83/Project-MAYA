# R1 Trial Offline Candidate 1

2026-12-12. The user accepted the corrected bounded source results and approved
one versioned, live-disabled internal candidate with offline verification. Build
and verification completed on the local Windows host. The user accepted the
bounded results and requested [L1 preparation](maya_r1_l1_trial_runbook.md).

- Version: `0.0.0+r1.trial.offline.1`.
- Archive: `.codex-build/r1-trial-offline-20261212-candidate1/Maya-R1-Trial-Offline-1.zip`.
- SHA256: `ca32eadd40d10b677f840870b46fabc89c05c4eae1b5897057420e93ead15b14`.
- Manifest SHA256: `65ace907a6b6bb15cc06c8f338234bb09c0d32c2f876fb94db475c718cf45cdd`.
- Maya wheel SHA256: `81c2740e149ccbcd57168910681375f42a00eda702b002c368df8bf83246954a`.

Cached inputs only. Both extracted trees verified against all 6,327 payload
hashes, with installed runtime import probes in both locations. Candidate 3
remains unchanged; 6,144 embedded Python, dependency and tokenizer files
matched candidate 3. Provenance and separate third-party notices are in the ZIP.

## Offline Verification

- 27 installed real-Hermes regression cases, five TLS probes, and six installed
  slow-header observations. Dispatch returned in 154-283 ms against the unchanged
  strict one-second acceptance criterion and 0.15-second transport budget.
- Six installed real-Hermes trial cases passed, plus one separate injected
  report-write fault. The fallback retained one dispatch, one verified receipt
  and committed delivery without publishing the answer or claiming persistence.
- The installed guard refused live execution and real-key provisioning. Both
  escaped credential probes were rejected. Completed trial runs left no dummy
  secret files, and the reported trial listener ports were closed.

The original verifier stopped after 22 completed regression cases, during
`cancel_after`, without a final result or a recorded case failure. Preserve
`r1-trial-offline-20261212-verification1` in the build area, including one encrypted
dummy-only credential file from that interrupted case. A first continuation
setup had a command quoting error and ran no cases; its logs are preserved in
`r1-trial-offline-20261212-verification-continuation`. The local continuation
driver ran only the five unfinished cases and the trial checks against the same
extraction, then reverified both trees. No package rebuild or timing rerun.

The consolidated result is
`.codex-build/r1-trial-offline-20261212-resumed/verification.json`.
This is same-host, loopback, synthetic verification only. No real key setup,
provider calls, clean-machine qualification or production activation. Public DNS
and TLS, account access, actual model behavior and the billed framing bound are
not established. Trusted-runtime limitations remain unchanged.
