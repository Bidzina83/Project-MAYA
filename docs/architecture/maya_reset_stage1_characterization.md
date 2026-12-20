# Stage 0b Freeze And Stage 1 Characterization

Date: 2026-12-11. User approved the bounded synthetic unsandboxed experiment.
No production pin, Hermes source, installer, network policy or credentials changed.

## Freeze

Hermes source: Bidzina83/hermes-agent commit
`b13e2fd6948a59eeb59fe618914147d97a2ee90a`, clean local worktree.
All 5,463 tracked source-file hashes were recorded and rechecked after execution.
Python: Windows CPython 3.13.14 x64 from the existing Project-MAYA virtualenv.
The Python executable digest and 91 installed distribution names/versions are
recorded in the manifest. All 28 applicable direct dependencies in Hermes
pyproject.toml match that environment. No packages were installed or upgraded.

Hermes uv.lock SHA256:
`00030583dc77cd6fba2d730512ea48ec4871a881ae7e35f42e89f1d427415abf`.
Full transitive lock reproduction, wheel hashes and clean installation remain
unverified; this freeze records the environment actually used, not a certified
reproducible deployment lock. Do not conflate the two.

## Harness And Safety Limits

Harness: scripts/characterize_maya_reset_stage1.py. Each case starts the actual
fork's AIAgent in a separate ordinary Windows Python process with a fresh home,
sanitized environment, synthetic token/content, disabled tools/memory/compression,
no configured fallback and an independent loopback HTTP receiver. A Python audit
hook rejects nonfixture socket connects and subprocess launches in the child;
this is a test guard, not a claimed OS containment boundary. No MockTransport.

Raw fixture payloads and local runtime diagnostics are retained only in the
workspace experiment directory. Do not reuse the harness with customer data.
Process exit and home-file inventory are recorded; no universal external-state
or external-network absence claim follows from receiver counts.

## Preserved Initial Run

Evidence: .codex-build/reset-stage1-20261211/{freeze,results}.json.
The initial settings did not produce a valid positive control. Startup queried
/api/show; completion requests used stream=true despite a request override.
The initial SDK client reported max_retries=2. The cancelled case terminated
after a metadata receipt, not a model request, and is not cancellation evidence.
Some cases hit the host deadline; causes beyond recorded stages are unproven.
These results are preserved and not relabeled as passes.

One source-informed corrective cycle, within the plan's budget, used the native
_disable_streaming switch, a narrow _create_openai_client override setting
max_retries=0 and timeout=3 seconds, and explicit model.context_length and
model.ollama_num_ctx of 65536. The receiver signals cancellation readiness only
for /v1/chat/completions. Fork source was not patched. The native/private nature
of these extension points means upgrades require regression testing.

## Corrected Real-Process Observations

Evidence: .codex-build/reset-stage1-20261211-corrected/{freeze,results}.json.

| Case | Completion receipts | Actual result |
| --- | --- | --- |
| Success | 1 | completed=true, failed=false; fixture answer returned; natural exit |
| Endpoint unavailable | 0 | completed=false, failed=true; natural exit |
| Fixed HTTP 403 refusal | 1 | failed=true, no final answer; natural exit |
| Two-second delayed response | 1 | Fixture answer returned; natural exit; this is not timeout testing |
| Host termination after request receipt | 1 | Child terminated; not cooperative cancellation or rollback |
| Malformed JSON | 1 | failed=true, completed=false; natural exit |

All observed requests in the corrected run targeted /v1/chat/completions with
stream=false. Natural-result cases reported zero tools, SDK retry setting zero
and application attempt budget one. Automatic-dispatch retry was not observed
at this receiver. No model metadata requests remained in the corrected run.

Important: Hermes may return error text in final_response while failed=true.
The existing Maya normalization of final_response alone must not label those
results successful or publish them as business answers. Correct classification
must inspect native completed/failed status and preserve denial/error outcomes.
This is a proposed Stage 2 adapter correction, not implemented in production.

## Decision And Remaining Work

The corrected profile demonstrates useful real Hermes model exchange outside
AppContainer. Proceeding to Stage 2 design is supported; no governance or memory
acceptance follows because neither was connected in these tests.

Cooperative cancellation, timeout beyond the configured transport limit, and
durable audit failure are not qualified. The termination experiment cannot
promise undo of a request already received. These must remain explicit before
integrated governance acceptance. Memory registration/failure binding identified
in Stage 0 remains open. No second corrective characterization cycle is implicit.

Corrected freeze SHA256:
`296ebecebc3b240d905f270f1d6341767d8d2aa0183eb1fbb5e03c55a045989b`.
Corrected results SHA256:
`f10619ae3acc9bd67d4c79b66714aa986f30492674ca0a400e33901b4b0c8faa`.

Assertions over six corrected observations and the source rehash passed.
This is local source-based Windows execution, not an installed artifact test,
AppContainer test, production certification or universal bypass-prevention proof.
