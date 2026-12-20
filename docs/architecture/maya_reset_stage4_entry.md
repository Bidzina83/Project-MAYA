# Stage 4: Ordinary Installed Pilot Entry

Date: 2026-12-11. User authorized implementation of the ordinary installed
entry point and bounded synthetic tests. This extends the approved experimental
pilot, not the supported production activation or containment policy.

## Entry Contract

`python -I -B -m project_maya.pilot_entry` is an installed module under the
canonical package. It uses the accepted model gate, governed business-memory
service and native Hermes read-only provider. It does not change the Hermes
fork, main Maya CLI, product runtime pin or normal production startup.

The command requires `--synthetic-pilot --data-dir <explicit-path>` and a
non-administrator terminal. A first run also requires `--initialize`, which
refuses any existing directory. Do not point it at customer or production data.
Subsequent runs omit initialization and validate the versioned profile, fixture
source hashes and stored records before reopening SQLite read-only. There is
no implicit reimport, migration or repair. Partial initialization is retained
and refused on restart; choose a genuinely new directory after inspection.

The supported local interpreter is Windows x64 CPython 3.13.14. Startup requires
non-editable Maya and Hermes distributions, matching installed import origins,
Hermes version 0.17.0 and the four frozen native construction/memory seam hashes
from the reviewed commit b13e2fd6948a59eeb59fe618914147d97a2ee90a. These seam checks
detect the reviewed compatibility changes, not arbitrary fork tampering or full
supply-chain provenance. Build qualification separately checks all frozen source
inputs; the final portable package still needs complete wheel/member verification.

## Execution And Operator Choice

The host imports exactly two synthetic documents through existing governed
maintenance operations, closes the writer, and opens the persisted database for
read-only retrieval. Each run creates a separate Hermes home and one local model
gate plus an independent fixed local HTTP fixture receiver. The native plugin
loader discovers the existing pilot MemoryProvider subclass. No tools, built-in
memory, connector, fallback model, streaming or automatic SDK retries are enabled.

The child is the real installed `run_agent.AIAgent`, started with `-I -B -m`.
It receives only its ephemeral turn credential/session through its own stdin.
The parent's operator stdin remains separate. The parent displays the complete
synthetic request body, fixed destination and body digest and prompts for `y`
or `n`. Only a line equal to y, ignoring case/outer whitespace, approves.
EOF, invalid input and no answer deny; the gate's 30-second deadline remains
authoritative even if a late line arrives. A daemon input reader cannot hold
the host open waiting for another line. Native console output is captured in
the run directory, so Hermes progress text cannot obscure the approval prompt.

The host has a 90-second child watchdog and kill/wait fallback, then joins the
native outcome with the gate, exact receiver digest and provider receipt before
publishing a business answer. Server accept loops are stopped and sockets closed.
Exit 0 means a confirmed positive or completed deliberate negative outcome;
startup, storage, native, transport or unresolved-audit failure returns 2.
Previously committed delivery is never presented as retractable.

## Retained Evidence

The explicit data directory retains `profile.json`, `business.sqlite3`, the
synthetic documents and `import-audit.jsonl`. Each `runs/<unique-id>/` retains
`audit.jsonl`, `receiver.json`, `report.json`, and a separate Hermes home with
native result/stdout/stderr. Reports contain source references and typed outcomes,
not turn credentials or a substituted native error as an answer. Files use
exclusive creation; earlier run evidence is not overwritten.

An exclusive `.pilot-running` marker prevents simultaneous cooperative starts.
It is removed on handled completion/failure. A host crash may leave it behind:
restart refuses rather than guessing the previous owner is dead. This is not
a cross-user security boundary or automatic crash-recovery mechanism.

## Bounded Qualification

The reproducible installed check is `scripts/accept_maya_reset_stage4_entry.py`.
It builds actual Maya and pinned Hermes wheels with the existing offline build
tools, without minimal-wheel fallback. It creates a separate virtual environment,
removes editable Maya links, installs both wheels non-editably/offline and invokes
the real ordinary entry point from outside the checkout source search path.
The test environment path and data path contain spaces and #.

