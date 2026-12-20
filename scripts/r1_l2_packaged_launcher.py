"""Verify a host-bound L2 capsule without exposing a live execution path."""
import argparse
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import sys

import r1_l2_entry as entry


PACKAGE = Path(__file__).resolve().parents[1]


def read_binding(descriptor_path, descriptor_sha, state, *, case="L2"):
    """Verify the case and canonical state path without reopening run inputs."""
    try:
        raw = descriptor_path.read_bytes()
        if sha256(raw).hexdigest() != descriptor_sha:
            raise ValueError
        descriptor = entry.strict_json(raw)
        scope = descriptor["scope"]
        campaign = scope["campaign"]
        if (descriptor["schema"] != f"maya.r1.{case.lower()}.package-binding.v1"
                or scope["case"] != case or str(state) != scope["state_root"]
                or not isinstance(campaign, str) or len(campaign) != 32
                or any(c not in "0123456789abcdef" for c in campaign)
                or campaign in {entry.L1_CAMPAIGN, scope["prior"]["campaign"]}):
            raise ValueError
        return descriptor
    except (ValueError, TypeError, KeyError, OSError):
        raise entry.GateError(403, "l2_binding_mismatch") from None


def verify_binding(descriptor_path, descriptor_sha, state, *, package=PACKAGE,
                   allow_consumed=False, live_capable=False, case="L2", wire=entry.WIRE,
                   verify_inputs=entry.verified_inputs):
    """Read the independently pinned descriptor, never authority from activation."""
    descriptor = read_binding(descriptor_path, descriptor_sha, state, case=case)
    try:
        manifest = entry.strict_json((package / "manifest.json").read_bytes())
        scope = manifest[f"{case.lower()}_authorization"]
        if (manifest["live_enabled"] is not False or manifest["key_provisioning_enabled"] is not False
                or "l1_authorization" in manifest or scope != descriptor["scope"]
                or (case == "L3" and "l2_authorization" in manifest)
                or (live_capable and manifest.get(f"{case.lower()}_live_capable") is not True)):
            raise ValueError
        archive = Path(descriptor["archive"])
        if str(archive.resolve()) != scope["archive"]:
            raise ValueError
    except (ValueError, TypeError, KeyError, OSError):
        raise entry.GateError(403, "l2_binding_mismatch") from None
    artifact, prior = verify_inputs(package, archive, descriptor["archive_sha256"],
        descriptor["manifest_sha256"], Path(scope["l1_state"]))
    if prior != scope["prior"]:
        raise entry.GateError(403, "l2_prior_debit_mismatch")
    snapshot = scope["snapshot"]
    memory = Path(snapshot["path"])
    if (str(memory.resolve()) != snapshot["path"] or not entry.separate_snapshot(state, memory)
            or entry.memory_hashes(memory) != snapshot["files"]):
        raise entry.GateError(403, "l2_snapshot_mismatch")
    bound = entry.binding(state, scope["campaign"], artifact, snapshot, prior, case=case, wire=wire)
    verify_campaign(state, scope["campaign"], allow_consumed=allow_consumed, case=case)
    return bound


def verify_campaign(state, campaign, *, allow_consumed=False, case="L2"):
    if not allow_consumed and (state / f"{case.lower()}-attempt.json").exists():
        raise entry.GateError(403, "l2_campaign_consumed")
    ledger = state / "campaign.sqlite3"
    try:
        if any(Path(str(ledger) + suffix).exists() for suffix in entry.SQLITE_SIDECARS):
            raise ValueError
        with closing(sqlite3.connect(ledger.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
            if (db.execute("SELECT id, manifest FROM campaign").fetchall() !=
                    [(campaign, entry.encoded(dict(entry.trial.TrialCampaign.manifest)))]
                    or (not allow_consumed and db.execute("SELECT 1 FROM reservations LIMIT 1").fetchone())):
                raise ValueError
    except (ValueError, sqlite3.Error):
        raise entry.GateError(403, "l2_ledger_mismatch") from None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("verify", "run", "provision"))
    parser.add_argument("--binding", type=Path, required=True)
    parser.add_argument("--binding-sha256", required=True)
    parser.add_argument("--campaign", type=Path, required=True)
    args = parser.parse_args()
    try:
        state = args.campaign.resolve()
        bound = verify_binding(args.binding.resolve(), args.binding_sha256, state)
        approval = state / "l2-approval.json"
        if args.action != "verify":
            entry.require_activation(state, bound, approval)
            raise entry.GateError(403, "l2_live_disabled")
        if approval.exists():
            raise entry.GateError(403, "l2_unexpected_activation")
        print(json.dumps({"binding_verified": True, "live_enabled": False, "bound": bound}))
        return 0
    except entry.GateError as error:
        print("l2_refused:" + error.code, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
