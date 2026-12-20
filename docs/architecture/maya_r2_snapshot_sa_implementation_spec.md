# R2 Snapshot S-A Implementation Specification

Approved clarification batch, 2026-12-20. S-A only; native Hermes, real data,
packaging, keys, activation and provider calls remain excluded. The 111 S01-S07
IDs in matrix v1 remain mandatory. S-B/S-C require separate acceptance.

## Stable lock namespace

The trusted startup profile pins an existing canonical state root containing
`ownership/` and an allowed collection parent. Provision that infrastructure
before requests. A lock filename is SHA-256 of the Windows-normalized canonical
absolute target path encoded as UTF-8, with `.owner` suffix. All supported
operations use the same namespace (not a lock inside the target directory).
Reject redirected paths, case aliases that resolve differently, targets outside
the pinned parent and alternate data streams. Acquire nonblocking, one attempt,
before target creation/open or inspection. Never unlink lock files. Acquire
source, backup and target locks in sorted key order, release in reverse order
after all owned handles close. A profile lock in the same root serializes host
commands. Ownership is thread-bound, not an authorization or isolation boundary.

## Durable operation admission

Use the existing local durable audit and existing SQLite pending row. Add a
host-side append-only operation admission record under the stable ownership
root, not inside the database or backup. Bind it to profile, target key, operation
ID, actor and configuration digest. Before any effect, persist/read back an
exclusive `started` record; refuse if any prior started record lacks an exact
matching independently verified `closed` record. Keep records, never delete
them on successful completion. Malformed, mismatched or partial records deny.
For multi-target operations record all touched targets before opening either.
Do not treat the SQL pending deletion as the final admission transition: verify
marker/logical effect, terminal, receipt, pending acknowledgement and its
readback before writing the final `closed` record. If acknowledgement deletes a
row then raises, started remains unmatched and restart denies. If host dies
after a valid closed record, prior effect is finalized, not automatically replayed.
If close/readback of the final record is ambiguous, retain unresolved evidence;
do not claim completion. The supervisor records its verdict separately and must
confirm exit/cleanup before the next command. No automatic reconciliation.

## Deterministic fault boundaries

All numbered cases retain matrix v1 expectations. For S05.01/.02 inject before
pending insertion: no pending or marker; S05.03 inject before pending commit,
verify absent row; S05.04-.11 inject after pending commit, before marker commit:
pending retained. S05.12 raises before marker transaction commits, B=0;
S05.13 commits then raises, B=1 observed independently. S05.14-.18 all inject
after marker commit, before acknowledgement; S05.19 before pending deletion,
S05.20 after deletion commit before readback. Every latter case retains unmatched
started, independent of SQLite pending. S05.26-.30 inject terminal append fault
after confirmed logical effect for each named operation. No receipt/terminal
success may be inferred from a return code alone.

S07.12 inject cancellation before native-delivery commitment (D=W=P=0);
S07.13 after commitment before synthetic write invocation (D=1,W=P=0).
S07.14 before local publication commitment (P=0); S07.15 after the synthetic
publication is independently observed (P=1). The latter retains the observed
fact even if finalization fails. S-A uses simulated effect fixtures for these
four cases, not actual native delivery or provider attempts. Count them in a
separate synthetic effect namespace and leave actual L/A/F/D/W/P zero. No claim
of native runtime qualification follows.

Before acceptance run, map every ID to executable assertion, exact diagnostic,
fixture/effect counts and timing, freeze hashes. Missing mappings are a blocker,
not a skip. Run the complete fixed gate once with stop-on-first-failure; preserve
all evidence and stop for review. No native group may begin from partial passes.
