# W2-B consolidated correction: source review handoff

The operator authorized one correction batch covering the five consolidated
review findings. The 38-observation acceptance matrix and its timing and effect
requirements are unchanged. Revision 2 of the executable mapping is for source
review only; execution still needs a new approval bound to the corrected freeze.

## Corrections

1. **Independent restore enrollment.** The trusted parent reconstructs the
   expected receipt from the authorized source/profile/policy, backup manifest
   and hashes, independently inspected restored catalog/identity and the
   observed publication operation. It compares the actual receipt to those
   expectations. The enrollment config pins that expected receipt, audit hash,
   exact destination grant and a separate parent-owned process observation.
   The enrollment path requires natural exit zero, closed process/capture
   handles, verified owner cleanup, and no unresolved publication; it also
   verifies the retained receipt, terminal, three journals and read-only target
   under the shared locks. Publication results already known committed or
   uncertain remain visible if owner cleanup throws. This is trusted-runtime
   evidence, not tamper-proof attestation or general crash recovery.
2. **S04.12 actual partial-open cleanup.** Fault injection now raises from the
   first schema query after SQLite returns a real connection. It does not close
   the connection. The existing `R2Store._open` exception path must close it;
   the gate joins the same open/fault/close identity, lock ordering, unchanged
   AB state and independent lock reacquisition.
3. **Independent command scope.** The runner validates the case/action,
   admission names, planned operation/revision, fault and barrier, and exact
   publication sibling paths before writing pinned startup scope and a separate
   command. The host reconstructs and checks the command from that scope and
   fixture identity before effects. Ordered per-case policy rules omit unused
   refresh/remove/delete and maintenance permissions; no denied recall.
4. **Restore negatives.** S13.06/B11 use the restored path with the old ID and
   grant, then the correct restored ID with the old exact grant. The expected
   additional refusal is `host_exact_grant_required` after a real store open,
   distinct from the `scope_mismatch` branch. B12 presents an unmodified valid
   receipt against a separately pinned wrong-target grant; it also retains the
   altered receipt, initialize receipt, missing closure and actual unresolved
   terminal variants. Positive enrollment still requires fresh human binding.
5. **Acceptance assertions.** The common checks join audit and journal identity,
   phase, digest and decisions; binding data, receipt and approval; actual
   connection/lock identities, captured marker, owner thread and natural exit;
   independent pre/post logical/FTS state, journal and destination inventory;
   exact admitted records, context and proof identity/expiry. The AB/AD fixtures
   are corrected, contention uses different Acme and Beacon backup contents,
   verifies the acquired lock prefix and refused key, and retains contender
   source/backup equality. B09b exercises the actual multichunk proof and full
   reconstruction. B03/B06 inspect fresh proofs without renewing the old proof.
   Invalid source controls retain unchanged sentinel hashes. The UTF-8 refusal
   is emitted at the actual document decode boundary rather than by a generic
   host exception translation.

## Freeze and boundaries

- [Matrix](maya_r2_w2b_acceptance_matrix.md) remains unchanged.
- [Executable mapping revision 2](maya_r2_w2b_executable_mapping.json) retains
  all 38 unique entries and names the strengthened shared assertions.
- [Corrected source freeze](maya_r2_w2b_source_freeze.json) covers the same
  original input inventory, with this correction handoff added.
- Original 78 frozen inputs and original freeze are retained under
  `.codex-build/r2-w2b-source-before-correction`. The original freeze SHA256 is
  `1ab850c79bfe987b850a14f44a72056ea0340660117aec35450410efc7e10c47`.
  Historical W2-A inputs and accepted evidence remain separate.

The source review must still judge the actual code, not merely the case count.
No W2-B acceptance or preparatory host command was executed. No native turn,
real data, package, credentials, activation, provider call or W2-C advance.