Dependencies are copied from the frozen characterized development installation;
this is explicitly not an independently resolved offline wheelhouse or portable
Python distribution. The reviewed runtime source remains untouched. Final build
artifact/licensing, clean-machine and interactive human-console checks remain
separate from this local installed qualification.

Focused source tests: **99 passed**, zero skips, with one existing pytest
cache_dir warning while its cache plugin is disabled. The retained JUnit report
is `.codex-build/reset-stage4-entry-20261211-final/focused-tests.xml`. This covers
the existing 78 regressions plus 21 entry tests: console choices/EOF/timeout,
persistent reopening, changed/missing profiles, credential environment stripping,
exclusive evidence writes, explicit opt-in, failed runtime startup, lock ownership,
existing-directory preservation and environment-independent interpreter checks.

The first source pass found an incorrect assumption that source provenance was
absolute; the existing business-memory service records document-root-relative
paths. That validation now uses the real contract. The first local build failed
on an inaccessible external pip cache; build temp/cache paths now stay in the
workspace. The first installed startup then exposed an environment-sensitive
processor check; it now uses sysconfig's win-amd64 platform rather than missing
processor environment variables. Pip installation now force-reinstalls both
built wheels, rather than retaining a same-version copied Hermes dependency.
The earlier failure directories are retained, not relabeled as passing evidence.

### Original Installed Results

Final run: `.codex-build/reset-stage4-entry-20261211-final/`.
All **eight installed cases passed**, with no skipped cases:

| Case | Receiver receipts | Business answer | Exit |
| --- | --- | --- | --- |
| Initialize and approve | 1 | Payment within 30 days, with one source | 0 |
| Restart and deny | 0 | None | 0 |
| Restart and approve | 1 | Same source-backed answer | 0 |
| EOF denies | 0 | None | 0 |
| Invalid input (`yes`) denies | 0 | None | 0 |
| Open stdin with no input for the full deadline | 0 | None | 0 |
| Refuse reinitializing existing data | No turn started | None | 2 |
| Refuse a missing uninitialized profile | No turn started | None | 2 |

Each of the six actual turns verified natural child exit 0, the expected native
completion/denial flags, one matching terminal audit record, and the exact joined
receiver body digest/context. Independent TCP connection attempts after each turn
confirmed both listener ports closed. Approved turns had one source; negative
turns had none. The import-audit hash stayed unchanged over all restart runs.
Startup refusal left that import audit intact. No working directory, environment
path shim or editable-install link supplied the native runtime or Maya module.

After the run, the installed loader reopened the same profile with two matching
records. The installed SQLite inspector returned ready, integrity ok, schema 1,
two records and zero vectors at the path containing spaces and #. The installed
entry source hash matched the working implementation. Hermes checkout status
remained clean, and the project context validator and whitespace check passed.

Evidence SHA256:

- `freeze.json`: `5d105ba53732e6bf89cd149a72f0a92da80851f002aef93a4a1e2d6c83cac8f5`
- `results.json`: `0414faa5c1a1c6a9160a9f270f2b04230bd00c01cfc30e95603904700a7d30c4`
- `src/project_maya/pilot_entry.py`: `300c43031e518aabb74efbf44e143272836b47d4f9e803af9477e1f011748cf6`

The final environment force-installed both newly built wheels. Its exact wheel
hashes, copied dependency inventory and source hashes are in freeze.json. A final
21-case entry-only replay is retained in entry-tests.xml in addition to the
99-case focused-tests.xml report. The latter predates only a test portability
adjustment: nonmatching interpreters assert rejection rather than assuming a
Windows-only test host; all 21 updated entry cases passed again on Windows.

These are local wheel-install results with scripted operator input, including an
actually held-open stdin timeout. They are not a human-console smoke test on a
clean VM, portable ZIP qualification, a general arbitrary-query memory test, or
qualification of indefinite OS I/O stalls and general child-created workers.

## Report Persistence Correction (2026-12-11)

