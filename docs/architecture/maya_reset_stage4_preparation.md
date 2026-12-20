# Stage 4: Windows Pilot Package Preparation

Date: 2026-12-11. User accepted bounded Stage 3, authorized the legacy SQLite
inspection fix and directed Stage 4 preparation. This document and input manifest
prepare assembly; no runnable ZIP, installer or clean-Windows qualification is
claimed. Production and customer-data activation remain blocked.

## 1. Legacy Inspection Fix And Requalification

The legacy inspector constructed a SQLite URI by concatenating file: with an
unescaped path. It now uses path.resolve().as_uri() + ?mode=ro, matching the
working read-only opener. This makes drive letters, spaces, # and percent signs
unambiguous without enabling writes or repairing databases.

All three prior inspection/doctor failures now pass. The complete focused set
returned **78 passed**, no skips, and one pytest cache_dir warning with the cache
plugin disabled. Six new tests cover normal/escaped/relative paths, no creation
of missing databases, and no repair of corrupt databases. The first new tests
incorrectly assumed no WAL/SHM sidecars could appear on a read-only inspection;
that assertion was corrected while retaining main-database hash and read-only
checks. Sidecar coordination is not an authoritative record mutation.

The one-line inspector fix does not change Stage 3's active retrieval code or
the Hermes fork. Previous test manifests remain historical frozen evidence,
not claims that their whole-file hashes match this later repair. The repaired
sources need qualification again in the extracted package.

## 2. Prepared Inputs

Run scripts/prepare_maya_reset_stage4.py with an unused workspace output path.
The script verifies the pinned clean Hermes source and the Stage 1 installed
dependency inventory and records Maya sources, build metadata, runtime build
inputs, evidence hashes, dirty-worktree status and unfulfilled package conditions.
It does not build, install, download, activate a service or change pins.

Current inventory:
`.codex-build/reset-stage4-preparation-20261211/inputs.json`.
SHA256: `07bf99019036894bc2c83af833169586b3e91189d6e61cbd287b6dc8571ccb46`.
It snapshots the code/build inputs, not later documentation edits or a sealed
release. A final build record must replace its readiness placeholders with
actual artifacts and actual verification, without rewriting this inventory.

## 3. Package Shape And Reuse

Prepare one unsigned synthetic Windows x64 portable ZIP, no admin installer:

```text
Maya-Reset-Pilot/
  Start-Maya.cmd             # starts only the packaged pilot module
  python/                   # verified redistributable CPython 3.13.14 x64
  .../site-packages/         # non-editable wheels installed offline
  manifest.json             # exact artifact/member hashes and identities
  notices/                  # license material for distributed components
  README.txt                # scope, launch, expected results, state location
```

Use the canonical project_maya package from setup.py and a wheel built from
Bidzina83/hermes-agent commit b13e2fd6948a59eeb59fe618914147d97a2ee90a. The fork's
pyproject declares run_agent and related modules; verify their actual presence
in the wheel. Do not substitute the upstream tip or old mandatory-mode wheels.
Reuse existing package verification conventions in scripts/verify_phase1_package.py,
but never treat its fallback/minimal-wheel path as qualification of this pilot.

Do not copy the current virtualenv as a portable runtime. Prepare an exact,
hash-verified transitive Windows wheelhouse for the selected runtime graph and
Maya's dependencies. Installed version inventories are not wheel provenance.
Verify wheel metadata, platform tags and RECORD entries; test that the assembled
environment works offline without pip fetching optional tools or lazy installs.
No platform/runtime upgrade is implied. If 3.13.14 artifacts cannot be obtained
and verified, stop for an explicit runtime decision rather than changing versions.

Package the required data files from the inspected wheels and verify their
inventory. Keep the core namespace and assets intact; inactive connectors need
not be enabled simply because their source is present. Exclude all credentials,
local homes, test outcomes, working databases, debug caches and private config.

Inventory actual notices before redistribution. At preparation time, Maya setup
metadata declared MIT, but no root LICENSE file was found. The later user decision
sets Maya-owned code to Proprietary, copyright Bidzina Tsereteli; see
[the packaging record](maya_reset_stage4_packaging.md). Do not invent license text
or assume metadata alone completes the third-party notice inventory.

