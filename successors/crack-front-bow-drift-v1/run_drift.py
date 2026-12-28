"""Freeze and replay the paired GFRP bow-drift sensitivity."""

import argparse
from fractions import Fraction as Q
from pathlib import Path
import sys

from graph import solve_pivots

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
STRENGTH = HERE.parent / "crack-front-reversal-strength-v1"
RECEIPT = "docs/results/2026/11-27/crack-front-reversal-strength-verification.json"
METHOD = ("README.md", "protocol.json", "graph.py", "run_drift.py",
          "audit_drift.py", "tests/test_drift.py")
FREEZE = HERE / "freeze.json"
ATTEMPT = HERE / "results/first-attempt.json"
STUDY = HERE / "results/study.json"

sys.path.insert(0, str(STRENGTH))
import run_strength as strength
sys.path.pop(0)

from run import check_files, claim, digest, encode, need, read


def bind():
    plan = read(HERE / "protocol.json")
    pins = {RECEIPT: plan["strength_receipt_sha256"]}
    check_files(pins)
    receipt = read(OWNER / RECEIPT)
    need(receipt["status"] == "PASS", "parent receipt status")
    pins.update(receipt["files_sha256"])
    check_files(pins)
    path = STRENGTH.relative_to(OWNER)
    pin = pins[str(path / "freeze.json")]
    parent_plan, curvature = strength.frozen_inputs(pin)
    previous = strength.recorded_study(parent_plan, pin, pins[str(path / "results/study.json")])
    freeze = {"study": plan["study"], "before_first_bow_drift_comparison": True,
              "files_sha256": {name: digest(HERE / name) for name in METHOD},
              "parent_receipt_and_artifacts_sha256": pins}
    return plan, curvature, previous, freeze


def calculate(plan, curvature, previous, pin):
    allowance = Q(curvature["single_image_contrast_error_mm2_per_mm_bow"])
    absolute_bow = Q(plan["absolute_bow_limit_mm"])
    result = {}
    for name, arm, cycles, intervals, _, coordinates in strength.panels(curvature, plan["cycle_scale"]):
        positions = coordinates["rate"]
        at_drift = {
            limit: solve_pivots(intervals, positions, allowance, absolute_bow,
                                drift=None if limit == "independent" else Q(limit))
            for limit in plan["maximum_drift_mm_per_cycle_scale"]
        }
        inverses = {
            target: solve_pivots(intervals, positions, allowance, absolute_bow, rate=Q(target))
            for target in plan["inverse_rate_limit_mm2_per_cycle_scale"]
        }
        old = previous["specimens"][name][arm]["metrics"]["rate"]["witnesses"][str(absolute_bow)]
        need(at_drift["independent"]["minimum"] == Q(old["minimum"]), "independent bow parent parity")
        result.setdefault(name, {})[arm] = {"cycles": cycles, "at_drift": at_drift, "inverse": inverses}
    return {"study": plan["study"], "freeze_sha256": pin, "specimens": result,
            "cycle_scale": plan["cycle_scale"],
            "single_image_contrast_error_mm2_per_mm_bow": allowance}


def admit(plan, record, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == record, "pinned drift method")
    return {"study": plan["study"], "freeze_sha256": pin, "status": "exclusive_first_capture"}


def recorded_study(marker, study_pin):
    need(read(ATTEMPT) == marker, "original attempt marker")
    need(digest(STUDY) == study_pin, "pinned drift study")
    return read(STUDY)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    plan, curvature, previous, record = bind()
    if args.action == "seal":
        need(not ATTEMPT.exists() and not STUDY.exists(), "version already attempted")
        claim(FREEZE, record)
        print(digest(FREEZE))
        return
    marker = admit(plan, record, args.freeze_sha256)
    if args.action == "capture":
        ATTEMPT.parent.mkdir()
        claim(ATTEMPT, marker)
        claim(STUDY, calculate(plan, curvature, previous, args.freeze_sha256))
    else:
        recorded_study(marker, args.study_sha256)
        current = calculate(plan, curvature, previous, args.freeze_sha256)
        need(encode(current) == STUDY.read_bytes(), "byte-identical bow drift replay")
    print(digest(STUDY))


if __name__ == "__main__":
    main()
