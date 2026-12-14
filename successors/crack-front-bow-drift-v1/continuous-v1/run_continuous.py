"""Certify the complete nonnegative drift envelope at the two endpoints."""

import argparse
from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from graph import solve_pivots
import run_drift as parent
from run_drift import claim, digest, encode, need, read

METHOD = ("README.md", "protocol.json", "run_continuous.py", "audit_continuous.py")
FREEZE = HERE / "freeze.json"
ATTEMPT = HERE / "results/first-attempt.json"
STUDY = HERE / "results/study.json"


def bind():
    plan = read(HERE / "protocol.json")
    registration, observations, _, metadata = parent.bind()
    pin = plan["parent_freeze_sha256"]
    marker = parent.admit(registration, metadata, pin)
    primary = parent.recorded_study(marker, plan["parent_study_sha256"])
    record = {"study": plan["study"], "before_first_continuous_drift_check": True,
              "files_sha256": {name: digest(HERE / name) for name in METHOD}}
    return plan, registration, observations, primary, record


def admit(plan, record, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == record, "pinned continuous method")
    return {"study": plan["study"], "freeze_sha256": pin, "status": "exclusive_first_capture"}


def calculate(plan, registration, observations, primary, pin):
    allowance = Q(observations["single_image_contrast_error_mm2_per_mm_bow"])
    box = Q(registration["absolute_bow_limit_mm"])
    output = {}
    for name, arm, _, intervals, _, coordinates in parent.strength.panels(observations, registration["cycle_scale"]):
        bounds = primary["specimens"][name][arm]["at_drift"]
        start, floor = Q(bounds["0"]["minimum"]), Q(bounds["independent"]["minimum"])
        crossover = (start - floor) / allowance
        need(crossover >= 0, "common bias support contained in independent")
        attained = solve_pivots(intervals, coordinates["rate"], allowance, box, drift=crossover)
        common_pivots = [i for i, (first, last) in enumerate(zip(bounds["0"]["pivots"], attained["pivots"], strict=True))
                         if Q(first["minimum"]) == start and last["minimum"] == floor]
        output.setdefault(name, {})[arm] = {
            "zero_drift_rate": start, "independent_bow_rate": floor, "crossover_drift": crossover,
            "crossover_proof": attained, "interpolating_pivot": next(iter(common_pivots), None),
        }
    return {"study": plan["study"], "freeze_sha256": pin, "specimens": output}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    plan, registration, observations, primary, record = bind()
    if args.action == "seal":
        need(not ATTEMPT.exists(), "version already attempted")
        claim(FREEZE, record)
        print(digest(FREEZE))
        return
    marker = admit(plan, record, args.freeze_sha256)
    if args.action == "capture":
        ATTEMPT.parent.mkdir()
        claim(ATTEMPT, marker)
        claim(STUDY, calculate(plan, registration, observations, primary, args.freeze_sha256))
    else:
        need(read(ATTEMPT) == marker and digest(STUDY) == args.study_sha256, "pinned continuous attempt and study")
        need(STUDY.read_bytes() == encode(calculate(plan, registration, observations, primary, args.freeze_sha256)),
             "byte-identical continuous replay")
    print(digest(STUDY))


if __name__ == "__main__":
    main()
