"""Freeze and replay the inverse registration sensitivity."""

import argparse
from fractions import Fraction as Q
from itertools import pairwise
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SPAN = HERE.with_name("crack-front-shift-span-v1")
sys.path.insert(0, str(SPAN))
import run_span as parent
from run_span import CURVATURE, OWNER, claim, digest, encode, need, read
from span import Ranges
from threshold import at_center, bounds, zero_probe

METHOD = ("README.md", "protocol.json", "threshold.py", "run_threshold.py",
          "audit_threshold.py", "tests/test_threshold.py")
RECEIPT = "docs/results/2026/11-27/crack-front-shift-span-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"


def bind():
    plan = read(HERE / "protocol.json")
    pin = plan["parent_receipt_sha256"]
    CURVATURE.check_files({RECEIPT: pin})
    receipt = read(OWNER / RECEIPT)
    need(receipt["status"] == "PASS", "accepted coupled shift evidence")
    files = receipt["files_sha256"]
    CURVATURE.check_files(files)
    scope, cplan, settings, geometry, _, metadata = parent.bind()
    prefix = str(SPAN.relative_to(OWNER))
    marker = parent.admit(metadata, files[prefix + "/freeze.json"])
    old = parent.recorded(marker, files[prefix + "/results/study.json"])
    need(receipt["study"] == old["study"] == scope["study"]
         and sorted(old["specimens"]) == sorted([plan["primary_specimen"], *plan["positive_full_support_controls"]])
         and plan["lateral_upper_bracket_mm"] in scope["residual_transverse_radius_mm"],
         "matched specimen and bracket lineage")
    method = {name: digest(HERE / name) for name in METHOD}
    freeze = {"study": plan["study"], "before_first_inverse_registration": True,
              "parent_receipt_sha256": pin, "files_sha256": method}
    return plan, scope, cplan, settings, geometry, old, freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned inverse method")
    return {"study": freeze["study"], "freeze_sha256": pin, "status": "exclusive_first_capture"}


def recorded(marker, study_pin):
    study = OUT / "study.json"
    need(read(OUT / "first-attempt.json") == marker, "original inverse attempt")
    need(digest(study) == study_pin, "externally pinned inverse outcome")
    return read(study)


def calculate(plan, scope, cplan, settings, geometry, old, pin):
    name = plan["primary_specimen"]
    parent_arm = old["specimens"][name]
    radius = Q(scope["absolute_transverse_radius_mm"])
    cap = Q(settings["absolute_bow_limit_mm"])
    coefficient = Q(geometry["single_image_contrast_error_mm2_per_mm_bow"])
    scale = settings["cycle_scale"]
    edges = tuple(map(Q, cplan["band_edges_mm"]))
    fronts, roster = CURVATURE.source_profiles(cplan)
    points = sorted(roster[name])
    need(points == parent_arm["cycles"], "same inverse checkpoint roster")
    positions = [Q(c - points[0], scale) for c in points]
    bands = CURVATURE.existing_module(Path(cplan["parent_freeze"]).parent / "bands.py", "threshold_bands")
    projected = [Ranges(bands.project(fronts.read(roster[name][c], name == "DEM_02"), edges, radius)[0], radius)
                 for c in points]
    upper = Q(plan["lateral_upper_bracket_mm"])
    lateral_parent = parent_arm["arms"]["0"][str(upper)]
    shared_parent = parent_arm["arms"]["independent"]["0"]
    need(Q(lateral_parent["upper"]) == Q(shared_parent["upper"]) == 0, "parent boundary witnesses")
    errors = list(map(Q, shared_parent["witness"]["bow_contribution_mm2"]))
    finite = max(abs(b - a) / (coefficient * (q - p))
                 for (a, b), (p, q) in zip(pairwise(errors), pairwise(positions), strict=True))
    centers = tuple(dict.fromkeys(map(Q, (lateral_parent["witness"]["center_mm"],
                                         shared_parent["witness"]["center_mm"], -radius, 0, radius))))
    tolerance = Q(plan["absolute_inverse_width"])
    iterations = plan["maximum_parameter_iterations"]

    def probe(drift, residual):
        def evaluate(left, right, *, witness):
            return at_center(projected, positions, coefficient, cap, radius, drift, residual,
                             left, right, witness=witness)
        return zero_probe(radius, plan["maximum_center_splits_per_probe"], centers, evaluate)

    lateral = {}
    for label in plan["axial_drift_slices_mm_per_100000_cycles"]:
        drift = None if label == "independent" else Q(label)
        lateral[label] = bounds(lambda w: probe(drift, w), upper, tolerance, iterations)
    axial = bounds(lambda d: probe(d, Q(0)), finite, tolerance, iterations)
    controls = {}
    for label in plan["positive_full_support_controls"]:
        value = Q(old["specimens"][label]["arms"]["independent"][str(radius)]["lower"])
        need(value > 0, "inherited full-support positive rate")
        controls[label] = value
    return {"study": plan["study"], "freeze_sha256": pin, "specimen": name, "cycles": points,
            "cycle_scale": scale, "lateral_residual_given_axial_drift": lateral,
            "axial_drift_given_shared_lateral_shift": axial,
            "upper_axial_search_bound_from_prior_witness": finite,
            "full_support_control_positive_rate_lower_bounds": controls}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    plan, scope, cplan, settings, geometry, old, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "inverse version already attempted")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    outcome = calculate(plan, scope, cplan, settings, geometry, old, args.freeze_sha256)
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, outcome)
    else:
        need(path.read_bytes() == encode(outcome), "byte-identical inverse replay")
    print(digest(path))


if __name__ == "__main__":
    main()
