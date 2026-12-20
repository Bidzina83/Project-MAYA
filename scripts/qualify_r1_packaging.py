"""Freeze packaging inputs and qualify the test-only cleanup change before build."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / ".codex-build/r1-tls3-packaging-source-20261212"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inputs():
    files = [*sorted((ROOT / "src").rglob("*.py")),
        *sorted((ROOT / "scripts").glob("*r1*.py")),
        *sorted((ROOT / "tests").glob("test_r1*.py")),
        *[ROOT / n for n in ("AGENTS.md", "PROJECT_MAYA.md", "setup.py", "setup.cfg", "pyproject.toml",
            "MAYA-PROPRIETARY-NOTICE.txt", "src/project_maya/r1_system_instruction.txt",
            "docs/product/project-maya-product-specification-v3.md", "scripts/package_maya_reset_stage4.py",
            "scripts/validate_project_maya_context.py", "tests/test_project_context_guard.py",
            "tests/test_pilot_packaging.py", "tests/test_pilot_model_gate.py")]]
    return {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(set(files))}


def verify():
    frozen = json.loads((OUTPUT / "freeze.json").read_bytes())
    if inputs() != frozen["inputs"]:
        raise ValueError("packaging_input_changed_after_qualification")
    result = json.loads((OUTPUT / "completed.json").read_bytes())
    if result != {"passed": True, "live_calls": 0, "build_performed": False}:
        raise ValueError("packaging_source_gate_not_passed")
    return frozen


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", action="store_true")
    args = parser.parse_args()
    if args.phase:
        from scripts.qualify_r1_owner_deadline import guard
        sys.addaudithook(guard)
        import pytest
        return pytest.main(["tests/test_r1_deadline_load.py", "tests/test_r1_offline_tls.py",
            "tests/test_r1_owner_deadline.py", "tests/test_project_context_guard.py",
            "tests/test_pilot_packaging.py", "-q", "-x", "-p", "no:cacheprovider",
            "--junitxml=" + str(OUTPUT / "tests.xml")])
    OUTPUT.mkdir(parents=True, exist_ok=False)
    (OUTPUT / "freeze.json").write_text(json.dumps({"inputs": inputs(), "python": sys.version,
        "python_sha256": sha(Path(sys.executable)), "live_enabled": False}, indent=2), encoding="utf-8")
    for name, command in (("context", [sys.executable, "-B", "scripts/validate_project_maya_context.py"]),
                          ("tests", [sys.executable, "-B", "-m", "scripts.qualify_r1_packaging", "--phase"])):
        with (OUTPUT / (name + ".stdout.txt")).open("xb") as stdout, (OUTPUT / (name + ".stderr.txt")).open("xb") as stderr:
            result = subprocess.run(command, cwd=ROOT, stdout=stdout, stderr=stderr, timeout=480)
        print(name, result.returncode, flush=True)
        if result.returncode:
            return result.returncode
    frozen = json.loads((OUTPUT / "freeze.json").read_bytes())
    assert inputs() == frozen["inputs"]
    (OUTPUT / "completed.json").write_text(json.dumps(
        {"passed": True, "live_calls": 0, "build_performed": False}), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