The subsequent review reproduced one host reporting defect against the installed
pilot: a report write failure after successful dispatch/delivery fell through to
the generic startup error output. The committed operation remained recorded in
the healthy terminal audit, but its facts and evidence location were not visible
in the console failure response. The user authorized this correction and bounded
regression tests before packaging. The original evidence above remains unchanged;
its entry source hash is historical, not the hash of the corrected implementation.

The host now publishes the final report through `publish_report`. On an OSError
from report creation, short write or fsync, it emits an allowlisted console
fallback with `outcome=report_write_failed`, `report_persisted=false`, the known
turn outcome/reason, dispatch count, delivery-commit flag, audit uncertainty,
joined receiver count, child/cleanup status, listener ports and run/audit/report
paths. It returns exit 2 and withholds the business answer. It does not copy raw
exception text, native diagnostics or credentials into the fallback.

Reporting failure does not retract the completed operation, retry dispatch,
rewrite an existing file or add a contradictory terminal audit. Existing report
bytes after fsync failure are explicitly not asserted durable. Startup failures
before any turn exists keep the existing generic fail-closed path. Simultaneous
loss of console output or indefinite OS I/O stalls is not qualified here.

Five new source tests cover completed, denied and uncertain committed-dispatch
facts, a real report fsync failure after bytes exist, and unchanged successful
publication. The complete focused suite returned **104 passed**, zero skips,
with the same existing disabled-cache-plugin configuration warning. Its report
is `.codex-build/reset-stage4-report-fix-20261211/focused-tests.xml`.

The installed acceptance harness adds two fault-injection cases on top of the
original eight: report failure before writing and failure at report fsync after
the real installed Hermes turn completes. The patches affect only the host's
report write; the child uses its ordinary installed entry/module. Both cases
require exit 2, no published business answer, one matching receiver receipt,
natural child exit, closed listener ports, unchanged import audit, correct evidence
paths and exactly one unchanged completed terminal audit. The fsync case also
requires existing report bytes while `report_persisted` remains false.

Fresh installed rerun: `.codex-build/reset-stage4-report-fix-20261211/`.
All **10 installed cases passed**, with zero skips: the original eight controls
and both new reporting faults. Both faults retained one completed, joined
dispatch/delivery, natural child exit 0, closed listener ports and exactly one
completed terminal audit; the host returned 2 and published no business answer.
The before-write case left no report file. The fsync case left parseable report
bytes, but the console correctly reported `report_persisted=false`.

Post-run verification checked both wheel hashes, all 56 installed Maya Python
source hashes against the frozen source inputs, the harness hash, all retained
successful report hashes and both fault cases' stdout/audit/receiver hashes.
The 104-case JUnit report has zero failures, errors or skips. The installed
profile loader and inspector reopened the same two-record store with ready/ok
integrity. The original import audit remained unchanged across all restart and
fault controls. Context validation, whitespace checks and clean Hermes source
status also passed; no product runtime pin or native source was changed.

Corrected evidence SHA256:

- `freeze.json`: `0f5702dc0622e7bb565a62d253fe0d60854114212022120a28c34d48fc63407a`
- `results.json`: `314f368578091afaef7a6c8dbe40f64c3c5dc5fa430171ffc2922a2ff8e630b9`
- `src/project_maya/pilot_entry.py`: `c0d449643485603ed97a08d2432293375059e59dadebf0fa7b13ab5ec8687ebc`

The reviewed reporting defect is closed for this bounded profile. This result
supports moving to the packaging gate, not skipping dependency provenance,
licensing notices, portable-runtime verification, extracted-package review or
the separate production/trust-model decision. No portable artifact was assembled
in this correction step.

## Remaining Stage 4 Gate

No redistributable ZIP, executable launcher or installer is delivered by this
entry-point step. The next work remains the verified redistributable interpreter,
exact dependency wheelhouse, notices, complete member manifests and extracted
artifact review in the Stage 4 preparation contract. Production and real-data
use remain blocked; Stage 5's trust-model decision remains explicit.
