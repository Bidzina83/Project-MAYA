# W2-C Window B submission qualification contract

Status: operator-approved qualification design preparation, for review only.
No implementation, standalone execution, gate rerun, build, key or API call.

## 1. Failure and scope decision

The first full gate completed 74 observations and stopped at C05a when the
manual challenge expired without a decision. The operator accepted those 74
results. The first 20-case continuation reached its READY checkpoint, but
the actual Window B command failed with `ModuleNotFoundError` for
`r2_w1_approval_file`. This was not a missed operator response: the submitter
never reached the decision publisher. C05a expired, with zero bind attempts,
zero bind commits, natural exit 2 and verified handle/capture closure 30.121
seconds after challenge opening. No later case ran. Both C05a failures remain
failures. The 74 accepted observations remain accepted and must not repeat.

The extracted Python has a `python313._pth` restricting the module search
path to its own runtime paths. The parent and host explicitly add repository
source/script directories; `r2_w2c_submit.py` does not add its own directory.
The supplied Window B traceback identifies this missing import boundary.
Do not alter `_pth`, global Python settings, the runtime binary, dependencies,
governance, SQLite mechanisms or the 30/34/45/90-second limits.

Preserve the original 94-case gate, the accepted prefix evidence index and
the failed continuation. In particular pin:

| Retained record | SHA256 |
| --- | --- |
| Original gate result | `1886619ca83fdcba215f2d30ce8de456d7029905b0d6964a019e40caab1c505f` |
| Accepted prefix evidence index (75 manifests, 12,700 entries) | `11abfc123c7eeb3cd0e7f35389fb49f427d23cbad0a2cec0e341a557a04ca98d` |
| Failed continuation result | `b6bb1ceaa4de37c507b803db2329ba0b4b16413615771072be4ff1ab2b2ac9a7` |
| Failed continuation C05a manifest (56 entries) | `5c5259eef251bcb16772fbcd6006f10eab777495bf345d1a60f3d3f5f0217bde` |
| Failed continuation run freeze | `04199f2dcf5c803b6d766ddac738b43930d88ad2f0caf4e0590e8f9e3e702227` |
| Failed continuation source freeze (150 inputs) | `9e0b91b074ba240e29ea6723ecff8f216fd3c07ccd4476dedba659927fb486aa` |
| Spent continuation approval | `48e8a00a2e0604f95172e35c47754ef256e3b93542f89682ffac1d0bdf65e15a` |

Verify all nested evidence hashes and the earlier
qualification results, source archives and nine spent R1 campaign ledgers.
Do not open historical SQLite databases using SQLite. Preserve the user's
reported Window B traceback as an operator-supplied observation; do not
claim it was captured directly by the parent process.

## 2. Smallest sufficient correction and test surface

After separate implementation approval, archive the current 150-input freeze
and verify every archived byte. Correct only the submitter bootstrap: resolve
its own script directory and insert that exact directory before importing
`r2_w1_approval_file`. Verify the imported module origin and frozen hash;
do not accept a module from the current directory or unrelated environment.
Keep the existing submit, locking, canonical-record, source-inventory and
host-consumption implementation. Do not broaden scope or add a second approval
mechanism. The same corrected submitter bytes must be used in qualification
and any later C05a continuation, with the same runtime and invocation flags.

Use a new standalone, default-off approval-file fixture, no business-memory
operation. The fixture generates canonical `W2-C` run, command, config,
challenge and display records using the existing approval-file helpers.
Include the full frozen source inventory required by the ordinary W2-C
submitter, not a reduced mock inventory, and use representative path lengths.
The parent uses the existing `await_decision` to create, consume and terminate
the review, not an imitation. It observes actual process/capture/handle
closure. A separate, explicitly approved qualification root is permitted
only for this fixture, with an exact reviewed allowlist, fresh one-use run
root and no real gate authority. Do not accept arbitrary run roots supplied
by a caller. The qualification route must not authorize a real gate folder
or either spent continuation. The fixture uses synthetic inert scope data;
there is no SQLite open, native Hermes turn, binding, external connection,
credential or document ingestion. No use of `submit()` directly in the
parent to qualify the Window B entry point.

