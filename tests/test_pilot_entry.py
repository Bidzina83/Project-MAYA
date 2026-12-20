import io
import json
import platform
import sys
import sysconfig
import threading

import pytest

from project_maya.pilot_entry import (
    ConsoleReview, PIN, PROFILE, clean_child_env, load_profile, main, publish_report,
    verify_interpreter, write_json,
)
from project_maya.pilot_business_memory import seed_fixture
from project_maya.pilot_model_gate import DurablePilotAudit, ReviewRequest


@pytest.mark.parametrize("text,allowed", [("y\n", True), ("Y\r\n", True), ("n\n", False),
    ("yes\n", False), ("\n", False), ("", False), ("y n\n", False)])
def test_console_explicit_choice_and_complete_payload(text, allowed):
    output = io.StringIO()
    request = ReviewRequest("actor", "session", "turn", "synthetic:local-fixture", "model",
                            b'{"messages":[{"content":"synthetic document"}]}', "digest")
    assert ConsoleReview(io.StringIO(text), output)(request) is allowed
    assert "synthetic document" in output.getvalue()
    assert "synthetic:local-fixture" in output.getvalue()
    assert "Type y" in output.getvalue()


def test_console_timeout_does_not_block_shutdown():
    release = threading.Event()
    class Blocked:
        def readline(self):
            release.wait(2)
            return "y\n"
    try:
        assert ConsoleReview(Blocked(), io.StringIO(), seconds=0.01)(
            ReviewRequest("a", "s", "t", "fixture", "m", b"{}", "h")) is False
    finally:
        release.set()


@pytest.fixture
def profile(tmp_path):
    audit = DurablePilotAudit(tmp_path / "import.jsonl")
    try:
        records = seed_fixture(tmp_path / "business.sqlite3", tmp_path / "documents", audit)
    finally:
        audit.close()
    write_json(tmp_path / "profile.json", {"schema": PROFILE, "hermes_commit": PIN, "records": records})
    return tmp_path


def test_reopen_persistent_profile_without_import(profile):
    before = (profile / "import.jsonl").read_bytes()
    for _ in range(2):
        store, records = load_profile(profile)
        try:
            assert len(store.documents()) == len(records) == 2
        finally:
            store.close()
    assert (profile / "import.jsonl").read_bytes() == before


@pytest.mark.parametrize("fault", ["schema", "commit", "source", "database"])
def test_profile_refuses_incompatible_or_changed_state(profile, fault):
    if fault in {"schema", "commit"}:
        path = profile / "profile.json"
        value = json.loads(path.read_text())
        value["schema" if fault == "schema" else "hermes_commit"] = "other"
        path.write_text(json.dumps(value))
    elif fault == "source":
        (profile / "documents/acme-po-1042.txt").write_text("changed")
    else:
        (profile / "business.sqlite3").unlink()
    with pytest.raises(Exception):
        load_profile(profile)


def test_child_does_not_inherit_credentials_or_custom_home(monkeypatch, tmp_path):
    monkeypatch.setenv("OPENAI_API_KEY", "private")
    monkeypatch.setenv("PYTHONPATH", "private")
    monkeypatch.setenv("HTTP_PROXY", "private")
    monkeypatch.setenv("HERMES_HOME", "private")
    env = clean_child_env(tmp_path)
    assert not {"OPENAI_API_KEY", "PYTHONPATH", "HTTP_PROXY"} & env.keys()
    assert env["HERMES_HOME"] == str(tmp_path)


def test_report_never_overwrites_previous_evidence(tmp_path):
    path = tmp_path / "report.json"
    write_json(path, {"first": True})
    with pytest.raises(FileExistsError):
        write_json(path, {})
    assert json.loads(path.read_text()) == {"first": True}


def test_explicit_opt_in_required():
    with pytest.raises(SystemExit) as error:
        main([])
    assert error.value.code == 2


def test_runtime_rejection_creates_no_profile(monkeypatch, tmp_path):
    def reject():
        raise ValueError("unsupported_runtime")
    monkeypatch.setattr("project_maya.pilot_entry.verify_runtime", reject)
    root = tmp_path / "not-created"
    assert main(["--synthetic-pilot", "--data-dir", str(root), "--initialize"]) == 2
    assert not root.exists()


def test_interpreter_check_without_processor_environment(monkeypatch):
    monkeypatch.delenv("PROCESSOR_ARCHITECTURE", raising=False)
    monkeypatch.delenv("PROCESSOR_ARCHITEW6432", raising=False)
    if (sys.version_info[:3] == (3, 13, 14) and platform.system() == "Windows"
            and sysconfig.get_platform() == "win-amd64"):
        verify_interpreter()
    else:
        with pytest.raises(ValueError, match="unsupported_python_profile"):
            verify_interpreter()


