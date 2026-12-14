"""Freeze and replay joint adjacent contrast bounds on affine paths."""

import argparse
from fractions import Fraction as Q
from itertools import pairwise
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
AFFINE = HERE.with_name("crack-front-affine-lateral-v1")
sys.path.insert(0, str(AFFINE))
import run_affine as parent
from run_affine import CURVATURE, OWNER, Ranges, claim, digest, encode, need, read
from affine import Inverse
from joint import extrema, pivot_floors

RECEIPT = "docs/results/2026/11-27/crack-front-affine-lateral-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "joint.py", "run_joint.py", "audit_joint.py", "tests/test_joint.py")


def bind():
    plan = read(HERE / "protocol.json")
    pin = plan["parent_receipt_sha256"]
    CURVATURE.check_files({RECEIPT: pin})
    receipt = read(OWNER / RECEIPT)
    need(receipt["status"] == "PASS", "accepted parent affine comparison")
    files = receipt["files_sha256"]
    CURVATURE.check_files(files)
    previous, scope, geometry_plan, settings, geometry, shared, metadata = parent.bind()
    marker = parent.admit(metadata, receipt["freeze_sha256"])
    parent_study = str((AFFINE / "results/study.json").relative_to(OWNER))
    prior = parent.recorded(marker, files[parent_study])
    need(receipt["study"] == prior["study"] == previous["study"] and plan["specimen"] == prior["specimen"]
         and list(plan["arms"]) == ["0", *previous["total_lateral_travel_caps_mm"]]
         and plan["arms"]["0"] == ["shared"]
         and all(plan["arms"][w] == previous["directions"] for w in previous["total_lateral_travel_caps_mm"]),
         "same specimen and signed affine path caps")
    freeze = {"study": plan["study"], "before_first_joint_affine_capture": True,
              "parent_receipt_sha256": pin, "parent_study_sha256": files[parent_study],
              "files_sha256": {name: digest(HERE / name) for name in METHOD}}
    return plan, scope, geometry_plan, settings, geometry, shared, prior, freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned joint affine method")
    return {"study": freeze["study"], "freeze_sha256": pin, "status": "exclusive_first_capture"}


def recorded(marker, pin):
    need(read(OUT / "first-attempt.json") == marker, "original joint affine attempt")
    path = OUT / "study.json"
    need(digest(path) == pin, "externally pinned joint affine outcome")
    return read(path)


def calculate(plan, scope, geometry_plan, settings, geometry, shared, prior, pin):
    radius = Q(scope["absolute_transverse_radius_mm"])
    bow = Q(settings["absolute_bow_limit_mm"])
    coefficient = Q(geometry["single_image_contrast_error_mm2_per_mm_bow"])
    scale = settings["cycle_scale"]
    name = plan["specimen"]
    source, roster = CURVATURE.source_profiles(geometry_plan)
    dates = sorted(roster[name])
    need(dates == prior["cycles"] == shared["cycles"] and len(dates) == 8, "original paired dates")
    positions = [Q(date - dates[0], scale) for date in dates]
    steps = [b - a for a, b in pairwise(positions)]
    elapsed = [x / positions[-1] for x in positions]
    bands = CURVATURE.existing_module(Path(geometry_plan["parent_freeze"]).parent / "bands.py", "joint_bands")
    edges = tuple(map(Q, geometry_plan["band_edges_mm"]))
    fronts = [bands.project(source.read(roster[name][c], name == "DEM_02"), edges, radius)[0] for c in dates]
    projected = [Ranges(f, radius) for f in fronts]
    zero = shared["axial_drift_given_shared_lateral_shift"]
    seed = (Q(zero["upper_endpoint"]["witness"]["center_mm"]), Q(0))
    outcomes = {}
    for label, directions in plan["arms"].items():
        cap = Q(label)
        rows = {}
        for direction in directions:
            timing = [1 - x for x in elapsed] if direction == "decreasing" else elapsed
            old = prior["caps"][label][direction] if cap else zero
            starting_point = tuple(map(Q, old["witness"]["offset_travel_mm"])) if cap else seed
            pairs = [extrema(fs, ts, radius, cap) for fs, ts in zip(pairwise(fronts), pairwise(timing), strict=True)]
            floors = pivot_floors(pairs, steps, coefficient)
            lower = max(Q(old["lower"]), min(floors))
            inverse = Inverse(projected, positions, timing, coefficient, bow, radius)
            witnesses = [inverse.witness(starting_point)]
            for point in sorted({(s, w) for pair in pairs for _, s, w in pair} - {starting_point}):
                witnesses.append(inverse.witness(point))
            best = min((r for r in witnesses if r is not None), key=lambda r: (r["drift"], r["offset_travel_mm"]))
            upper = best["drift"]
            need(lower <= upper <= Q(old["upper"]), "nested certified enclosure")
            rows[direction] = {"joint_pair_extrema_mm2": pairs, "pivot_floors_mm_per_100000_cycles": floors,
                               "lower": lower, "upper": upper, "exact": lower == upper, "witness": best}
        outcomes[label] = rows
    return {"study": plan["study"], "freeze_sha256": pin, "specimen": name, "cycles": dates,
            "cycle_scale": scale, "arms": outcomes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    *data, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh joint affine study")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    result = calculate(*data, args.freeze_sha256)
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, result)
    else:
        need(path.read_bytes() == encode(result), "byte-identical joint affine replay")
    print(digest(path))


if __name__ == "__main__":
    main()
