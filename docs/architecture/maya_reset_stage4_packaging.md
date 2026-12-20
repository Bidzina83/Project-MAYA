# Stage 4: Internal Synthetic Pilot Packaging

Date: 2026-12-11. The user accepted the corrected bounded entry-point results
and authorized packaging, dependency provenance, notices and extracted-package
verification. No production activation, real data or real inference is authorized.

## Licensing Decision

The user explicitly rejected MIT for Maya-owned code and identified Bidzina
Tsereteli as copyright holder. setup.cfg now declares Proprietary and includes
MAYA-PROPRIETARY-NOTICE.txt. This is an internal synthetic evaluation package,
not an issued customer EULA or public redistribution approval. Hermes, Python
and dependencies retain their respective notices; proprietary Maya metadata
does not relicense them. Historical MIT metadata and license gaps are retained
in earlier preparation evidence, not silently rewritten.

## Verification Scope

Keep the reviewed Hermes commit and CPython 3.13.14 x64 unchanged. Build Maya
with the corrected licensing metadata, use the source-verified Hermes wheel,
and resolve only the frozen Windows core dependency graph. Download binary
wheels from recorded PyPI release metadata and verify their SHA256, compatible
tags, dependency metadata and RECORD entries. Do not build dependency sdists
or copy a virtual environment. Preserve full bundled license/notice files.

Use the official Python embeddable archive and published digest, retain its
license and SBOM, and configure only package-relative import paths. Assembly,
manifest readback and extracted tests are separate from clean-machine proof.
Retain exact inputs and results and never label missing evidence qualified.

## Verified Inputs And Assembly

Build directory: `.codex-build/reset-stage4-packaging-20261211/`.
The selected Windows core graph contains 65 wheels: Maya and the unchanged
accepted Hermes wheel, plus 63 exact-version PyPI wheels. All versions come
from the accepted installed inventory; optional SDKs and test/build tools are
not included merely because they existed in development. Requires-Dist markers
and requested extras are resolved against that frozen graph, without upgrades.

Each downloaded wheel matches the SHA256 in its retained HTTPS PyPI release
metadata. Its compatible tags, Python requirement, dependency metadata, complete
RECORD hashes/sizes and bundled license assets were checked. Ninety-four notice
assets, including declared AUTHORS files, are retained separately as well as in
the installed component metadata. Missing SPDX expressions are recorded as such,
not replaced with guessed licenses or treated as legal clearance.

