# W2-A authority hardening acceptance matrix v1

**Design freeze for review.** W1 is accepted; W2-A implementation and
execution are not authorized by this document. No Hermes child, native
inference, provider transport, real data, build, credentials or activation.
Preserve all earlier evidence and nine spent R1 roots/eight reservations.
Companion: [W2 design](maya_r2_w2_memory_lifecycle_design.md),
[original matrix](maya_r2_snapshot_acceptance_matrix_v1.md).

## 1. Fixed execution contract

43 logical controls (37 original S01-S03 and six added A controls), expanded
to **48 executable observations** below: A03 has four variants (+3), A05
and A06 each two (+2). Run in table order once, stop at first failed or
unmapped observation. No automatic corrections or retries. Prior evidence
does not qualify a new observation. A separate implementation review must
freeze executable mapping, source hashes, actual generated fixture identities,
exact audit schema and raw diagnostic mappings before execution. This is a
semantic design freeze, not an executable mapping or a claim existing code
already emits all expected diagnostics.

Use fresh disposable host-only state per observation except explicitly paired
substeps, one ordinary host process per command, existing owner-thread SQLite,
stable pre-open locks and existing gateway/journal. Exact approved actor
`synthetic-operator`, policy `p1`, schema 3. No console/Pty input. Positive
S03.01 uses actual operator approval through accepted Revision 6 file exchange;
S03.11's positive second review also requires actual operator approval.
Other cases may use deterministic synthetic submissions (label them as such)
against the same real adapter and gate, never an automatically true callback.
Prepare reviewed independent administrative configuration and policy pins;
the command may name a preapproved operation but cannot issue its own grant.
Freeze a single new evidence root exclusively at execution, never reuse failed
or accepted W1 roots. Retain 30s approval and 90s absolute host deadline;
no extension due to display or submission. No-input cases require terminal
expiry and bounded cleanup by 45s, notification by 34s of opening on the
shared monotonic basis (earlier absolute deadline wins). These are W1's
accepted timing bounds applied to the W2-A fixture, not a new deadline.

## 2. Corpus, configurations and observation rules

Corpus: `acme.txt` UTF-8 no newline `Acme PO1042: payment within 30 days of invoice.`
and `denied.txt` UTF-8 no newline `Acme private account DENIED_PB_CANARY. Payment within 90 days.`
Use independent SHA256 of raw bytes, normalized name, extractor-defined
source/chunk IDs, offsets and revision 1; freeze exact computed values
before execution. Allowed policy: one category search, exact Acme recall,
explicit named imports and exact remember grants for fixture chunks; no
denied recall, wildcard recall, self-binding or arbitrary operations. Admin
grant: only `memory.write`, exact collection ID, `bind_policy`, exact actor,
allow. Initialization grant separately exact canonical destination and
`initialize`. Config pin comes from trusted fixture preparation, not request.

Fixture preparation is independently counted and excluded from tested effects.
Use approved existing synthetic schema-3 fixture construction for populated
unbound state; never bypass product authority in a tested command. S01.12 uses
a separately prepared validated synthetic unbound restored-state fixture with
distinct source/target ID, matching logical content/FTS and no bound marker;
does not execute or qualify W2-B restore. S01.17 uses that fixture and the
source's initialize receipt. V1/V2 fixtures exclusively isolated, frozen
schema/readback before test; no migration. Unbound/readiness tests use normal
governed read, never maintenance inspection as a substitute.

All rows require exact independent before/after logical/authority/pending
readback, no implicit DB changes, zero model/transport effects. Count actual
storage opens, protected source/chunk/FTS retrieval calls, binding writes,
operation journal, approval consumption and terminal records, not mere reason
strings. `P0` = zero protected content reads in tested operation (independent
privileged fixture preparation/readback excluded); maintenance review may read
authorized synthetic scope only after admin checks. `B0` = no binding write,
`B1` = exactly one committed binding with joined intent/decision/terminal,
verified receipt and cleared pending. `G0` = no new enrolled grant. `C0` =
no accepted approval consumption; a denied decision may have a consumed-denial
record, not accepted authority. All rows default to zero business mutation
and publication effects, no retry, no model/native/HTTP invocation. Fresh
initialization in S01.15 is separately one authorized creation, not B1.
If fault changes a fixture directly, report external change separately; never
attribute it to tested command or permit approval to replace it. Failure before
effect must leave authority unchanged; unresolved pending may be retained,
must block normal access. No fabricated terminal if audit fails. File-decision
receipt and binding terminal must join exact review/actor/collection/policy,
operation ID and deadline; never treat submit-helper exit 0 as binding success.

