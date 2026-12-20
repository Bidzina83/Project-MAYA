# R1 Offline Implementation And Evidence

Date: 2026-12-11

Status: offline implementation and bounded execution complete; results pending
user review/acceptance. This is not R1 overall acceptance.

The subsequent [review and proposed amendments](maya_r1_offline_review_and_amendments.md)
retain these passing cases but identify an uncovered reservation-time transport
binding defect. Do not treat the candidate as closed/live-ready before that
correction and the two explicit pre-live design decisions. No frozen results
or product source were rewritten by the review.
Real API calls, real-key setup, live qualification and production remain blocked.
Read [the approved R1 design](maya_r1_real_provider_design.md) and Product
Specification V3. This is a source-only candidate, not a new installed artifact.

## Implementation

- `src/project_maya/r1_offline.py`: deterministic native-to-provider body mapping,
  immutable reviewed wire bytes, scope-drift checks, variable structured response
  admission, current-source citations and bounded usage validation. It subclasses
  the existing memory/model gate rather than creating another policy engine.
- `Campaign`: explicit exclusive initialization, exact campaign/manifest binding,
  transactional SQLite reservations, twelve-attempt limit and USD 0.02 reservations
  within USD 0.25. Restarts reopen, not initialize. Failed/uncertain reservations
  are retained. Independent connections/processes contend on the same transaction.
- Only loopback transport is implemented. The only admitted credential is a fixed
  non-provider dummy loaded through the existing SecretStore contract. No real
  HTTPS provider path, real key prompt, dependency installation or live CLI exists.
- The accepted synthetic gate gained narrow defaults-preserving preparation,
  reservation, header, HTTP-error and response-validation seams. Default fixture
  bytes, policy target, answer and failure behavior remain unchanged. The memory
  binding gained an optional question with its old default preserved.
- `scripts/accept_maya_r1_offline.py` uses real pinned AIAgent, native plugin
  discovery, actual governed import/read, SQLite and DPAPI with local HTTP fixtures.
  Each final case creates a fresh host process and fresh Hermes child. Baseline
  cases reopen the same imported database and campaign; fault cases use separate
  explicit copies/campaigns so intentionally consumed budgets do not reset the
  baseline. No fault campaign can spend externally.

No Hermes source/pin or accepted ZIP was changed. No parallel runtime/memory store
or policy authority was introduced. The SQL campaign ledger is budget accounting,
not another business-memory store. Fixture identities/content are test-only.

## Evidence Locations And Commands

Final frozen evidence directory:
`.codex-build/r1-offline-20261211-frozen/`.

```powershell
.\.venv\Scripts\python.exe -I -B scripts/accept_maya_r1_offline.py --output .codex-build/r1-offline-20261211-frozen
.\.venv\Scripts\python.exe -B -m pytest tests/test_r1_offline.py tests/test_pilot_model_gate.py tests/test_pilot_business_memory.py tests/test_pilot_entry.py tests/test_pilot_packaging.py tests/test_sqlite_inspection_paths.py tests/test_project_context_guard.py tests/test_phase1_secrets.py -q -p no:cacheprovider --junitxml=.codex-build/r1-offline-20261211-frozen/unit-tests.xml
```

The native command refuses an existing output directory; use a new explicit
workspace directory for a separately approved replay, never erase evidence.
`freeze.json` records 59 candidate source/test/script inputs, interpreter hash,
unchanged installed dependency inventory, reviewed Hermes commit and the accepted
Stage 1 source freeze hash. Each final host verifies hashes before/after execution
and records the input-manifest digest. Parent/child audit hooks refuse external
connections/DNS in this cooperative test profile; this is a test safeguard, not
product containment. No real-provider request is made to validate credentials.

The source run records **163 passed, one skipped, six subtests passed** in
`unit-tests.xml`. The skip is the existing non-Windows secret-store fallback test,
explicitly inapplicable on Windows; it is not an R1 required-control skip. There
is one known pytest warning for cache_dir with the cache plugin disabled. R1's
54 tests include real Windows DPAPI round-trip/delete, field/scope drift, key
failures, replay, expiry, malformed/oversize/truncated responses, 401/403/429/5xx,
disconnect/deadline uncertainty, independent-process budget contention and commit
failure before/after durable reservation. Existing pilot report-failure behavior
is also exercised with a variable R1 committed answer.

