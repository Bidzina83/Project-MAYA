# W2-C Q08-Q10 continuation

Status: frozen source review only. The operator accepted Q02-Q07 as bounded
successes and approved a focused loader correction, not execution.

The Revision 2 remaining-controls run exited 2 after six passes. Q08 failed
before its first initialization: the ordinary host incorrectly passed a
formatted source freeze to the canonical live-record reader. Its child
naturally exited 1 with `record_format`; handle and capture closed. No Q08
database was created. Q09 and Q10 were not executed. Retain this failure.

## Frozen prior evidence

- Revision 2 freeze: `2ba4e9afcf198dd08e9493fe10de3c210ea3c7bb023c77c5c1f4ab45f290a5bc`.
  All 135 inputs and manifest are archived at
  `.codex-build/r2-w2c-completion-v2-before-continuation`.
- F01-F06 result: `9612610628f09f8c121685242667293778f3928eac7e587d7f87086eb56332ce`;
  six original row hashes and the spent approval remain required.
- Q02-Q07 accepted result: `2f8483f4c64c7f5176b1bd4a9383d9f6faa1a15ec7a1735042551e99a4bf2efc`;
  all 40 evidence hashes, including the failed Q08 child, remain required.
- Q01 remains accepted mechanism only, formally failed, independent P7 absent.
  Retain all historical archives and nine spent R1 campaign ledgers.

## Focused implementation boundary

Use one hash-first formatted-freeze loader in the continuation parent, the
restricted Q08 ordinary child, and the Q08 cleanup worker. Canonical live
authority/approval/operation records keep their strict reader. Scope checks,
inventory verification and the same extracted runtime remain mandatory.
If a child exits without a report, the parent names the exit and retained
stderr instead of obscuring the original failure with a missing-file error.

Only orchestration, loader and evidence binding files change. The verified
copy implementation, lock ownership, gateway, store, eligibility validator,
fault stimuli and all original expected outcomes remain unchanged. Recheck
each unchanged Revision 2 input against its original hash, and validate the
six old control rows against their original evidence root as data only.
The historical F04 path fixture established the key/label algorithm for the
planned Revision 2 paths; new Q08 targets must independently match the exact
continuation path layout and distinct ownership keys in the actual run.

Execute exactly Q08, Q09, Q10 in order in a fresh root
`.codex-build/r2-w2c-continuation-1`, under separate approval. Stop at the
first failure. No Q01-Q07 or F01-F06 rerun. The three-control result is not
represented as a fresh nine-control pass. The later full gate separately
joins the six accepted rows and three new rows and binds both result hashes;
its 94 original observations remain required, with its own authorization.

If the continuation fails, stop for a deliberate recovery-scope decision.
No implementation or execution expansion, real data, build, keys or API calls.