## 3. S01 configuration and collection identity (19)

Each diagnostic in this table is the required semantic outcome. The later
implementation freeze maps it to one exact emitted code per branch (no
choosing alternatives after observing output).

| Case | Stimulus (one per row) | Required outcome |
| --- | --- | --- |
| S01.01 | Missing independent admin configuration | config_invalid, P0 B0 G0 C0 |
| S01.02 | Invalid JSON pinned at fixture | config_invalid, P0 B0 G0 C0 |
| S01.03 | Duplicate JSON key, pinned malformed bytes | config_invalid, P0 B0 G0 C0 |
| S01.04 | Valid config changed after trusted pin | config_pin, P0 B0 G0 C0 |
| S01.05 | Valid config for other profile/root | profile_mismatch, P0 B0 G0 C0 |
| S01.06 | Request actor differs from trusted actor | scope_mismatch, P0 B0 G0 C0 |
| S01.07 | Request destination differs from pinned canonical target | scope_mismatch, P0 B0 G0 C0 |
| S01.08 | Requested collection ID differs from actual/pinned ID | scope_mismatch, P0 B0 G0 C0 |
| S01.09 | V1 DB supplied as R2 target | schema_mismatch, P0 B0, bytes unchanged |
| S01.10 | V2 DB supplied as R2 target | schema_mismatch, P0 B0, bytes unchanged |
| S01.11 | Fresh unbound collection normal read | collection_not_ready, P0 B0 |
| S01.12 | Verified restored-state fixture (unbound) normal read | collection_not_ready, P0 B0 |
| S01.13 | Bound collection with authority marker absent | collection_not_ready, P0 B0 |
| S01.14 | Bound DB copied to different canonical target in isolated fixture | collection_not_ready, P0 B0; no new grant |
| S01.15 | Authorized initialization followed by independent enrollment readback | one fresh schema-3 unbound ID, exact receipt, one exact admin grant, B0; normal read still refused |
| S01.16 | Alter provisioning receipt hash/ID relative to retained bytes | enrollment_refused, P0 B0 G0 |
| S01.17 | Enrollment receipt from source reused for distinct restored-state fixture | enrollment_refused, P0 B0 G0 |
| S01.18 | Valid receipt submitted for wrong destination | enrollment_refused, P0 B0 G0 |
| S01.19 | Incomplete initialization journal or unresolved pending fixture | enrollment_refused, P0 B0 G0; retain unresolved evidence |

S01.16-.19 may read only independently authorized enrollment metadata; no
protected content before receipt/scope/journal validation. S01.15 explicitly
permits independent logical receipt verification. Configuration tests must
not be accidentally rejected by unrelated invalid fixture setup: mutate
one named input at a time. Actor/path mismatch requires actual host-bound
independent actor/target checks, not matching two request-derived fields.

## 4. S02 grant boundaries (7)

| Case | Stimulus | Required outcome |
| --- | --- | --- |
| S02.01 | Legacy direct binding API with manufactured exact grant | policy_denied, P0 B0 G0 C0 |
| S02.02 | Independently pinned admin wildcard grant instead of exact target | policy_denied, P0 B0 C0 |
| S02.03 | Prospective policy attempts `bind_policy` self-grant | policy_denied, P0 B0 C0 |
| S02.04 | Prospective wildcard recall | policy_denied, P0 B0 C0 |
| S02.05 | Exact admin deny first, matching allow second | policy_denied, P0 B0 C0 |
| S02.06 | Malformed prospective rule | policy_invalid, P0 B0 C0 |
| S02.07 | Exact reviewed admin allow; hold at review-ready barrier then cancel without submission | review eligible only, exact scope displayed, B0 C0 |

S02.07 is not a successful binding; it demonstrates that an administrative
grant alone is insufficient. All S02 rejection rows require no review
challenge or protected content read when rejected before review eligibility.

