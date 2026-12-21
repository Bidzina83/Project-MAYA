# W2-B accepted bounded lifecycle and ownership evidence

**Status:** operator accepted W2-B as a bounded success on 2026-12-21.
DP-B is satisfied. W2-C design only is authorized. No W2-B rerun,
implementation or new execution follows automatically.

## Accepted execution

The single Revision 4 gate ran in `.codex-build/r2-w2b-lifecycle-1`, run
`d0370af8d74d415bae8224fb74210f25`. The operator reported exit 0;
the retained result has `complete=true`, `integrity_verified=true`,
`failure=null`, no unpassed cases and 38/38 matching observed passes.
The preceding standalone qualification in
`.codex-build/r2-w2b-evidence-qualification-1` passed 10/10 controls.

| Evidence | SHA256 |
| --- | --- |
| W2-B `results.json` | `aaf80fe4adcbf7ca9e01c84d93e78bd4b32551350bfa700a2aa856531cf09773` |
| W2-B run `freeze.json` | `a2685f397fbcda754dc1b1671b2e6d80b6a80dac6771d01d0c09d8c9ff7fc16c` |
| [Revision 4 source freeze](maya_r2_w2b_source_freeze.json) | `b6c0495bbdfe332c7ae0ee4deb9a9a3e69cd713b80e7f302f85afee4fd95893d` |
| [Acceptance mapping](maya_r2_w2b_executable_mapping.json) | `45aa4dadcc5ba4393e1b16d79b2102b38712b7225a3d5d63800ad9932f32bf9f` |
| [Standalone mapping](maya_r2_w2b_standalone_mapping.json) | `7dc4e40d8ef8c5190dad285f68dd2fcc45849c52577f375148ecfe12cbdc5d34` |
| Standalone `results.json` | `5d2b5c1bb3bf5b8c11e0bcd22b258e3bd6684157bb440dd8c27255f13ce9ed22` |

The independent read-only review verified 85 frozen source inputs, 6,926
distinct hashed gate evidence files and 67 standalone evidence hashes. All
296 recorded host commands exited naturally (259 exit 0, 37 expected exit 2),
with observed process-handle and capture closure. No forced stops or forbidden
host-only process/network attempts occurred. The four historical source
archives, accepted W1 and W2-A evidence and all nine spent R1 campaign ledgers
were preserved and verified. No new native Hermes turn, credential, provider
request, real-document admission or package build occurred.

## Qualified effects and limitations

- All S04 ownership cases passed, including four independent contenders refused
  before database open. S04.13 deliberately left owner cleanup unresolved:
  contention was refused while live; exit and subsequent lock reacquisition
  were observed. This is not a healthy close or proof of arbitrary crash recovery.
- B01-B10 qualified explicit import, idempotence, revision refresh, stale refusal,
  tombstone/removal, reimport, scoped read/write denial and authorized verification.
  Old proofs were rejected; removed content did not return in active recall.
- B11-B12 qualified backup/restore logical equality, a distinct unbound restored
  identity, independent enrollment and fresh binding. Five negative enrollment
  variants were refused, including a committed restore with unresolved terminal
  evidence. That fixture remains unresolved, not a healthy restore.
- The review observed 65 mutation commits, 45 binding commits and 27 publication
  attempts across the gate and its preparatory commands, including negative-case
  fixtures. These are effects, not additional passed acceptance observations.

| Timing observation | Notification or commit from review opening | Complete capture closure |
| --- | ---: | ---: |
| S04.02 expiry (no commit) | 30.0357 s | 30.1694 s |
| S04.02 human bind | 13.6258 s | 13.7832 s |
| S13.05-host restored human bind | 11.6056 s | 11.8082 s |
| B12 restored human bind | 13.3685 s | 13.5816 s |

There were 46 reviewed timing observations (45 approvals, one no-input expiry)
and 33 read/proof evaluations, with the longest evaluation 0.0417374 s. The
accepted authority and lifecycle limits were not relaxed.

W2-B qualifies 17 complete historical entries (13 S04 and four S13), the
host-only portion of S13.05, and 20 added B observations. S13.05 still requires
native restored-turn qualification in W3. Combined with W2-A, 54 complete
historical entries are qualified; the 187-entry inventory is not satisfied.
This is not crash/power-loss recovery, production, adversarial isolation or
customer-data qualification. Earlier failures and unresolved fixtures remain
unchanged. Local audit is not tamper-proof.

Next: [W2-C interrupted operations, recovery and reconciliation](maya_r2_w2c_recovery_reconciliation_design.md).