def test_existing_profile_lock_is_not_removed(monkeypatch, tmp_path):
    monkeypatch.setattr("project_maya.pilot_entry.verify_runtime", lambda: {})
    lock = tmp_path / ".pilot-running"
    lock.write_text("other instance")
    assert main(["--synthetic-pilot", "--data-dir", str(tmp_path)]) == 2
    assert lock.read_text() == "other instance"


def test_startup_failure_releases_only_own_lock(monkeypatch, tmp_path):
    monkeypatch.setattr("project_maya.pilot_entry.verify_runtime", lambda: {})
    assert main(["--synthetic-pilot", "--data-dir", str(tmp_path)]) == 2
    assert not (tmp_path / ".pilot-running").exists()


def test_initialization_never_overwrites_existing_directory(monkeypatch, tmp_path):
    monkeypatch.setattr("project_maya.pilot_entry.verify_runtime", lambda: {})
    marker = tmp_path / "keep.txt"
    marker.write_text("keep")
    assert main(["--synthetic-pilot", "--data-dir", str(tmp_path), "--initialize"]) == 2
    assert list(tmp_path.iterdir()) == [marker]


def report_fixture(tmp_path, reason="completed", dispatches=1, delivered=True):
    return {"schema": PROFILE, "report_path": str(tmp_path / "report.json"),
        "result": {"outcome": reason, "reason": reason, "dispatches": dispatches,
                   "delivery_committed": delivered, "audit_unresolved": False,
                   "answer": "must not be published on report failure"},
        "native": {"private_diagnostic": "must not be copied"},
        "receipts": [{}] * dispatches, "receipts_joined": True,
        "child_exit": 0, "child_stop": "natural", "listeners_closed": True, "ports": [10001, 10002]}


@pytest.mark.parametrize("reason,dispatches,delivered", [
    ("completed", 1, True), ("operator_denied", 0, False), ("upstream_uncertain", 1, False)])
def test_report_failure_preserves_known_effects_without_answer(
        tmp_path, monkeypatch, capsys, reason, dispatches, delivered):
    def fail(path, value):
        raise OSError("private exception details must not be copied")
    monkeypatch.setattr("project_maya.pilot_entry.write_json", fail)
    report = report_fixture(tmp_path, reason, dispatches, delivered)
    assert publish_report(report) is False
    raw = capsys.readouterr().out
    visible = json.loads(raw)
    assert visible["outcome"] == "report_write_failed" and visible["report_persisted"] is False
    assert visible["turn_reason"] == visible["turn_outcome"] == reason
    assert visible["dispatches"] == visible["receiver_receipts"] == dispatches
    assert visible["delivery_committed"] is delivered
    assert visible["answer"] is None and visible["audit_unresolved"] is False
    assert visible["receipts_joined"] and visible["listeners_closed"]
    assert visible["ports"] == report["ports"]
    assert visible["child_exit"] == 0 and visible["child_stop"] == "natural"
    assert visible["run_path"] == str(tmp_path)
    assert visible["audit_path"] == str(tmp_path / "audit.jsonl")
    assert visible["report_path"] == report["report_path"]
    assert visible["error_type"] == "OSError" and "must not" not in raw
    assert not (tmp_path / "report.json").exists()


@pytest.mark.parametrize("attempts,delivered", [(0, False), (1, False), (1, True)])
def test_live_report_failure_retains_http_attempts(tmp_path, monkeypatch, capsys, attempts, delivered):
    report = report_fixture(tmp_path, reason="completed" if delivered else "upstream_uncertain",
                            delivered=delivered)
    report.update(schema="maya.r1.l1.report.v1", rehearsal=False, http_attempts=attempts,
                  receipts=[], receipts_joined=False)
    def fail(fd):
        raise OSError("synthetic report flush failure")
    monkeypatch.setattr("project_maya.pilot_entry.os.fsync", fail)
    assert not publish_report(report)
    visible = json.loads(capsys.readouterr().out)
    assert visible["dispatches"] == 1 and visible["http_attempts"] == attempts
    assert visible["receiver_receipts"] == 0 and visible["delivery_committed"] is delivered
    assert visible["answer"] is None and not visible["report_persisted"]


def test_report_fsync_failure_does_not_claim_existing_bytes_are_durable(tmp_path, monkeypatch, capsys):
    def fail(fd):
        raise OSError("synthetic fsync failure")
    monkeypatch.setattr("project_maya.pilot_entry.os.fsync", fail)
    report = report_fixture(tmp_path)
    assert publish_report(report) is False
    visible = json.loads(capsys.readouterr().out)
    assert json.loads((tmp_path / "report.json").read_text()) == report
    assert visible["report_persisted"] is False and visible["delivery_committed"] is True
    assert visible["dispatches"] == 1 and visible["answer"] is None


def test_report_success_preserves_the_joined_report(tmp_path, capsys):
    report = report_fixture(tmp_path)
    assert publish_report(report) is True
    assert json.loads(capsys.readouterr().out) == report
    assert json.loads((tmp_path / "report.json").read_text()) == report
