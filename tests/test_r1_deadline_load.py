import subprocess

import pytest

from scripts.r1_deadline_load import bounded_load


class Child:
    def __init__(self, wait_failure=False):
        self.returncode = None
        self.killed = self.joined = False
        self.wait_failure = wait_failure

    def poll(self):
        return self.returncode

    def kill(self):
        self.killed = True
        self.returncode = -9

    def wait(self, timeout):
        self.joined = True
        if self.wait_failure:
            raise subprocess.TimeoutExpired("fake", timeout)
        return self.returncode


def test_second_spawn_failure_stops_and_joins_first(tmp_path):
    first = Child()
    def spawn(*args, **kwargs):
        if not getattr(spawn, "called", False):
            spawn.called = True
            return first
        raise OSError("second_spawn")
    with pytest.raises(OSError, match="second_spawn"):
        with bounded_load(tmp_path, tmp_path, popen=spawn):
            pytest.fail("startup failed")
    assert first.killed and first.joined


def test_readiness_timeout_joins_every_started_worker(tmp_path):
    children = [Child(), Child()]
    pending = iter(children)
    with pytest.raises(TimeoutError, match="load_startup"):
        with bounded_load(tmp_path, tmp_path, popen=lambda *a, **k: next(pending), startup_seconds=0):
            pytest.fail("not ready")
    assert all(p.killed and p.joined for p in children)


def test_cleanup_failure_does_not_mask_startup_or_skip_other_child(tmp_path):
    children = [Child(wait_failure=True), Child()]
    pending = iter(children)
    with pytest.raises(TimeoutError, match="load_startup") as caught:
        with bounded_load(tmp_path, tmp_path, popen=lambda *a, **k: next(pending), startup_seconds=0):
            pytest.fail("not ready")
    assert all(p.killed and p.joined for p in children)
    assert "load_cleanup_failed" in caught.value.__notes__[0]
