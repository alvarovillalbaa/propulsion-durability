"""Freeze, capture and replay the ordered reversal amplitude study."""

import argparse
from fractions import Fraction as Q
from pathlib import Path
import sys

from strength import ZERO, branch_lines, envelope, reversal, witness


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
CURVATURE = HERE.parent / "crack-front-curvature-v1"
RECEIPT = "docs/results/2026/11-27/crack-front-curvature-verification.json"
FREEZE = HERE / "freeze.json"
ATTEMPT = HERE / "results/first-attempt.json"
STUDY = HERE / "results/study.json"
METHOD = ("README.md", "protocol.json", "strength.py", "run_strength.py",
          "audit_strength.py", "tests/test_strength.py")

sys.path.insert(0, str(CURVATURE))
import run as curvature
sys.path.pop(0)

from run import claim, digest, encode, need, read


def parent_data(plan):
    receipt_pin = plan["curvature_receipt_sha256"]
    curvature.check_files({RECEIPT: receipt_pin})
    receipt = read(OWNER / RECEIPT)
    need(receipt["status"] == "PASS", "curvature receipt status")
    curvature.check_files(receipt["files_sha256"])
    method = str(CURVATURE.relative_to(OWNER))
    freeze_pin = receipt["files_sha256"][f"{method}/freeze.json"]
    study_pin = receipt["files_sha256"][f"{method}/results/study.json"]
    parent = curvature.replay_input(read(CURVATURE / "protocol.json"), freeze_pin, study_pin)
    return parent, {RECEIPT: receipt_pin} | receipt["files_sha256"]


def freeze_record(plan, parent_pins):
    return {"study": plan["study"], "before_first_reversal_amplitude": True,
            "files_sha256": {path: digest(HERE / path) for path in METHOD},
            "parent_receipt_and_artifacts_sha256": parent_pins}


def panels(parent, cycle_scale):
    for name, arms in sorted(parent["specimens"].items()):
        for arm, source in sorted(arms.items()):
            rows = source["checkpoints"]
            cycles = [row["cycle"] for row in rows]
            need(len(cycles) == 8 and cycles == sorted(set(cycles)), "eight ordered cycle counts")
            intervals = [(Q(row["minimum"][0]), Q(row["maximum"][0])) for row in rows]
            zero_bow = Q(source["history_models"]["no_outer_then_center"]["selected"]["bow_mm"])
            yield name, arm, cycles, intervals, zero_bow, {
                "amount": [Q(i) for i in range(len(cycles))],
                "rate": [Q(cycle - cycles[0], cycle_scale) for cycle in cycles],
            }


def solve(plan, parent, freeze_pin):
    domain = tuple(map(Q, plan["bow_domain_mm"]))
    anchors = list(map(Q, plan["witness_bow_mm"]))
    allowance = Q(parent["single_image_contrast_error_mm2_per_mm_bow"])
    result = {}
    for name, arm, cycles, intervals, zero_bow, coordinates in panels(parent, plan["cycle_rate_scale"]):
        metrics = {}
        for metric, positions in coordinates.items():
            branches = branch_lines(intervals, positions, allowance)
            pieces = envelope(branches, domain)
            first_zero = next(piece["bow_mm"][0] for piece in pieces if piece["line"] == ZERO)
            need(first_zero == zero_bow, "exact curvature zero-crossing parity")
            records = {}
            for bow in anchors:
                row = witness(branches, intervals, positions, allowance, bow)
                need(row["minimum"] == reversal(row["contrast_history_mm2"], positions), "witness attainment")
                records[str(bow)] = row
            metrics[metric] = {"first_zero_bow_mm": first_zero, "pieces": pieces, "witnesses": records}
        result.setdefault(name, {})[arm] = {"cycles": cycles, "metrics": metrics}
    return {"study": plan["study"], "freeze_sha256": freeze_pin, "specimens": result,
            "single_image_contrast_error_mm2_per_mm_bow": allowance, "cycle_rate_scale": plan["cycle_rate_scale"]}


def attempt_record(plan, freeze_pin):
    return {"study": plan["study"], "freeze_sha256": freeze_pin, "status": "exclusive_first_capture"}


def frozen_inputs(freeze_pin):
    plan = read(HERE / "protocol.json")
    need(digest(FREEZE) == freeze_pin, "freeze pin")
    parent, parent_pins = parent_data(plan)
    need(read(FREEZE) == freeze_record(plan, parent_pins), "frozen method and parent")
    return plan, parent


def recorded_study(plan, freeze_pin, study_pin):
    need(ATTEMPT.read_bytes() == encode(attempt_record(plan, freeze_pin)), "first attempt")
    need(digest(STUDY) == study_pin, "study pin")
    return read(STUDY)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    if args.action == "seal":
        plan = read(HERE / "protocol.json")
        need(not ATTEMPT.exists() and not STUDY.exists(), "study version already claimed")
        _, parent_pins = parent_data(plan)
        claim(FREEZE, freeze_record(plan, parent_pins))
        print(digest(FREEZE))
        return
    plan, parent = frozen_inputs(args.freeze_sha256)
    if args.action == "capture":
        need(not STUDY.exists(), "study version already captured")
        ATTEMPT.parent.mkdir(exist_ok=True)
        claim(ATTEMPT, attempt_record(plan, args.freeze_sha256))
        claim(STUDY, solve(plan, parent, args.freeze_sha256))
        print(digest(STUDY))
    else:
        recorded_study(plan, args.freeze_sha256, args.study_sha256)
        need(STUDY.read_bytes() == encode(solve(plan, parent, args.freeze_sha256)), "byte-identical replay")
        print(args.study_sha256)


if __name__ == "__main__":
    main()
