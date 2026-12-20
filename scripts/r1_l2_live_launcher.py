"""Default-off L2 operator launcher. Offline rehearsal has no CLI switch."""
import argparse
from contextlib import ExitStack, contextmanager, nullcontext
import getpass
import importlib.metadata
import importlib.util
import json
import msvcrt
from pathlib import Path
import sqlite3
import stat
import sys
import warnings

import r1_l2_entry as entry
from r1_l2_packaged_launcher import read_binding, verify_binding, verify_campaign
from project_maya.secrets import SecretStoreError, WindowsDPAPISecretStore


@contextmanager
def own_campaign(state):
    reject_redirect(state / ".l2-owner")
    with (state / ".l2-owner").open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise entry.GateError(409, "l2_campaign_busy") from None
        try:
            yield
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


def fixture_from(package):
    child_path = package / "checks/accept_maya_r1_offline.py"
    spec = importlib.util.spec_from_file_location("l2_native_fixture", child_path)
    fixture = importlib.util.module_from_spec(spec)
    original_path = sys.path[:]
    try:
        spec.loader.exec_module(fixture)
    finally:
        sys.path[:] = original_path
    fixture.FORK = Path(importlib.metadata.distribution("hermes-agent").locate_file(""))
    return fixture


def delete_local_secret(secret):
    secret.delete(entry.trial.TRIAL_REF)
    if secret.contains(entry.trial.TRIAL_REF):
        raise entry.GateError(503, "l2_cleanup_incomplete")


def reject_redirect(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    if info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise entry.GateError(403, "l2_redirected_path")


def campaign_secret(state):
    ref = entry.trial.TRIAL_REF
    root = state / "secrets"
    parts = ref.name.split("/")
    path = root
    for part in (*parts[:-1], parts[-1] + ".secret"):
        reject_redirect(path)
        path /= part
    reject_redirect(path)
    if path.exists() and not path.is_file():
        raise entry.GateError(403, "l2_invalid_credential_path")
    return WindowsDPAPISecretStore(root)


def provision(secret, check_activation, initial):
    ref = entry.trial.TRIAL_REF
    if secret.contains(ref):
        raise entry.GateError(409, "trial_key_exists")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            value = getpass.getpass("Dedicated trial key: ")
        if not entry.trial._KEY.fullmatch(value):
            raise ValueError
    except (EOFError, OSError, ValueError, getpass.GetPassWarning, KeyboardInterrupt):
        raise entry.GateError(403, "trial_key_setup_failed") from None
    if check_activation() != initial:
        raise entry.GateError(403, "l2_activation_changed")
    try:
        secret.write(ref, value)
    except (OSError, SecretStoreError):
        raise entry.GateError(403, "trial_key_setup_failed") from None


def main(argv=None, *, package=None, rehearsal=None, profile=None, binding_verifier=verify_binding,
         cleanup_binding_reader=read_binding, check_launch=None, launch_binding_reader=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("verify", "provision", "run", "cleanup"))
    parser.add_argument("--binding", type=Path, required=True)
    parser.add_argument("--binding-sha256", required=True)
    parser.add_argument("--campaign", type=Path, required=True)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args(argv)
    state = args.campaign.resolve()
    package = package or Path(__file__).resolve().parents[1]
    case = profile[0] if profile else "L2"
    ownership = ExitStack()
    try:
        if rehearsal is not None and (args.live or args.action == "provision"):
            raise entry.GateError(403, "l2_live_disabled")
        if rehearsal is None and args.action in {"run", "provision"} and not args.live:
            raise entry.GateError(403, "l2_live_disabled")
        verify_args = (args.binding.resolve(), args.binding_sha256, state)
        if args.action == "cleanup":
            if rehearsal is None:
                cleanup_binding_reader(*verify_args, case=case)
            else:
                rehearsal.verify(*verify_args, package=package, allow_consumed=True, live_capable=False)
            with own_campaign(state):
                secret = campaign_secret(state) if rehearsal is None else rehearsal.secret
                delete_local_secret(secret)
            print("Local credential absent; provider revocation is separate.")
            return 0
        verify = binding_verifier if rehearsal is None else rehearsal.verify
        claimed = launch_binding_reader is not None and rehearsal is None and args.action == "run"
        if claimed:
            launch = launch_binding_reader(*verify_args, case=case)
            ownership.enter_context(own_campaign(state))
            check_launch(state, launch, consume=True)
        bound = verify(*verify_args, package=package, allow_consumed=False, live_capable=rehearsal is None,
                       **({"launch_claimed": True} if claimed else {}))
        approval = state / f"{case.lower()}-approval.json"
        if args.action == "verify":
            if approval.exists():
                raise entry.GateError(403, "l2_unexpected_activation")
            print(json.dumps({"binding_verified": True, "live_enabled": False}))
            return 0
        with (nullcontext() if claimed else own_campaign(state)):
            # A verifier that raced with a previous owner must check again under the lock.
            if (state / f"{case.lower()}-attempt.json").exists():
                raise entry.GateError(403, "l2_campaign_consumed")
            if check_launch is not None and not claimed:
                check_launch(state, bound, consume=args.action == "run")
            def check_activation():
                return entry.require_activation(state, bound, approval)
            if rehearsal is None:
                initial = check_activation()
                if not sys.stdin.isatty() or not sys.stdout.isatty():
                    raise entry.GateError(403, "l2_interactive_console_required")
            secret = campaign_secret(state) if rehearsal is None else rehearsal.secret
            if args.action == "provision":
                provision(secret, check_activation, initial)
                return 0
            report, persisted = entry.run(
                state, Path(bound["snapshot"]["path"]), bound, package, fixture_from(package), secret,
                verified=(bound["artifact"], bound["prior"]), live=rehearsal is None,
                connection=None if rehearsal is None else rehearsal.connection,
                rehearsal_authority=None if rehearsal is None else rehearsal.authority,
                trial_profile=profile,
                **({} if rehearsal is None else getattr(rehearsal, "review_options", {})),
            )
            accepted = {"completed", "operator_denied", "approval_expired"}
            result = report["result"]
            return 0 if persisted and result["reason"] == result["outcome"] and result["reason"] in accepted else 2
    except (entry.GateError, OSError, ValueError, sqlite3.Error, SecretStoreError) as error:
        reason = error.code if isinstance(error, entry.GateError) else type(error).__name__
        print("l2_refused:" + reason, file=sys.stderr)
        return 2
    finally:
        ownership.close()


if __name__ == "__main__":
    raise SystemExit(main())