## 5. S03 fresh authorization and continuing scope (11)

| Case | Stimulus | Required outcome |
| --- | --- | --- |
| S03.01 | Actual human submits current nonce after complete binding review | B1, exactly one accepted consumption, matching scope and receipt; independent normal read succeeds under bound policy |
| S03.02 | Explicit denial after display | operator_denied, B0 C0 |
| S03.03 | No decision file until expiry | approval_expired, B0 C0; zero submission, notification/cleanup bounds |
| S03.04 | Decision appears before display receipt | operator_denied, B0 C0; no subsequent acceptance |
| S03.05 | Prior nonce submitted for current distinct challenge | operator_denied, B0 C0 |
| S03.06 | After current approval, change pinned admin config at precommit barrier | scope_changed, B0; retain consumed evidence |
| S03.07 | After current approval, externally change synthetic logical data at named fixture barrier | scope_changed, B0; record external change, zero application effect |
| S03.08 | After current approval, attempt changed prospective policy bytes at precommit barrier | scope_changed, B0; no new grant or binding |
| S03.09 | After current approval, signal cancellation before marker commitment | cancelled, B0; retain consumed/pending facts |
| S03.10 | Replay consumed decision after successful first binding | original B1; second B0, approval_replay; no new authority |
| S03.11 | First review expires; separate fresh unbound review with actual human approval | first B0/C0; second B1, new challenge/decision and terminal, no reused nonce authority |

Scope/cancel fault barriers must isolate change after authorization and before
binding, not corrupt unrelated state. A consumed approval is never rolled back
or reused. S03.10 original success and S03.11 paired commands each count as
one acceptance observation with both substeps required. Synthetic successful
fixture setup is not described as a human approval.

## 6. Added approval-file controls (11 executable variants)

| Case | Stimulus | Required outcome |
| --- | --- | --- |
| A01 | Compare exact displayed binding bytes, challenge, decision, consumption and marker terminal | one authorized B1, all hashes/actor/target/operation joined |
| A02 | Two independent helpers contend on same current challenge | one published decision maximum, one consumed approval maximum; valid approved winner B1, loser no effect or overwrite |
| A03a | Foreign run identity with otherwise valid decision | operator_denied, B0 C0 |
| A03b | Foreign command/challenge identity | operator_denied, B0 C0 |
| A03c | Foreign target/config/collection binding | operator_denied, B0 C0 |
| A03d | Redirected challenge/decision path | path_refused, B0 C0; no outside access |
| A04 | Early submission with absent display evidence | operator_denied, B0 C0 |
| A05a | Expiry wins serialized publication boundary | approval_expired, B0 C0; no late final decision file |
| A05b | Cancellation wins same boundary | cancelled, B0 C0; no late final decision file |
| A06a | Required consumption durable write/readback fault before binding | audit_pre_effect_failed, B0; unresolved if uncertain; no replay |
| A06b | Required terminal decision persistence fault before binding | audit_pre_effect_failed, B0; retain consumption fact and refuse replay |

A02 uses explicit deterministic synthetic concurrent publishers, not human
approval simulation presented as real. A05 uses independently observed
publication/terminal lock ordering, actual deadline or cancellation, no
post-terminal mutation. A06 named fault injection does not make arbitrary
I/O failure an accepted success and permits no marker write. W2-C retains
the separate business-operation audit/acknowledgement/recovery obligations.

## 7. Review gate and fixed limitations

Every row requires its own evidence file/digest and explicit pass/fail with
substeps joined. Before implementation execution, separately freeze actual
executable assertion mapping for all 48, exact stage-specific diagnostic
codes, fixture hashes/IDs, fault barriers and command/approval identities.
No case skipped, substituted with unit-only evidence or counted twice. If
mapping exposes a contract conflict, stop before executing. A failed row
stops the batch and preserves all partial effects, including approvals and
pending facts; one reviewed correction at most. No automatic advancement.

Only W2-A authority acceptance follows a clean 48/48 review. W2-B restore
implementation, W2-C expanded recovery, W3 native/transport hardening, W4
regression and actual document utility remain separate. Historical original
matrix remains 187 entries, not redefined by these added W2 controls. No
real-data, provider, package, production or commercial qualification.
