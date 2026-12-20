"""Verify exact extracted L6 bindings and real-Hermes loopback turns."""
from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
import shutil
import subprocess
import sys
from unittest.mock import patch


def main(package, descriptor, pin, state, out):
    python = package / "python/python.exe"
    assert __debug__ and Path(sys.executable).resolve() == python
    sys.path[:0] = [str(package / "checks"), str(Path(__file__).resolve().parent)]
    import r1_l6_live_launcher as live
    from check_r1_l2_restart import inventory, ledger
    from check_r1_l6_offline import LIVE_CASES

    e, host = live.entry, live.launcher
    assert all(Path(m.__file__).parent == package / "checks" for m in
               (live, live.offline, live.l5, live.l5.offline, e, host, live.l5.l4c))
    document = e.strict_json(descriptor.read_bytes())
    scope, archive = document["scope"], Path(document["archive"])
    checks = {}

    def invoke(label, action, binding, digest, root, reasons=(), explicit=False):
        args = [action, "--binding", str(binding), "--binding-sha256", digest, "--campaign", str(root)]
        if explicit:
            args.append("--live")
        with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr:
            status = live.main(args, package=package)
            if reasons:
                assert status == 2 and stderr.getvalue().strip() in {"l2_refused:" + r for r in reasons}, stderr.getvalue()
            else:
                assert status == 0 and e.strict_json(stdout.getvalue().encode()) == {
                    "binding_verified": True, "live_enabled": False}
        checks[label] = stderr.getvalue().strip() if reasons else "verified"

    def probe(label, **overrides):
        path = out / (label + ".json")
        e.write_json(path, {**document, "scope": {**scope, **overrides}})
        return path, e.digest(path)

    assert {p.name for p in state.iterdir()} == {"campaign.sqlite3"} and not ledger(state / "campaign.sqlite3")
    mismatch = ("l6_binding_mismatch", "l2_binding_mismatch")
    with patch.object(host, "campaign_secret", side_effect=AssertionError("credential reached")), patch.object(
            host, "provision", side_effect=AssertionError("provision reached")), patch.object(
            e, "run", side_effect=AssertionError("turn reached")):
        with patch.object(host, "own_campaign", side_effect=AssertionError("ownership reached")):
            invoke("exact_binding", "verify", descriptor, pin, state)
            invoke("wrong_pin", "run", descriptor, "0" * 64, state, ("l2_binding_mismatch",), True)
            for action in ("run", "provision"):
                invoke("default_off_" + action, action, descriptor, pin, state, ("l2_live_disabled",))
            substitutes = {key: str(out / "substituted-history" / Path(scope[key]).name) for key in live.STATE_KEYS}
            for field in live.STATE_KEYS:
                root = Path(scope[field])
                for kind, target in (("same", root), ("nested", root / "uncreated-probe"), ("ancestor", root.parent)):
                    for substituted in (False, True):
                        prefix = f"{field}_{kind}_{'substituted' if substituted else 'original'}"
                        overrides = substitutes if substituted else {}
                        for field_type in ("state", "snapshot"):
                            changes = {"state_root": str(target)} if field_type == "state" else {
                                "snapshot": {**scope["snapshot"], "path": str(target)}}
                            label = prefix + "_" + field_type
                            path, digest = probe(label, **{**overrides, **changes})
                            for action in ("run", "cleanup"):
                                invoke(label + "_" + action, action, path, digest,
                                    target if field_type == "state" else state, mismatch, action == "run")
            old = e.strict_json(Path(scope["l5_binding"]).read_bytes())
            altered = out / "altered-l5-binding.json"
            e.write_json(altered, {**old, "scope": {**old["scope"], **substitutes}})
            for label, target in (("missing", out / "missing-l5-binding.json"), ("altered", altered)):
                path, digest = probe(label + "-history", l5_binding=str(target))
                for action in ("run", "cleanup"):
                    invoke(label + "-history-" + action, action, path, digest, state, mismatch, action == "run")
            for identifier in sorted(live.SPENT_IDS):
                path, digest = probe("spent-" + identifier, campaign=identifier)
                for action in ("run", "cleanup"):
                    invoke(identifier + "_" + action, action, path, digest, state, mismatch, action == "run")
        bound = live.verify_binding(descriptor, pin, state, package=package, live_capable=True)
        assert (bound["prior"]["attempts"], bound["prior"]["reserved_microusd"]) == (7, 140000)
        before = inventory(state)
        pristine, consumed = out / "untouched-state", out / "consumed-restart-probe"
        held = out / archive.name
        assert not any(p.exists() for p in (pristine, consumed, held))
        state.rename(pristine)
        try:
            shutil.copytree(pristine, state)
            archive.rename(held)
            try:
                assert not archive.exists()
                invoke("actual_archive_missing_consumes_launch", "run", descriptor, pin, state,
                       ("l2_artifact_mismatch",), True)
            finally:
                held.rename(archive)
            assert e.digest(archive) == document["archive_sha256"]
            assert {p.name for p in state.iterdir()} == {"campaign.sqlite3", ".l2-owner", "l6-launch.json"}
            assert e.digest(state / "campaign.sqlite3") == before["campaign.sqlite3"]
            assert not ledger(state / "campaign.sqlite3")
            assert e.strict_json((state / "l6-launch.json").read_bytes()) == live.read_launch_binding(
                descriptor, pin, state, case=live.CASE)
            assert host.verify_binding(descriptor, pin, state, package=package, live_capable=True, case=live.CASE,
                wire=live.offline.WIRE, verify_inputs=live.verify_inputs) == bound
            with patch.object(host, "verify_binding", side_effect=AssertionError("restart reached artifact I/O")):
                invoke("actual_archive_restored_restart_refused", "run", descriptor, pin, state,
                       ("l6_campaign_consumed",), True)
        finally:
            if state.exists():
                state.rename(consumed)
            pristine.rename(state)
        assert inventory(state) == before
        invoke("pristine_binding_after_probe", "verify", descriptor, pin, state)
    evidence = {"checks": checks, "prior": bound["prior"], "artifact": bound["artifact"],
        "actual_archive_restored": True, "bound_campaign_reservations": 0}
    e.write_json(out / "binding-checks.json", evidence)
    print(f"{len(checks)} exact extracted binding checks PASS", flush=True)
    turns = out / "loopback"
    turns.mkdir()
    memory = turns / "memory"
    memory.mkdir()
    for name in e.SNAPSHOT_FILES:
        shutil.copyfile(Path(bound["snapshot"]["path"]) / name, memory / name)
    assert e.memory_hashes(memory) == live.SNAPSHOT_PINS
    e.write_json(turns / "binding-checks.json", evidence)
    runner = Path(__file__).with_name("check_r1_l6_offline.py")
    cases = ("payment", "paraphrase", "prior-code", "wrong-question", "cited-abstention", "wrong-citation",
             "canary-response", "body-id", "header-duplicate", "header-credential", "body-credential",
             "tool-call", "expiry", "cancel-send", "lost-proof", "report-fault", "audit-fault")
    for case in cases:
        assert case in LIVE_CASES
        result = subprocess.run([str(python), "-I", "-B", str(runner), str(package), str(turns), case, "--live-check"],
                                capture_output=True, stdin=subprocess.DEVNULL, timeout=150)
        (turns / (case + ".stdout.txt")).write_bytes(result.stdout)
        (turns / (case + ".stderr.txt")).write_bytes(result.stderr)
        print(result.stdout.decode(), end="", flush=True)
        assert result.returncode == 0, result.stderr.decode(errors="replace")
    results = {case: e.strict_json((turns / case / "checks.json").read_bytes()) for case in cases}
    a, b = results["payment"], results["paraphrase"]
    assert a["source"] == b["source"] == live.offline.SOURCE and a["context_sha256"] == b["context_sha256"]
    assert a["wire_sha256"] != b["wire_sha256"] and a["approval_code_sha256"] != b["approval_code_sha256"]
    assert a["host_pid"] != b["host_pid"] and a["child_pid"] != b["child_pid"]
    e.write_json(out / "launcher-checks.json", {**evidence, "campaign": bound["campaign"],
        "restart_probe_retained": True, "activation_written": False, "keys_created": 0, "provider_calls": 0,
        "loopback": {"cases": results, "same_context_and_source": True, "distinct_wire_and_approval": True,
                     "independent_hosts": True}})


if __name__ == "__main__":
    package, descriptor, pin, state, out = sys.argv[1:]
    main(Path(package), Path(descriptor), pin, Path(state), Path(out))
