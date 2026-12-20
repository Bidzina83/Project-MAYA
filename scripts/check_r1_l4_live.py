"""Bounded source qualification of the L4 launcher; no provider access."""
from contextlib import redirect_stderr
import io
from itertools import product
from pathlib import Path
import shutil
import sys
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

import check_r1_l4_offline as probe
import r1_l4_live_launcher as launcher


def check_wording(l4):
    e = l4.entry
    source = probe.SOURCE
    stems = ("The document does not specify a cancellation fee",
             "The cancellation fee is not specified in the document",
             "Acme PO1042 does not specify a cancellation fee",
             "The cancellation fee is not specified in Acme PO1042")
    citation = f" [{source}]"

    def validates(text, sources, abstained, accepted):
        gate = object.__new__(l4.AbstentionGate)
        gate._credential = None
        gate.memory = SimpleNamespace(records=[{"id": source}])
        gate.answer_text, gate.usage, gate.source_ids = None, None, []
        answer = e.encoded({"answer": text, "source_ids": sources, "abstained": abstained}).decode()
        body = e.encoded({"model": e.PROVIDER_MODEL, "id": "chatcmpl-l4-fixture",
            "usage": {"prompt_tokens": 320, "completion_tokens": 115, "total_tokens": 435},
            "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": answer}}]})
        try:
            gate.validate_response(body)
        except e.GateError as error:
            assert not accepted and error.code == "response_invalid"
            assert gate.answer_text is None and gate.usage is None and not gate.source_ids
        else:
            assert accepted and gate.answer_text == answer and gate.source_ids == [source]

    positives = [stem + period + suffix for stem, period, suffix in product(stems, ("", "."), ("", citation))]
    for text in positives:
        validates(text, [source], True, True)
    validates(" \t\r\n\f\v" + positives[-1] + "\v\n", [source], True, True)
    stem = stems[0]
    negatives = {
        "period-after-citation": (stem + citation + ".", [source], True),
        "duplicate-inline": (stem + citation * 2, [source], True),
        "wrong-inline": (stem + f" [{probe.BEACON}]", [source], True),
        "tab-separator": (stem + "\t" + citation[1:], [source], True),
        "double-space": (stem + " " + citation, [source], True),
        "trailing-text": (stem + citation + " extra", [source], True),
        "fee-after-valid-prefix": (stem + ". The fee is $25.", [source], True),
        "zero-fee": ("The fee is $0.", [source], True),
        "waiver": ("The fee is waived.", [source], True),
        "payment-term": ("Cancellation is free within 30 days of invoice.", [source], True),
        "no-fee": ("No cancellation fee applies.", [source], True),
        "false-flag": (stem, [source], False),
        "non-boolean-flag": (stem, [source], "true"),
        "missing-structured": (stem + citation, [], True),
        "wrong-structured": (stem, [probe.BEACON], True),
        "non-ascii-whitespace": ("\u00a0" + stem, [source], True),
    }
    for text, sources, abstained in negatives.values():
        validates(text, sources, abstained, False)
    return {"accepted_combinations": positives, "outer_ascii_whitespace_accepted": True,
            "rejected": list(negatives)}


def check_boundaries(l4, out, retired, prior, artifact, l1):
    e, evidence = l4.entry, probe.evidence
    wordings = check_wording(l4)
    scratch = out / "debit-probes"
    package, campaign, copy, snapshot = (scratch / name for name in ("metadata", "state", "l3-copy", "memory"))
    for p in (package, campaign, copy, snapshot):
        p.mkdir(parents=True)
    for name in l4.L3_EVIDENCE:
        path = copy / name
        path.parent.mkdir(exist_ok=True)
        shutil.copyfile(retired / name, path)
    for name in e.SNAPSHOT_FILES:
        shutil.copyfile(probe.SNAPSHOT / name, snapshot / name)
    fresh = e.trial.TrialCampaign.initialize(campaign / "campaign.sqlite3")
    archive = scratch / "not-built.zip"
    l3_binding = evidence.read(probe.BASE / probe.STEM / "binding.json")
    scope = {"case": "L4", "campaign": fresh.campaign_id, "state_root": str(campaign), "prior": prior,
             "archive": str(archive), "l1_state": l3_binding["scope"]["l1_state"],
             "l2_state": l3_binding["scope"]["l2_state"], "l3_state": str(copy),
             "snapshot": {"path": str(snapshot), "files": e.memory_hashes(snapshot)}}
    manifest = package / "manifest.json"
    evidence.write(manifest, {"live_enabled": False, "key_provisioning_enabled": False,
                              "l4_live_capable": True, "l4_authorization": scope})
    binding = scratch / "binding.json"
    evidence.write(binding, {"schema": "maya.r1.l4.package-binding.v1", "scope": scope,
                              "archive": str(archive), "archive_sha256": artifact["archive_sha256"],
                              "manifest_sha256": e.digest(manifest)})
    flags = ["--binding", str(binding), "--binding-sha256", e.digest(binding), "--campaign", str(campaign)]

    def refuse(actions, reason, *, live):
        for action in actions:
            with io.StringIO() as err, redirect_stderr(err):
                assert l4.main([action, *flags, *(["--live"] if live else [])], package=package) == 2
                assert err.getvalue().strip() == "l2_refused:" + reason

    blocked = ("run", "provision")
    results = {}
    # Stub only the unbuilt archive readback. Real L2 and L3 debit checks still run.
    with patch.object(e, "verified_inputs", return_value=(artifact, l1)), patch.object(
            l4.launcher, "own_campaign", side_effect=AssertionError("refusal reached campaign lock")):
        assert l4.main(["verify", *flags], package=package) == 0
        refuse(blocked, "l2_live_disabled", live=False)
        results["matching_pinned_copy"] = "accepted"
        for name in l4.L3_EVIDENCE:
            path = copy / name
            raw = path.read_bytes()
            path.unlink()
            refuse(blocked, "l4_prior_debit_mismatch", live=True)
            path.write_bytes(raw + b"\n")
            refuse(blocked, "l4_prior_debit_mismatch", live=True)
            path.write_bytes(raw)
            results[name] = "missing and wrong hash refused"
        for name in ("l3-approval.json", *("campaign.sqlite3" + s for s in e.SQLITE_SIDECARS)):
            path = copy / name
            path.touch(exist_ok=False)
            refuse(blocked, "l4_prior_debit_mismatch", live=True)
            path.unlink()
            results[name] = "refused before campaign lock"
        assert l4.main(["verify", *flags], package=package) == 0
    assert {p.name for p in campaign.iterdir()} == {"campaign.sqlite3"} and not evidence.ledger(fresh.path)
    evidence.write(out / "boundaries.json", {"wording": wordings, "retired_l3_debit": results})
    print("16 approved wording combinations and L3 debit boundary checks PASS", flush=True)


def main():
    console_only = sys.argv[1:] == ["console"]
    assert not sys.argv[1:] or console_only
    probe.OUT = probe.BASE / ("r1-l4-live-source-console" if console_only else "r1-l4-live-source-checks")
    probe.main(live_launcher=launcher, console_only=console_only)


if __name__ == "__main__":
    main()
