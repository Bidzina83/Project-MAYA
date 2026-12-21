# W2-B simplified evidence correction: source review

The operator approved exactly three focused evidence corrections after the
revision 3 review. No new architecture, production source change, execution,
or relaxation of the 38-observation acceptance matrix is authorized.

## Three corrections

1. P04 retains the actual denied and unknown retrieval attempts in a separate
   rejected trace, closes the lease, then opens a fresh lease for authorized
   verification and backup. The observer does not grant authority. Retrieval
   cannot receive maintenance credit, including when a trace is validated in
   non-retrieval mode. The shared validator requires an explicitly expected
   verify/backup/restore phase and matching prior collection allow before
   protected reads, writes or a backup transfer in that phase. P04 also rejects
   a maintenance evidence copy with the matching grants removed. The original
   failed observations remain retained, never combined into a healthy trace.
2. T03 adds the independent observed-process-exit constraint to the existing
   approval, commit, deadline and closure ordering. Its sixth negative sample
   finishes the commit after observed exit but before expiry. This is a
   synthetic evidence-validation check, not a claim of runtime prevention.
   Actual late committed effects still remain visible in the host trace.
3. V01/V03 independently construct the expected complete eight-field proof
   identity, policy binding, context, canonical proof bytes, source/chunk
   hashes, revision and original expiry from the fixed synthetic fixture and
   its collection identity. They compare those values to the returned
   `FrozenContext`, retaining actual and expected bytes as synthetic evidence.
   V03 verifies the original proof before removal and rejects the same
   unchanged proof after removal while unexpired. Existing real pre-admission
   refusal and timing observations remain in place.

## Freeze and stop

- [38 acceptance mappings, revision 4](maya_r2_w2b_executable_mapping.json)
- [Ten standalone mappings, revision 2](maya_r2_w2b_standalone_mapping.json)
- [Source freeze, revision 4](maya_r2_w2b_source_freeze.json)

Revision 3's 84 inputs and source freeze remain byte-identical under
`.codex-build/r2-w2b-source-before-simplified-evidence`. Its freeze SHA256 is
`612e8ba6db7c8c05b40ee4112d53fe2a9c3d145a8d242fa21cc495ef17f16099`.
The three earlier source archives, accepted W1/W2-A evidence and spent R1
campaigns remain separate. The original W2-B matrix is unchanged.

No new production code or SQL inventory is introduced. No standalone or W2-B
acceptance execution approval is issued. Review the correction, then if
explicitly approved run the ten standalone controls once in frozen order.
If qualification fails, retain evidence and stop for a product/qualification
decision. Do not enter another automatic correction loop.
