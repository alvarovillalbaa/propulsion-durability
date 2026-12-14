"""Freeze and replay variable-rate lateral path enclosures."""

import argparse
from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PARENT = HERE.with_name("crack-front-joint-affine-v1")
sys.path.insert(0, str(PARENT))
import run_joint as parent
from run_joint import CURVATURE, OWNER, claim, digest, encode, need, read
from monotone import enclose

RECEIPT = "docs/results/2026/11-27/crack-front-joint-affine-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "monotone.py", "run_monotone.py", "audit_monotone.py", "tests/test_monotone.py")


def bind():
    plan = read(HERE / "protocol.json")
    pin = plan["parent_receipt_sha256"]
    CURVATURE.check_files({RECEIPT: pin})
    receipt = read(OWNER / RECEIPT)
    need(receipt["status"] == "PASS", "accepted parent exact affine comparison")
    files = receipt["files_sha256"]
    CURVATURE.check_files(files)
    earlier, scope, design, settings, geometry, _, _, parent_freeze = parent.bind()
    ancestor = str((PARENT / "results/study.json").relative_to(OWNER))
    marker = parent.admit(parent_freeze, receipt["freeze_sha256"])
    prior = parent.recorded(marker, files[ancestor])
    need(receipt["study"] == prior["study"] == earlier["study"] and plan["specimen"] == prior["specimen"]
         and plan["travel_caps_mm"] == [cap for cap in earlier["arms"] if Q(cap) > 0]
         and all(set(plan["directions"]) == set(prior["arms"][cap]) for cap in plan["travel_caps_mm"])
         and all(rate == "unbounded" or Q(rate) >= 1 for rate in plan["local_rate_multiples"]),
         "same archived specimen and nested affine supports")
    freeze = {"study": plan["study"], "before_first_monotone_capture": True, "parent_receipt_sha256": pin,
              "parent_study_sha256": files[ancestor], "files_sha256": {name: digest(HERE / name) for name in METHOD}}
    return plan, scope, design, settings, geometry, prior, freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned monotone path method")
    return {"study": freeze["study"], "freeze_sha256": pin, "status": "exclusive_first_capture"}


def recorded(marker, pin):
    need(read(OUT / "first-attempt.json") == marker, "original monotone path attempt")
    path = OUT / "study.json"
    need(digest(path) == pin, "externally pinned monotone path outcome")
    return read(path)


def calculate(plan, scope, design, settings, geometry, prior, pin):
    radius, bow = Q(scope["absolute_transverse_radius_mm"]), Q(settings["absolute_bow_limit_mm"])
    coefficient = Q(geometry["single_image_contrast_error_mm2_per_mm_bow"])
    scale = settings["cycle_scale"]
    specimen = plan["specimen"]
    source, roster = CURVATURE.source_profiles(design)
    dates = sorted(roster[specimen])
    need(dates == prior["cycles"] and len(dates) == 8, "entire inherited chronology")
    positions = [Q(c - dates[0], scale) for c in dates]
    bands = CURVATURE.existing_module(Path(design["parent_freeze"]).parent / "bands.py", "monotone_bands")
    edges = tuple(map(Q, design["band_edges_mm"]))
    fronts = [bands.project(source.read(roster[specimen][c], specimen == "DEM_02"), edges, radius)[0] for c in dates]
    results = {}
    for label in plan["travel_caps_mm"]:
        cap = Q(label)
        rows = {}
        for direction in plan["directions"]:
            earlier = prior["arms"][label][direction]
            offset, travel = map(Q, earlier["witness"]["offset_travel_mm"])
            fractions = [x / positions[-1] for x in positions]
            if direction == "decreasing":
                fractions = [1 - t for t in fractions]
            affine = [offset + travel * t for t in fractions]
            affine_min = Q(earlier["upper"])
            need(earlier["exact"] and Q(earlier["lower"]) == affine_min, "same attained affine comparator")
            arms = {}
            for multiple in plan["local_rate_multiples"]:
                card = enclose(fronts, positions, radius, cap, multiple, direction, coefficient, bow, affine)
                need(0 <= card["lower"] <= card["upper"] <= affine_min, "valid enclosure with retained affine witness")
                arms[multiple] = card
            rows[direction] = {"affine_minimum": affine_min, "local_rate_arms": arms}
        results[label] = rows
    return {"study": plan["study"], "freeze_sha256": pin, "specimen": specimen,
            "cycles": dates, "cycle_scale": scale, "results": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    *inputs, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh monotone path version")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    study = calculate(*inputs, args.freeze_sha256)
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, study)
    else:
        need(path.read_bytes() == encode(study), "byte-identical monotone path replay")
    print(digest(path))


if __name__ == "__main__":
    main()
