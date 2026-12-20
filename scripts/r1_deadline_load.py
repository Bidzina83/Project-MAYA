"""Test-only bounded read/hash/compress load, with ownership during startup too."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
import zlib


@contextmanager
def bounded_load(package, output, *, popen=subprocess.Popen, startup_seconds=10):
    workers = []
    primary = None
    reports = []
    env = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR", "PATH") if k in os.environ}
    try:
        for number in range(2):
            workers.append(popen([str(package / "python/python.exe"), "-I", "-B",
                str(Path(__file__).resolve()), "--package", str(package),
                "--output", str(output), "--worker", str(number)], env=env, cwd=output))
        deadline = time.monotonic() + startup_seconds
        while not all((output / f"load-{n}.ready").exists() for n in range(2)):
            if any(p.poll() is not None for p in workers):
                raise RuntimeError("load_exited_before_ready")
            if time.monotonic() >= deadline:
                raise TimeoutError("load_startup")
            time.sleep(.01)
        yield reports
    except BaseException as error:
        primary = error
        raise
    finally:
        failures = []
        for process in workers:
            try:
                if primary is not None and process.poll() is None:
                    process.kill()
                try:
                    process.wait(timeout=12)
                finally:
                    if process.poll() is None:
                        process.kill()
                        process.wait(timeout=3)
                if primary is None and process.returncode != 0:
                    raise RuntimeError("load_worker_failed")
            except BaseException as error:
                failures.append(error)
        if failures:
            if primary is None:
                raise RuntimeError("load_cleanup_failed") from failures[0]
            primary.add_note("load_cleanup_failed; inspect retained worker evidence")
        if primary is None:
            for number in range(2):
                reports.append(json.loads((output / f"load-{number}.json").read_bytes()))


def worker(package, output, number):
    raw = (package / "python/python313.zip").read_bytes()
    vocab = package / "r1-tokenizer/o200k_base.tiktoken"
    start, cpu, count = time.monotonic(), time.process_time(), 0
    (output / f"load-{number}.ready").touch(exist_ok=False)
    while time.monotonic() - start < 8:
        hashlib.sha256(vocab.read_bytes()).digest()
        zlib.compress(raw, 6)
        count += 1
    finish = time.monotonic()
    with (output / f"load-{number}.json").open("x", encoding="utf-8") as stream:
        json.dump({"iterations": count, "start_monotonic": start, "end_monotonic": finish,
            "wall_seconds": finish - start, "cpu_seconds": time.process_time() - cpu,
            "bytes_per_compress": len(raw), "writes_to_candidate": 0}, stream, indent=2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--worker", type=int, choices=(0, 1), required=True)
    args = parser.parse_args()
    worker(args.package, args.output, args.worker)