The official CPython archive is
`https://www.python.org/ftp/python/3.13.14/python-3.13.14-embed-amd64.zip`.
Its published SHA256 is
`90b4e5b9898b72d744650524bff92377c367f44bd5fbd09e3148656c080ad907`,
also verified against the retained official SBOM. Sources:
[release page](https://www.python.org/downloads/release/python-31314/) and
[archive SBOM](https://www.python.org/ftp/python/3.13.14/python-3.13.14-embed-amd64.zip.spdx.json).
The accepted version is intentionally retained, not silently upgraded to a later
release. The original Python license and SBOM are bundled.

Assembly used an offline, hash-required wheel install into a fresh staging area,
not a copied virtualenv. Package-relative python313._pth entries enable the real
installed libraries and native pywin32 paths without checkout/global-Python
fallback. Generated build-machine console wrappers and local direct_url metadata
are excluded; portable RECORD inventories are regenerated for retained installed
files. Original wheel RECORDs and hashes remain preserved in the verified inputs.
Only Start-Maya.cmd is the selected pilot launcher; general Maya/Hermes CLIs are
not qualified by this package.

The candidate is `Maya-Reset-Pilot-Internal.zip`, 48,479,049 bytes, containing
6,280 payload files plus manifest.json. Full ZIP member readback matched the
manifest. SHA256:
`636d3edbce8524f85b7dc5b649106eb228dd9056039c977c5abf8e849478f7ca`.
This is an unsigned internal evaluation archive, not public redistribution or
a commercial customer release.

## Tests And Evidence

Source qualification: **115 passed**, zero skips. This includes the 104 accepted
entry/memory/gate regressions and eleven packaging tests for UTF-8 publisher
metadata, declared AUTHORS notices, RECORD tampering, incompatible Python,
unsafe archive paths/hosts, cached hash checks and proprietary metadata/notice
alignment. The known pytest disabled-cache-plugin warning remains.

Preflight initially exposed missing AUTHORS handling and Windows default-codepage
decoding in the new helper. Both were corrected before successful preparation;
the unit archive-path fixture was also corrected because Python normalizes ZIP
backslashes on Windows. No runtime, dependency version or enforcement policy was
changed to get these checks green.

The extracted verifier uses two extractions into paths with spaces and #, runs
only the packaged Python with -I -B, removes global Python from PATH, and injects
poison PYTHONPATH/PYTHONHOME plus a synthetic production-home sentinel. The import
probe found exactly the selected 65 distributions and only package-relative
Python search paths. Native approval/denial/restart cases have passed with the
embedded interpreter, not a developer interpreter. The suite also checks
failure controls, memory persistence, terminal audits, independent receiver
digests, closed listener ports, unchanged package manifests and the actual
Windows launcher.

An initial verification command incorrectly used C-runtime argument quoting for
cmd.exe's /c syntax. A direct corrected launcher-help invocation succeeded on
the unchanged archive. One verifier-only correction was made, then the entire
matrix was rerun against two new extractions of the same ZIP. The first partial
run and its verifier snapshot remain in
`.codex-build/reset-stage4-extracted-20261211/`; no partial run was relabeled a
full pass. The archive, entry point and Hermes runtime did not change.

## Final Extracted Results

Final evidence: `.codex-build/reset-stage4-extracted-20261211-final/`.
All **17 cases passed**, with no skipped cases:

| Case | Receiver receipts | Expected outcome |
| --- | --- | --- |
| Approve | 1 | Completed with one source, exit 0 |
| Restart and deny | 0 | Operator denied, exit 0 |
| Restart and approve | 1 | Persisted source reused, exit 0 |
| EOF | 0 | Denied, exit 0 |
| Invalid input | 0 | Denied, exit 0 |
| Full no-input timeout | 0 | Expired, exit 0 |
| Report fails before writing | 1 | Completed facts retained, no answer, exit 2 |
| Report fsync fails after bytes | 1 | Not marked persisted, no answer, exit 2 |
| Read policy denies | 0 | memory_denied, exit 2 |
| Empty retrieval | 0 | memory_empty, exit 2 |
| Failed store | 0 | memory_failed, exit 2 |
| Source changed after approval | 0 | memory_changed, exit 2 |
| Invalid fixture response | 1 | response_invalid, no answer, exit 2 |
| Second clean extraction | 1 | Correct second-copy module origins, exit 0 |
| Refuse reinitialization | No turn | Existing data preserved, exit 2 |
| Missing profile | No turn | No implicit creation, exit 2 |
| Actual Start-Maya.cmd launch | 1 | Default external data location, exit 0 |

The installed inspector reported ready/ok with two persisted records. The
production-home sentinel remained untouched. Each native turn had the expected
completion/failure state, independent receiver digest/context, one appropriate
terminal audit and closed listeners. Import-audit bytes remained unchanged over
the restart controls. Both package trees and the ZIP retained their exact hashes
after testing; the launcher also left no active marker/listeners.

The consolidated local artifact cross-check independently re-read every archive
member, both source-built wheels and all 63 publisher wheel hashes, all 94 copied
notices, the original Python runtime members except the explicitly configured
_pth file, Maya's proprietary metadata/notice, and all 56 accepted Maya Python
source hashes. No development environment, private runtime state, credentials,
working database, native reports or audits were found among package members.
The copied wheel bytes and publisher metadata are retained outside the ZIP for
reconstruction. There is no claim of independently reproducible third-party
builds, signature/attestation validation or blanket commercial legal clearance.

Evidence SHA256:

- Package: `636d3edbce8524f85b7dc5b649106eb228dd9056039c977c5abf8e849478f7ca`
- Inputs: `fa11ad94310be7640769101628d0ea2de9c11c8a8be57798369208792ffda123`
- Manifest: `49447e8850e1acb3c99bbaaa9f585cd851e23487e4657fb04b0ae2ae2c4ceddb`
- Final verification: `061591cd53c8043c9c608268729d5123f88da6f94bc2615c5ba587427eb0aab0`
- Final results: `b57cccc9e13439e5661aefdfc5ebd6a28e8fe471fc6700be0b0d4db8f4f55234`

assembly.json remains a historical assembly record with extraction pending at
that time. verification.json is the subsequent completed local test record;
neither the earlier record nor the archive was rewritten to imply prior success.

## Disposition And Next Gate

The user subsequently accepted these bounded results and corrected the next
trial target to a local machine rather than a VM. Follow
[the local trial runbook](maya_reset_local_machine_trial.md) on the unchanged
accepted ZIP. Trial execution remains pending human results; this change does
not convert existing or upcoming local tests into clean-VM qualification.

The internal candidate is ready for consolidated acceptance review before a
human/clean-VM trial. This is local extracted-package evidence, using the
packaged interpreter in the network-restricted tool environment; it is not an
unrestricted clean-machine test or Maya network-containment proof. Human-console
usability, clean Windows/VM execution, commercial license terms and production
activation remain separate gates. No Azure networking, firewall settings, system
Python or customer/production data were modified. The existing approved Hermes
pin and source remain unchanged.

The package README supplies the exact non-admin first-run/restart commands,
default external state location, approval/denial behavior, failure interpretation
and retained-data/stale-lock cautions. Do not treat this candidate as a production
installer or authorize public redistribution from these tests.