## 4. Ordinary Installed Entry Point

The subsequent implementation and bounded evidence are recorded in
[the installed entry contract](maya_reset_stage4_entry.md). This preparation
inventory remains historical, not a sealed manifest of that later implementation.

Current acceptance scripts are repository harnesses: they reference ROOT/FORK,
add source paths and run scripted operator decisions. They are not a distributable
user entry point. Prepare project_maya's pilot entry module before assembly,
reusing the accepted gate, business-memory service and native read-only provider.
No C# launcher, AppContainer, WFP, custom pipe governance or Tailscale.

The entry point must:

1. Verify supported packaged runtime/version and reject an existing/incompatible
   profile rather than silently adopting state. Use a new local pilot data
   directory outside the ZIP; do not overwrite production HERMES_HOME.
2. Import the two synthetic fixtures through the governed host workflow; close
   and reopen before retrieval. Later runs reuse explicitly versioned pilot data,
   not a hidden reset or reimport that erases persistence evidence.
3. Start the local gate and fixed synthetic upstream; construct the pinned real
   Hermes process with the same native provider profile. Pass only ephemeral
   turn credentials, never infer a user identity from the model request.
4. Present the complete synthetic model payload and destination to the actual
   operator, require y/n and preserve timeout-as-denial. No callback that always
   approves, browser/network administration or public provider keys.
5. Publish the joined outcome, source references and sanitized report location.
   Never display native error text as a business answer. Keep uncertain outcomes
   and previously committed effects visible.
6. Bound child/gate/receiver shutdown and revoke the turn token. Retain pilot
   records/audits between runs. Exit nonzero for startup/storage/transport failure;
   a deliberate policy/operator denial is a distinct completed negative outcome.

The source must use installed package imports and bundled resources, not repository
parents, editable installs, inherited PYTHONPATH or acceptance-output directories.
An explicit bundled package search location in the portable Python configuration
is normal installation, not a path shim back into a checkout.

## 5. Assembly And Verification Sequence

1. Complete and test the ordinary pilot entry point and actual operator input,
   including the prior console-input regression risk. Freeze its profile first.
2. Build Maya and pinned Hermes wheels separately and inspect actual contents.
   Resolve the exact offline dependency wheelhouse and notices. No runtime calls
   occur during this build step.
3. Assemble one new portable ZIP with the redistributable runtime. Record every
   member hash and run a full readback; preserve predecessor artifacts.
4. Extract to a path containing spaces and #, with no repository or global
   interpreter on the import path. Check package module origins and interpreter
   identity; disable external network for this synthetic qualification.
5. Run explicit approve and deny controls. Require one/zero independent receiver
   receipts, source-backed positive answer, correct terminal auditing and actual
   child exit. Restart the app to verify persisted memory without reimport.
6. Run packaged denial/empty/failure/stale-source controls plus inspection/doctor
   against pilot data. Confirm no automatic business writes and no fallback.
7. Stop services, confirm process/port cleanup and read retained evidence from
   disk. Test a second clean extraction and startup failure with unavailable data.

Build/source tests alone are not clean-Windows qualification. Keep source-run,
local extracted-package and clean-machine/VM evidence separate. The operator
must not receive a build for trial before the consolidated artifact review and
precise launch/state/cleanup instructions are ready.

## 6. Gates And Stop Rule

Stage 4 preparation is complete when the legacy fix is green and source, runtime,
dependency and evidence inputs and remaining assembly work are explicitly known.
Assembly readiness requires the entry point, verified runtime/wheels and notices;
clean-Windows readiness requires the tests above on the actual artifact.

No new unbounded diagnostics sequence: retain the pilot's one corrective cycle
per architectural obstacle. Stop with a specific failed assumption and product
decision if the same obstacle remains, rather than asking the user to run
successive lightly reviewed executables. Stage 5's trust-model decision remains
separate from Stage 4 packaging evidence.
