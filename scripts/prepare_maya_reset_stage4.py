"""Inventory pilot package inputs without assembling or activating a release."""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
FORK = ROOT.parent / "hermes-agent"
PIN = "b13e2fd6948a59eeb59fe618914147d97a2ee90a"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    if not output.is_relative_to(ROOT):
        raise ValueError("Output must be within the workspace")
    if subprocess.check_output(["git", "-C", str(FORK), "rev-parse", "HEAD"], text=True).strip() != PIN:
        raise RuntimeError("Hermes pin changed")
    if subprocess.check_output(["git", "-C", str(FORK), "status", "--porcelain"]):
        raise RuntimeError("Hermes worktree changed")
    baseline = ROOT / ".codex-build/reset-stage1-20261211-corrected/freeze.json"
    frozen = json.loads(baseline.read_text())
    installed = sorted((d.metadata["Name"], d.version) for d in importlib.metadata.distributions())
    if [list(x) for x in installed] != frozen["installed"]:
        raise RuntimeError("Dependency inventory changed")
    for name, expected in frozen["source"].items():
        if sha(FORK / name) != expected:
            raise RuntimeError("Hermes source hash mismatch")
    maya = sorted(p for p in (ROOT / "src/project_maya").rglob("*") if p.is_file()
                  and "__pycache__" not in p.parts and p.suffix in {".py", ".md", ".yaml", ".json"})
    build = [ROOT / name for name in ("setup.py", "setup.cfg", "pyproject.toml")]
    evidence = [ROOT / ".codex-build" / folder / name
                for folder in ("reset-stage2-20261211-review-fixes", "reset-stage3-20261211")
                for name in ("freeze.json", "results.json")]
    manifest = {
        "schema": "maya.reset.stage4.preparation.v1", "status": "inputs_recorded_not_assembled",
        "hermes_commit": PIN, "python": sys.version, "python_executable_sha256": sha(Path(sys.executable)),
        "source_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
        "source_worktree": subprocess.check_output(["git", "-c", "core.fsmonitor=false", "status", "--porcelain"], text=True).splitlines(),
        "maya_inputs": {str(p.relative_to(ROOT)).replace("\\", "/"): sha(p) for p in maya + build},
        "runtime_build_inputs": {name: sha(FORK / name) for name in ("pyproject.toml", "uv.lock", "LICENSE")},
        "installed_dependency_inventory": installed,
        "retained_evidence": {str(p.relative_to(ROOT)).replace("\\", "/"): sha(p) for p in evidence},
        "source_license_files": [p.name for p in ROOT.glob("LICENSE*") if p.is_file()],
        "remaining_preconditions": [
            "ordinary installed pilot entry point with actual local operator review",
            "build and inspect Maya and pinned Hermes wheels; no fallback/stub wheel",
            "exact transitive Windows wheelhouse with hashes and license notices",
            "verified redistributable CPython 3.13.14 x64 runtime",
            "offline extracted-package workflow and inspection/doctor tests",
        ],
        "assembly_executed": False, "clean_windows_qualified": False,
        "production_qualified": False,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2)
    print("Preparation inventory written:", output)
    print("Manifest SHA256:", sha(output))


if __name__ == "__main__":
    main()
