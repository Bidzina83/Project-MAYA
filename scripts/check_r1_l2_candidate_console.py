"""Run the existing loopback command rehearsal from Candidate 2's extraction."""
import json
from pathlib import Path
import sys


def main():
    build = Path(__file__).resolve().parents[1] / ".codex-build"
    stem = "r1-l2-live-candidate-2"
    checks = build / (stem + "-checks")
    package = checks / "extracted/Maya-R1-L2-Live-Candidate-2"
    assert Path(sys.executable).resolve() == package / "python/python.exe"
    sys.path[:0] = [str(package / "checks"), str(Path(__file__).resolve().parent)]
    import check_r1_l2_live_launcher as rehearsal

    case, phase = sys.argv[1:]
    assert case in {"run", "buffered-y"} and phase in {"turn", "restart-cleanup"}
    evidence = json.loads((checks / "verification.json").read_bytes())
    assert Path(rehearsal.entry.__file__).resolve() == package / "checks/r1_l2_entry.py"
    assert Path(rehearsal.launcher.__file__).resolve() == package / "checks/r1_l2_live_launcher.py"
    assert rehearsal.previous.sha(Path(rehearsal.entry.__file__)) == evidence["verified_source_sha256"]["r1_l2_entry.py"]
    rehearsal.PACKAGE = package
    rehearsal.DESCRIPTOR = build / stem / "binding.json"
    rehearsal.PIN = evidence["binding_sha256"]
    rehearsal.BASELINE = build / (stem + "-state")
    rehearsal.MEMORY = build / (stem + "-memory")
    rehearsal.FIXTURE = package / "checks/accept_maya_r1_offline.py"
    rehearsal.OUT = checks / ("console-verified-" + case)
    rehearsal.STATE = rehearsal.OUT / "campaign"
    rehearsal.main(case if phase == "turn" else phase)


if __name__ == "__main__":
    main()
