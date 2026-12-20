# R1 Candidate 3 Consolidated Review

Date: 2026-12-12

Verdict: no blocking runtime or packaging findings. Recommend accepting the bounded
offline installed-candidate results for this exact ZIP, with the low-priority
test-harness finding below recorded. User acceptance is still a separate decision.
No replacement build, runtime edit, timing replay or real API call was performed
for this review.

## Finding

**P3 - Explicitly close the test probe's SQLite inspection connection.**
`scripts/r1_installed_deadline.py:107` uses `with sqlite3.connect(...) as db`.
This is a transaction context, not a connection-closing context. The connection
can remain open until object cleanup; returning from the probe does not itself
prove closure, particularly when exception tracebacks retain frames. A small
in-memory reproduction confirms that the connection remains usable after leaving
that context. The earlier packaging note should not be read as proof of immediate
release on return.

Use an explicit closing context in the next planned harness change and test that
inspection cleanup occurs even on assertion failure. This affects test-code
resource hygiene, not the transport's socket/reader closure or the measured
deadline results. The owning test process completed normally. It does not justify
silently changing or rebuilding the frozen candidate to accept these results.

## Independent Evidence Reconciliation

Reviewed the approved correction contract, packaging and extraction drivers,
installed TLS checks, worker helper/regressions and runtime transport. Independently
read the ZIP and retained outputs rather than relying only on the summary:

- Archive SHA256 matches the recorded candidate:
  `9433578697c67321f5c918c3f186379d0189e919bfe3723e65c8707cc3925f26`.
- The manifest matches its recorded hash. Every archive member matches its
  manifest digest; both independent extracted trees have 6,324 matching files.
- All 60 packaged runtime inputs present in the accepted source-correction freeze
  match that freeze, including the corrected transport. All 96 pre-build frozen
  inputs still match the workspace.
- All 6,112 non-Maya Python/dependency files compared with the accepted Stage 4
  ZIP are unchanged. The 32-file isolated tokenizer bundle matches its cached
  accepted input. The 27-case native fixture is unchanged from the accepted freeze.
- Component notices enumerate 65 main components; the new Maya metadata remains
  Proprietary. Existing third-party notices/provenance remain separate. This is
  not a new legal or commercial redistribution clearance.
- The 27 native case reports reconcile with receipts and audit outcomes: 18 total
  dispatches, 24 matching terminal events and three intentionally unresolved audit
  faults. Terminal actor/turn, request hash, dispatch and delivery facts match the
  reports. In particular, the terminal-audit fault retains `delivery_committed=true`
  despite withholding a healthy answer and marking audit unresolved.
- Provider-shaped payloads have the fixed system projection, admitted message
  structure and pinned model, without the tested host paths or dummy credential.
  The baseline campaign retains six reservations; the exhausted campaign retains
  twelve. No dummy `.secret` entries remain in the evidence tree.
- The five TLS probe results and six installed slow-header reports match the
  consolidated result. Every slow-header observation is below the unchanged
  one-second limit with a 0.15-second budget: 152.534-305.664 ms. Both load-worker
  reports per loaded case contain positive work and at least eight seconds runtime.
  The frozen executed probe asserts dispatch/worker span overlap; its reports do
  not separately persist dispatch start/end timestamps for an independent trace.
- Retained pre-build XML has zero failures, errors or skips and 71 testcase entries,
  corresponding to 65 tests plus six subtests. Fresh review execution of the three
  fake-child startup/cleanup regressions passes. Context validation also passes.
- Original accepted Stage 4 and defective candidate 2 ZIP hashes remain unchanged.
  The final verification record retains SHA256
  `edfef48b32027dd089b8973b84c300bba509f09db4cca0a6bad79f399b018220`.

The existing pytest cache-configuration warning and expected server-side TLS
rejection alerts are not runtime acceptance failures. No failed timing case was
rerun during this review, and the full 27-case replay was not repeated.

## Acceptance And Next Boundary

The bounded DP3 installed gate is supported by the evidence. The original
slow-header blocker is resolved within this candidate's approved measured scope;
the 306-ms loaded observation is not a hard real-time 150-ms guarantee.

Recommend explicit acceptance of these offline results, then a separately reviewed
live-provider readiness checkpoint. Before any paid request, review/authorize the
actual external transport, real credential handling/setup, current provider terms,
cost assumptions and the finite synthetic live matrix. The current candidate is
still loopback/dummy-only; it is not an already-enabled live provider client.

No clean-machine trial, public provider DNS/certificate-chain compatibility,
real-model usefulness, customer-data use or production/commercial qualification
has been established. Provider framing remains an approved conservative assumption,
not a proved billed-token bound. Supported-path governance remains trusted-runtime
governance, not containment or same-user isolation; local audit is not tamper-proof.
`live_enabled=false`, `provider_prompt_bound_proven=false` and
`production_qualified=false` remain unchanged.

See [the packaging and retained-evidence record](maya_r1_tls3_packaging.md).
