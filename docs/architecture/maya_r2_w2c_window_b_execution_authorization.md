# Window B standalone qualification authorization

The operator approved one execution of BQ01-BQ06 on the existing frozen
implementation, stopping at the first failure. No W2-C gate rerun, source
change, or new continuation is authorized.

Approved source freeze SHA256:
`880e9eec23990ab24cc715fe337dd96a65ac826d9598777b63fd900da2640387`.

Retained source-review findings, accepted as bounded qualification risks:

1. `scripts/check_r2_w2c_window_b.py:81`: a process-handle release failure can
   prevent capture closure and cleanup reporting.
2. `scripts/check_r2_w2c_window_b.py:244`: a final integrity verification failure
   can prevent the consolidated result from being published.

Neither finding is waived as an acceptance criterion. If cleanup, integrity,
or consolidated evidence is missing or uncertain, withhold qualification
acceptance, preserve the partial evidence and stop. No retry, repair, or
automatic continuation. A successful standalone run is not C05a acceptance.

The 74 accepted W2-C observations, two failed C05a attempts, earlier
qualification evidence and nine spent R1 campaigns remain historical records.
Only a fresh inert standalone root and its corresponding exact approval are
authorized. The future gate approval remains absent. No real data, build,
credentials or API calls.

The operator runs the approved entry once in ordinary PowerShell. BQ02 is
the only human submission; READY precedes the challenge. Preserve the
actual Window B output and exit status. The other controls are automatic.
