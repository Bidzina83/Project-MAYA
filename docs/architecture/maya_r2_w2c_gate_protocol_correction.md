# W2-C full gate protocol correction

Status: source review only. No execution approval or run.

The operator accepted Q08-Q10 (three passes, exit 0), completing the nine
remaining standalone observations across two runs. The original Q08 failure,
accepted bounded Q01 mechanism, and F01-F06 evidence are retained.

During preparation of the full-gate commands, a static mismatch was found:
the parent emitted `W2-C-completion-continuation` as the live run revision,
but the existing approval-file scope and source-inventory validation accept
`W2-C`. No full gate was launched. The focused correction restores `W2-C`
in the emitted record; no change to the approval mechanism or case mapping.

The prior 141-input source freeze and manifest are archived in
`.codex-build/r2-w2c-continuation-before-protocol-correction`, with original
freeze SHA256 `681ccdf96d6c6a710201f664351373b1d1823533a39801bffe200f492ed5a22b`.
The new gate-only freeze is distinct from the continuation freeze: the latter
must remain unchanged because the successful continuation result binds it.
The gate verifies the archive and every unchanged previous input and pins
the accepted continuation result:
`57009951f2b832c4259f306828d798a85e62d52966aa6566b0dfb76dfbb3afc6`.

Only `scripts/check_r2_w2c.py` changes among the previous frozen files. All
94 executable acceptance entries, six pure-data entries, nine standalone
entries, runtime binaries and product mechanisms remain unchanged. The new
approval file is `maya_r2_w2c_gate_approval.json`; it must not exist until
separate review and authorization. The unspent gate output remains
`.codex-build/r2-w2c-completion-3`. No Q01-Q10 or F01-F06 reruns, real data,
builds, keys or provider calls are authorized. Stop at first gate failure.