The frozen native command completed with **27 cases passed**, zero skips, all
owned children exiting naturally with code 0 and listeners closed. Results are
recorded case by case in `results.json`, per-case reports, wire captures, native
reports/stdout/stderr and durable audit files. All six baseline cases used fresh
host/child processes against the same persisted imported store, each sending once
to the local fixture. The first/restart source references match and baseline
business records are unchanged. The baseline campaign contains six reservations.
Fault cases preserve their deliberately separate offline campaign identities.

Post-run verification joined every fixture receipt to the reviewed-body audit
hash, checked terminal reasons/counts (or explicit unresolved audit status), all
27 report input digests and unchanged hashes for all 59 frozen candidate inputs.
The original accepted ZIP still hashes to
`636d3edbce8524f85b7dc5b649106eb228dd9056039c977c5abf8e849478f7ca`.

| Frozen evidence | SHA256 |
| --- | --- |
| freeze.json | 9beccbe348d2ee18ad8a25d6a96d12bf4502f0dab2d1fd40de18bda858054cc5 |
| results.json | 6bf32a89edebecbef087833a645e8f65d4b0b79914e5f921bc5184f754ff1631 |
| summary.json | 301c6055afd7c1a9ffd3760d44c52857ca200e0eabd61628ccfd530b1ab6fa5e |
| unit-tests.xml | ec753df3b9f2b21b98d38d27b0d2e63bc2772ee6aeb2d5066ca6ac4e0a7234c8 |

These are source-level/native-loopback results, not extracted-package or real
provider acceptance. No paid calls were made and no real credentials were read.

## Retained Development Evidence

The first source run found a campaign-initialization connection not explicitly
closed: a SQLite transaction context manager did not close the connection, leaving
a Windows file handle open. Corrected with explicit connection closure and retained
the missing-ledger regression; subsequent focused tests pass.

`.codex-build/r1-offline-20261211-initial/` retains exploratory native execution
while implementation/testing was still evolving. It is not final frozen-input
qualification. `.codex-build/r1-offline-20261211-final/` is a retained partial
attempt: candidate edits invalidated its source freeze, and the strengthened
guard stopped it at expiry rather than mixing profiles into acceptance.
Neither is silently substituted for the final frozen directory or relabeled.

## Two Live Prerequisites Remain Open

1. Input tokens: the accepted dependency inventory has no qualified model tokenizer
   and framing bound. Current offline response-usage checks are AFTER an effect;
   they are not a valid pre-send token/cost proof. Campaign manifests/reports keep
   token_budget_qualified=false and live_enabled=false. Review the tokenizer/input
   bound design and any dependency change before live implementation.
2. Payload privacy: real Hermes includes home/cwd paths in its generated system
   prompt even with context-file loading disabled. Offline wire captures reproduce
   this and record incidental_host_path_observed=true. Only loopback fixtures saw
   those paths. The current preserve-message mapping has NOT removed them; payload
   privacy remains unqualified. Propose an explicit, versioned host-owned system
   message mapping before approval, with exact final-byte review and negative
   tests. Do not disguise a prompt rewrite as unchanged-message forwarding or
   patch the Hermes core without approval.

These are bounded pre-live findings, not proof of Windows/Hermes incompatibility
and not a reason to resume the historical launcher/ACL cycle. The offline adapter
already demonstrates the real native request/response and policy exchange.
No further native iterations are justified merely to wish away these findings.

## Disposition

Review the completed frozen offline evidence separately from live readiness.
Do not accept R1 overall or start R2 on offline fixture answers. No quality or
prompt-injection resistance claim comes from a fixture generating an expected
answer. After review, approve/amend the two precise pre-live designs and their
bounded offline tests, then separately review an installed candidate and approve
the live trial. The existing no-real-calls instruction remains binding.
