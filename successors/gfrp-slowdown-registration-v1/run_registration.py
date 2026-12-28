"""Seal and replay the combined registration envelope for GFRP slowdown."""

import argparse
from fractions import Fraction as Q
from pathlib import Path
import sys

from registration import limits, threshold

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("gfrp-spatial-growth-v1")
sys.path.insert(0, str(PARENT))
import run_spatial as parent
from run_spatial import claim, digest, encode, need, read

RECEIPT = OWNER / "docs/results/2026/11-27/gfrp-spatial-growth-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "registration.py", "run_registration.py", "audit_registration.py",
          "tests/test_registration.py")


def bind():
    plan = read(HERE / "protocol.json")
    need(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned spatial-growth receipt")
    receipt = read(RECEIPT)
    need(receipt["status"] == "PASS" and all(digest(OWNER / p) == h for p, h in receipt["files_sha256"].items()),
         "unchanged spatial-growth evidence")
    _, _, files, _, method = parent.bind()
    marker = parent.admit(method, receipt["freeze_sha256"])
    previous_pin = receipt["files_sha256"][(PARENT / "results/study.json").relative_to(OWNER).as_posix()]
    previous = parent.recorded(marker, previous_pin)
    freeze = {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"],
              "parent_study_sha256": previous_pin, "files_sha256": {p: digest(HERE / p) for p in METHOD}}
    return plan, files, previous, freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned registration method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    need(read(OUT / "first-attempt.json") == marker, "original registration capture")
    need(digest(path) == pin, "externally pinned registration study")
    return read(path)


def comparisons(files, previous, reader):
    for name, selected in files.items():
        old = previous["specimens"][name]
        curves = {cycle: reader(path) for cycle, path in selected.items()}
        edges = tuple(map(Q, old["region_edges_mm"]))
        for baseline in old["consecutive_rate_differences"]:
            i, j, k = baseline["cycles"]
            earlier, later = Q(1, j - i), Q(1, k - j)
            yield name, baseline, tuple(curves[c] for c in (i, j, k)), (-earlier, earlier + later, -later), edges


def evaluate(plan, files, previous, pin):
    radii = list(map(Q, plan["lateral_radii_mm"]))
    tolerance = Q(plan["crossing_bracket_width_mm"])
    records = {name: [] for name in files}
    for name, baseline, curves, weights, edges in comparisons(
        files, previous, lambda p: parent.parent.fronts.read(p, False)
    ):
        bounds = {str(r): limits(curves, weights, r, edges, strip=True) for r in radii}
        for key, data in bounds["0"].items():
            need(data["minimum_mm_per_cycle"] == Q(baseline["earlier_minus_later_mm_per_cycle"][key]["minimum"])
                 and data["axial_allowance_erasing_strict_slowdown_mm"]
                 == Q(baseline["minimum_per_image_axial_offset_mm"][key]), "parent zero-lateral limit")
        common = [data["common"] for data in bounds.values()]
        records[name].append({"cycles": baseline["cycles"], "region_edges_mm": edges, "bounds_by_radius_mm": bounds,
                              "transverse_only_crossing": threshold(curves, weights, edges, common, radii, tolerance)})
    return {"study": plan["study"], "freeze_sha256": pin, "specimens": records}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    plan, files, previous, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh registration study")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    result = evaluate(plan, files, previous, args.freeze_sha256)
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, result)
    else:
        need(path.read_bytes() == encode(result), "byte-identical registration result")
    print(digest(path))


if __name__ == "__main__":
    main()
