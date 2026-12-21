# W2-C consolidated correction batch - source review, revision 2

Status: corrected source and executable mappings frozen for review. No gate
or standalone qualification execution, build, real data, keys or API calls.
The operator authorized one consolidated correction of the five review
findings. The original 94-observation design matrix is unchanged.

## Correction inventory

1. `History.manifests` joins membership to the original pinned command;
   `predecessors` follows every member's operation-time predecessor, checks
   its origin, exact manifest digest, joined completion and fork/cycle checks.
   Current target tip and physical fingerprint remain separately checked under
   the current target lock. Historical joins use retained publication evidence,
   not unlocked peer databases. No automatic history rewrite or broad new lock.
2. `publication_facts` records the actual source, backup and destination facts
   under the complete lock set, including exact backup manifest/DB hashes,
   logical equality, fresh restored identity and receipt. Reconciliation cannot
   infer a backup or restore from the primary's digest alone. The bounded
   inspector reports unknown if the publication proof or predecessor is
   insufficient and leaves original state unchanged.
3. `facts` reuses the existing business-memory catalog/chunk/FTS validator;
   completion now checks predecessor state for unchanged transactions, empty
   initialization, binding-only change, mutation identity/authority and
   unchanged publication participants. Effect, approval and maintenance
   observations are joined to the retained completion. This is supported-path
   trusted-runtime evidence, not adversarial or power-loss attestation.
4. The runner exercises restore enrollment as well as member admission;
   requires the intended target refusal; adds evidence checks for ACK, terminal,
   actual commit attempts, collective close, observation publication boundaries,
   retained forced-stop state, physical and journal preservation, exact source
   provenance and stale restored grants. The 94 dispatcher entries now include
   their assertion-family inventory. The exact design IDs and order remain.
5. Standalone Q01-Q04 require the extracted runtime used by the W2-C gate,
   bind Python, SQLite extension and DLL/archive hashes, and retain connection
   attempt/open/close traces, DB/sidecar hashes and separate per-control results.
   The acceptance entry checks the same runtime identity, control results and
   evidence inventory. Q01 still tests the previously unqualified quiescent
   WAL read-only behavior; failure must stop the qualification.

## Frozen review inputs

- [Executable mapping, revision 2](maya_r2_w2c_executable_mapping.json)
- [Standalone four-control mapping](maya_r2_w2c_readonly_mapping.json)
- [Corrected source freeze](maya_r2_w2c_source_freeze.json)
- [Unchanged acceptance design](maya_r2_w2c_acceptance_matrix.md)

The first candidate's 95 inputs and source freeze were archived before any
correction under `.codex-build/r2-w2c-source-before-correction`, original freeze
SHA256 `83f0e42c29908b28c41554509eab8269d3e90fc97d241b36d7c4d3dbf70b5054`.
The W2-B 85-input archive and all nine R1 spent campaigns remain preserved.

Source parsing and mapping inventory comparison are static checks only. The
corrected code has not been executed; neither the real fault reachability nor
SQLite read-only behavior is qualified. Conduct a consolidated source and
mapping review before separate approval of standalone controls. Preserve the
first source review, all historical evidence and the stop rule. Do not treat
the freeze or this record as permission to execute anything.