Freeze the exact invocation format displayed by the parent:

```powershell
& '<pinned extracted python.exe>' -B '<absolute scripts/r2_w2c_submit.py>' --challenge '<fresh challenge.json>' --decision '<current code or n>'
```

The placeholders above describe a future generated command, not commands to
execute now. Qualification uses the same extracted interpreter, exact script,
flags, argument quoting and ordinary PowerShell working directory as C05a.
Use one shared command formatter or otherwise statically bind the emitted
command bytes. No `PYTHONPATH`, external Python, `-c` import workaround,
manual `_pth` edit or hidden dependency installation. Capture actual helper
exit, stdout/stderr, PID, timing and cleanup for non-interactive controls.
For the real human positive control retain Window B transcript/exit evidence
and independently join the resulting decision and host terminal evidence;
do not invent a parent-owned helper process handle for a user-owned command.

## 3. Fixed standalone observations

Use a fresh command/nonce for each applicable observation. Stop at the first
unexpected outcome. Six observations, in this order:

| ID | Stimulus | Required observation |
| --- | --- | --- |
| BQ01 | Invoke the exact entry with `--help`, using the pinned extracted Python and `-B` | Natural exit 0, expected argument help, correct module origin, no import failure, no decision or other effect. Startup/cleanup within 90 seconds. |
| BQ02 | Fresh synthetic review; independent operator confirms READY before challenge creation, reviews it and executes the full displayed command in Window B | Helper exit 0; exact canonical decision equals displayed challenge; one matching consumed/terminal approved record before monotonic expiry; matching nonce, config, source inventory and run binding. Parent observes completion and closure by 45 seconds. No actual binding or DB/network action. |
| BQ03 | Repeat BQ02's already consumed exact command through the same executable | Nonzero exit, explicit refusal, original decision/consumption/terminal bytes unchanged; no second publication. |
| BQ04 | Fresh review, explicitly submit `n` through the same command path | Helper exit 0 means decision submitted, not approved; host terminal denied, no approved result; exact records and cleanup. |
| BQ05 | Fresh review, no decision until expiry; then execute the displayed stale command | No decision before expiry; terminal expired, notification by 34 seconds and verified closure by 45 seconds; stale helper refuses with no decision. |
| BQ06 | Fresh inert fixture, attempt wrong challenge/run scope and then a separately prepared hash-mismatched source inventory | Both invocations refuse explicitly before decision publication; no repair, alternate source or fallback. No modification of any historical or live source file. |

All timed reviews retain the unchanged 30-second approval window. READY is
before review opening and is not authority. BQ02 must be a genuine independent
human decision, not a script choosing its own nonce. BQ04-BQ06 may use owned
synthetic helper subprocesses with the same executable/arguments to establish
the actual refusal behavior; no product claim from simulated user approval.
Capture raw canonical records, IDs, digests and decision count. No positive
result may be obtained by weakening source checks, replacing a stale challenge,
extending deadlines or relabeling a failure. The qualification result binds
all six observations, exact source/runtime pins, exact fixture root and prior
history. Preserve failed evidence before any later decision.

## 4. Review gates

1. Review this contract. After separate implementation approval, freeze the
   exact six executable mappings, helper/bootstrap, fixture and source inventory.
2. Source review must establish one canonical route, exact launch parity and
   history preservation. Only then separately authorize one BQ01-BQ06 run.
3. If any observation fails, stop; the test-interface correction loop is
   exhausted. Reconsider the operator interface or recovery scope explicitly.
   No further diagnostic iteration or W2-C replay by default.
4. If 6/6 pass, review actual retained evidence and decide whether to authorize
   a new 20-case continuation. Bind the independently qualified Window B
   mechanism, retained 74 successes and both prior C05a failures. Keep the
   readiness checkpoint and the unchanged full acceptance criteria. The
   six observations do not complete C05a or qualify the 20 remaining cases.

No W3 advance, full gate rerun, product release, real data, build, key setup
or provider calls follow from any standalone qualification result alone.
