# W2-A correction batch: source review handoff

Status: implemented and frozen for source review only. No W2-A acceptance
case, fixture setup or approval submission has been executed. The operator
approved the consolidated five-finding correction and the bounded V2
schema-marker fixture approach. Execution requires a separate approval.

## Corrections

1. S01.10: commit the schema-2 marker transaction and verify the marker via
   independent read-only reopening before testing. The original frozen DB
   hash is retained for the refusal comparison. This is unsupported-schema
   rejection, not qualification of a historical V2 DB layout or migration.
2. S01.15-S01.19: create a host-owned startup-authority descriptor separately
   from the command file. Pass its digest via the trusted process launch.
   Verify matching action, fixture, profile, actor, target, run/command
   identity, config/policy pins and independent provisioning-audit bytes.
   Enrollment receives the supplied receipt as the stimulus, not as authority.
   The positive case verifies the actual persisted receipt and logical digest,
   exact new grant and refusal of a normal read before binding.
3. A06a-b: record the precise named persistence boundary, attempted or
   observed bytes/hash and timestamp. A consumed-file failure is classified
   only when the injected fault was observed; terminal-file failure propagates
   the corresponding injected error. Require a valid current decision and
   independently join the consumed/terminal evidence, file absence or durable
   presence, unchanged DB and refused replay for each write/readback substep.
4. S02.07 and S03 paired cases: independently derive and verify the exact
   reviewed data, policy, binding and source list; assert paired intermediate
   no-effect state, current/stale challenge distinction, denied/accepted
   consumption facts, scope-fault barrier and independent final read. Retain
   existing committed-binding audit and journal receipt joins.
5. Cross-cutting: retain unchanged 30/34/45/90-second bounds, observe natural
   process exit and actual capture/handle closure, record A05 lock/helper/
   publication ordering, bind source hashes to the reviewed freeze rather
   than recomputing a new accepted inventory, and compare R1 history to the
   accepted W1 freeze. The final report distinguishes observed case passes
   from verified passes and cannot report a complete gate if final integrity
   fails. Evidence digests include console, database and journal files, with
   the intentional junction excluded from traversal.

## Freeze and preservation

- [Corrected executable mapping revision 2](maya_r2_w2a_executable_mapping.json):
  all 48 observations, unchanged IDs/order and semantic criteria.
- [Corrected source freeze](maya_r2_w2a_source_freeze.json): 77 exact file
  hashes, explicit corpus hashes, source/chunk IDs and offsets. Dynamic
  collection and command identities are to be recorded before each future
  tested command in the new evidence root.
- Pre-correction source, mapping, freeze and handoff copied without alteration
  to `.codex-build/r2-w2a-source-review-1`. Prior W1 and R1 evidence untouched.
- Static verification: four source files parse; inventory 48, unmapped zero;
  77 frozen file hashes match; nine spent R1 ledger hashes match accepted W1.
  W2-A evidence root and execution-approval record remain absent.

No runtime acceptance result is claimed. Review the corrected mapping and
source before authorizing one gate execution. No real data, builds, keys,
activation or provider requests.
