"""Freeze and replay the constant-rate lateral drift comparison."""

import argparse
from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
THRESHOLD = HERE.with_name("crack-front-registration-threshold-v1")
sys.path.insert(0, str(THRESHOLD))
import run_threshold as parent
from run_threshold import CURVATURE, OWNER, Ranges, claim, digest, encode, need, read
from affine import Inverse, enclose

RECEIPT = "docs/results/2026/11-27/crack-front-registration-threshold-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "affine.py", "run_affine.py", "audit_affine.py", "tests/test_affine.py")


def bind():
    plan = read(HERE / "protocol.json")
    pin = plan["parent_receipt_sha256"]
    CURVATURE.check_files({RECEIPT: pin})
    receipt = read(OWNER / RECEIPT)
    need(receipt["status"] == "PASS", "accepted registration thresholds")
    files = receipt["files_sha256"]
    CURVATURE.check_files(files)
    previous, scope, cplan, settings, geometry, old, metadata = parent.bind()
    marker = parent.admit(metadata, receipt["freeze_sha256"])
    parent_study = str((THRESHOLD / "results/study.json").relative_to(OWNER))
    result = parent.recorded(marker, files[parent_study])
    need(receipt["study"] == result["study"] == previous["study"] and result["specimen"] == plan["specimen"]
         and result["cycles"] == old["specimens"][plan["specimen"]]["cycles"], "same registration lineage")
    freeze = {"study": plan["study"], "before_first_affine_lateral_capture": True,
              "parent_receipt_sha256": pin, "parent_study_sha256": files[parent_study],
              "files_sha256": {name: digest(HERE / name) for name in METHOD}}
    return plan, scope, cplan, settings, geometry, result, freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned affine method")
    return {"study": freeze["study"], "freeze_sha256": pin, "status": "exclusive_first_capture"}


def recorded(marker, pin):
    need(read(OUT / "first-attempt.json") == marker, "original affine attempt")
    study = OUT / "study.json"
    need(digest(study) == pin, "externally pinned affine outcome")
    return read(study)


def calculate(plan, scope, cplan, settings, geometry, prior, pin):
    radius = Q(scope["absolute_transverse_radius_mm"])
    bow = Q(settings["absolute_bow_limit_mm"])
    coefficient = Q(geometry["single_image_contrast_error_mm2_per_mm_bow"])
    scale = settings["cycle_scale"]
    name = plan["specimen"]
    fronts, roster = CURVATURE.source_profiles(cplan)
    cycles = sorted(roster[name])
    need(cycles == prior["cycles"] and len(cycles) >= 2, "same affine path chronology")
    positions = [Q(c - cycles[0], scale) for c in cycles]
    elapsed = [x / positions[-1] for x in positions]
    directions = {"increasing": elapsed, "decreasing": [1 - x for x in elapsed]}
    need(list(directions) == plan["directions"], "both directions registered")
    bands = CURVATURE.existing_module(Path(cplan["parent_freeze"]).parent / "bands.py", "affine_bands")
    edges = tuple(map(Q, cplan["band_edges_mm"]))
    projected = [Ranges(bands.project(fronts.read(roster[name][c], name == "DEM_02"),
                                      edges, radius)[0], radius) for c in cycles]
    shared = prior["axial_drift_given_shared_lateral_shift"]
    seed = Q(shared["upper_endpoint"]["witness"]["center_mm"])
    tolerance = Q(plan["target_axial_drift_width_mm_per_100000_cycles"])
    budget = plan["maximum_rectangle_splits_per_arm"]
    cards = {}
    for label in plan["total_lateral_travel_caps_mm"]:
        total = Q(label)
        need(0 < total <= 2 * radius, "registered travel cap within physical model domain")
        cards[label] = {}
        for direction, fractions in directions.items():
            problem = Inverse(projected, positions, fractions, coefficient, bow, radius)
            cards[label][direction] = enclose(problem, total, seed, tolerance, budget)
    return {"study": plan["study"], "freeze_sha256": pin, "specimen": name, "cycles": cycles,
            "cycle_scale": scale, "caps": cards, "shared_shift_drift_bracket": [shared["lower"], shared["upper"]],
            "full_support_control_positive_rate_lower_bounds": prior["full_support_control_positive_rate_lower_bounds"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    plan, scope, cplan, settings, geometry, prior, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh affine study version")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    result = calculate(plan, scope, cplan, settings, geometry, prior, args.freeze_sha256)
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, result)
    else:
        need(path.read_bytes() == encode(result), "byte-identical affine replay")
    print(digest(path))


if __name__ == "__main__":
    main()
