# W2-B timing and evidence correction: source review

The operator approved the focused three-gap correction and the three review
clarifications. This is source-only implementation; no standalone control,
W2-B gate case, fixture host, provider request or native turn was executed.

## Implemented scope

- `scripts/r2_w2b_evidence.py` provides the shared observation and validation
  code for approval timing, exact SQL access and proof evaluation. It does not
  issue authority or change the production policy, store or runtime. An SQL
  statement outside its frozen inventory is recorded and fails qualification;
  this is deliberately not a SQL access-control claim.
- `scripts/r2_w2b_host.py` adds W2-A-style durable expiration notification,
  the observed bind start/return (a late return remains an actual committed
  effect), store/connection/cursor rows and authorization evidence, and one
  outer proof or read timing pair under the actual owner lease. Source-file
  read size is recorded without source bytes. No nested proof double-counting.
- `scripts/check_r2_w2b.py` joins actual challenge, terminal, capture, process
  handle, independent cleanup, commit and deadline evidence. The S04.02
  synthetic no-input substep precedes its fresh human bind. It retains the
  38 existing counted cases and the previous source/restore/ownership checks.
- `scripts/check_r2_w2b_evidence.py` maps ten standalone controls to shared
  validation code and actual isolated SQLite/R2 fixtures where required.
  T01-T03 and V02 use synthetic evidence values, not runtime timing results.
  P01-P04 and V01/V03 exercise actual operations; explicit fixture-only state
  preparation is not credited as approved binding. T03 rejects late commit
  evidence without claiming that the observer prevented or reversed it.

## Review inventory and execution boundary

- [Correction contract](maya_r2_w2b_timing_evidence_correction_contract.md)
- [38 acceptance mappings, revision 3](maya_r2_w2b_executable_mapping.json)
- [Ten standalone mappings](maya_r2_w2b_standalone_mapping.json)
- [Source freeze, revision 3](maya_r2_w2b_source_freeze.json)

The original design acceptance matrix stays byte-identical. The former 79
revision 2 frozen inputs and freeze are preserved under
`.codex-build/r2-w2b-source-before-timing-evidence`, with original freeze digest
`8265fbdf810cb4cea97596bd7c5c4c44b35179925edf4860ebc79da95380733b`.
The earlier 78 revision 1 and 77 W2-A source inputs remain separate.

Review both mappings and actual implementation before qualification approval.
Standalone execution needs a separate `maya_r2_w2b_standalone_approval.json`
bound to the exact source freeze; the standalone runner uses an exclusive new
output directory and stops on first failure. W2-B additionally requires matching
standalone results and a distinct `maya_r2_w2b_execution_approval.json`. Neither
record is issued. No automatic retry, no W2-C advance.

The source-only inventory does not prove the observer's runtime compatibility,
completeness, or timing. In particular, the observer classifies supported SQL
and correlates rows actually returned through Python, not arbitrary same-user
SQLite access or SQLite's internal page reads. That bounded scope is subject to
the ten qualification controls and subsequent W2-B gate, not assumed passed.
