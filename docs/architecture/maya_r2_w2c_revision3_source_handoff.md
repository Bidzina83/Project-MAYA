# W2-C Revision 3 source handoff

Status: implementation and executable mappings for review only. No execution
approval. The operator approved the three design clarifications and scoped
implementation, not standalone or full-gate execution.

## Correction inventory

- `r2_inspection.py` provides verified copy lifecycle, exclusive Windows
  handle probe, original and copy identity/hash comparisons, narrow cleanup
  and fail-closed scratch admission. A membership directory keyed by the
  digest of the entire held collection-key set retains `members.json` so
  residue blocks every member independently of profile. An incomplete or
  unrecognized membership record blocks the namespace. Distinct original
  and copy identities are mandatory; only bytes and hashes match.
- Recovery journal opts the existing owner into the copy mechanism. Existing
  enrollment, backup verification, staged restore verification, receipt
  readback and independent restored enrollment use read-only auxiliaries on
  copies. Existing policy/receipt checks remain; the recovery session adds
  exact pinned maintenance authority and audit for these auxiliary reads,
  including pre-intent restore verification bound to the command digest.
- Reconciliation and final observation preflight the full closed member
  set. Publication effect readback retains the existing real live-owner
  connection and inspects closed peers separately. Reference reader uses
  independent SQL against a verified copy, not the product fact result.
- Both gate entrances are disabled by new versioned approval paths. The
  94 original case identities/stimuli are retained, with added inspection
  invariants. The ten standalone mappings include a real child process for
  the cleanup-residue control and named failure/copy evidence.

## Review inputs and limits

- [Revision 3 contract](maya_r2_w2c_verified_copy_revision3_contract.md)
- [Ten control design](maya_r2_w2c_verified_copy_revision3_controls.md)
- [94 executable mappings](maya_r2_w2c_executable_mapping_v3.json)
- [Ten executable mappings](maya_r2_w2c_readonly_mapping_v3.json)
- [Revision 3 freeze](maya_r2_w2c_source_freeze_v3.json)

The new Q08 source invokes the actual history admission guard under a fresh
other-profile lock after natural worker exit. It isolates that guard before
history lookup; it does not itself execute an end-to-end provision/enrollment
and binding workflow. Review whether this isolation is sufficient for the
approved otherwise-admissible-target requirement before standalone execution.
Review native exclusive-handle behavior, scratch identity/access restriction
checks, failure paths, all-member preflight, audit ordering, and parent/child
copy evidence independently. No source claim is runtime qualification.

Revision 2's 103 frozen inputs, freeze, spent standalone approval and failed
result were copied and verified under `.codex-build/r2-w2c-revision2-source-before`
before changes. The original failed database and both sidecars remain at their
original evidence paths. The nine spent R1 ledgers match the accepted W2-B
inventory by file hash without SQL access. Earlier evidence and archives are
unchanged. Do not rerun historical controls or use their approval for Revision 3.

No Python execution, database operation, test gate, packaging or provider call
was performed in preparing this source candidate. Source and mapping review
must precede separate standalone qualification authorization.
