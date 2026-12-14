"""Reproduce the first strip study with the accepted coupon reader in audit."""

import argparse
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
FIRST = HERE.with_name("gfrp-strip-drive-v1")
ADAPTER = HERE.with_name("gfrp-coupon-transfer-v1.0.1")
METHOD = ("README.md", "protocol.json", "run_corrected.py", "tests/test_presentation.py")
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"

sys.path[:0] = [str(FIRST), str(ADAPTER)]
import run_drive as original
from run_drive import claim, digest, encode, need, read
from audit_drive import audit
from run_cleaned import PublisherText


def bind():
    plan = read(HERE / "protocol.json")
    failure = FIRST / "results/audit-failure.json"
    need(digest(ADAPTER / "run_cleaned.py") == plan["accepted_coupon_adapter_sha256"],
         "accepted coupon presentation adapter")
    need(digest(failure) == plan["failed_audit_sha256"]
         and read(failure)["status"] == "FAILED_INDEPENDENT_AUDIT", "bound first independent audit failure")
    *inputs, prior = original.bind()
    saved = original.recorded(original.admit(prior, plan["first_freeze_sha256"]), plan["first_study_sha256"])
    expected = {"study": plan["study"], "first_freeze_sha256": plan["first_freeze_sha256"],
                "first_study_sha256": plan["first_study_sha256"], "failed_audit_sha256": plan["failed_audit_sha256"],
                "accepted_coupon_adapter_sha256": plan["accepted_coupon_adapter_sha256"],
                "files_sha256": {file: digest(HERE / file) for file in METHOD}}
    return plan, inputs, saved, expected


def marker(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned audit correction")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def result(saved_marker, pin, exact):
    path = OUT / "study.json"
    need(read(OUT / "first-attempt.json") == saved_marker, "exclusive corrected capture")
    need(digest(path) == pin and path.read_bytes() == encode(exact), "externally pinned identical scientific output")
    return path


def corrected_audit(inputs, saved, first_pin):
    plan, bridge, source, *rest = inputs
    adapted = {name: PublisherText(path) for name, path in source["tapes"].items()}
    return audit(plan, bridge, source | {"tapes": adapted}, *rest, saved, first_pin)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    plan, inputs, first, expected = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh correction version")
        claim(FREEZE, expected)
        print(digest(FREEZE))
        return
    saved_marker = marker(expected, args.freeze_sha256)
    pins = {"study": plan["study"], "freeze_sha256": args.freeze_sha256}
    exact = first | pins
    first_pin = plan["first_freeze_sha256"]
    path = OUT / "study.json"
    if args.action == "audit":
        result(saved_marker, args.study_sha256, exact)
        report = corrected_audit(inputs, first, first_pin)
        print(encode(report | {"study_sha256": digest(path), "first_outcome_scientific_values_preserved": True,
                               "first_study_sha256": plan["first_study_sha256"]}).decode(), end="")
        return
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", saved_marker)
    replayed = original.compute(*inputs, first_pin)
    need(encode(replayed) == encode(first), "first capture reproduces exactly")
    if args.action == "capture":
        claim(path, exact)
    else:
        result(saved_marker, args.study_sha256, exact)
    print(digest(path))


if __name__ == "__main__":
    main()
