"""Verify the overlay axis order and replay the table-coordinate motion ranges."""

import argparse
from fractions import Fraction as Q
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
PARENT = HERE.with_name("crack-front-processed-registration-v1.0.1")
sys.path.insert(0, str(PARENT))
import run_scaled as parent
from run_scaled import claim, digest, encode, need, read, read_front

FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "run_axes.py", "audit_axes.py", "tests/test_axes.py")


def bind():
    plan = read(HERE / "protocol.json")
    _, earlier, _, fronts, threshold, previous = parent.bind()
    ledger = parent.admit(previous, plan["parent_freeze_sha256"])
    prior = parent.recorded(ledger, plan["parent_study_sha256"])
    freeze = {"study": plan["study"], "parent_freeze_sha256": plan["parent_freeze_sha256"],
              "parent_study_sha256": plan["parent_study_sha256"],
              "files_sha256": {p: digest(HERE / p) for p in METHOD}}
    return plan, earlier, fronts, threshold, prior, freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned axis method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    need(read(OUT / "first-attempt.json") == marker, "original axis capture")
    file = OUT / "study.json"
    need(digest(file) == pin, "externally pinned axis outcome")
    return read(file)


def orientations(red, extension, scale):
    position = [(a + b) * scale / 2 for a, b in red]
    cases = {}
    for order, values in (("forward", extension), ("reverse", extension[::-1])):
        for label, sign in (("positive", 1), ("negative", -1)):
            offsets = [v - sign * x for v, x in zip(position, values, strict=True)]
            origin = median(offsets)
            cases[f"{order}_{label}"] = {"median_origin_mm": origin,
                                         "worst_residual_mm": max(abs(v - origin) for v in offsets)}
    return cases


def table_range(shifts, rows, height, before, after):
    if not shifts:
        return None
    indices = [height - 1 - i for i in (min(rows), max(rows))]
    values = [i * (after - before) - dy * after for i in indices for _, dy in shifts]
    return [min(values), max(values)]


def evaluate(plan, earlier, fronts, threshold, prior, pin):
    overlays = {}
    for cycle, path in fronts.items():
        source = prior["overlays"][str(cycle)]
        scale = Q(source["row_scale_mm"])
        _, axial = read_front(path, True)
        cases = orientations(source["red_runs_px"], axial, scale)
        need(list(cases) == plan["axis_conventions"], "registered axis combinations")
        overlays[str(cycle)] = cases
    tolerance = Q(plan["maximum_axial_rounding_residual_mm"])
    common = [name for name in plan["axis_conventions"] if all(
        comparison[name]["worst_residual_mm"] <= tolerance for comparison in overlays.values())]
    table = {}
    if common == ["reverse_negative"]:
        height = earlier["image_width_height"][1]
        half, spacing = earlier["sample_radius_px"], earlier["sample_step_px"]
        for name, cases in prior["texture_pairs"].items():
            a, b = name.split("/")
            before, after = (Q(prior["overlays"][i]["row_scale_mm"]) for i in (a, b))
            table[name] = []
            for sample in cases:
                center = sample["center_xy_px"][1] + sample["lattice_offset_xy_px"][1]
                rows = range(center - half, center + half + 1, spacing)
                table[name].append(table_range(sample["retained_xy_px"], rows, height, before, after))
    return {"study": plan["study"], "freeze_sha256": pin, "orientation_by_cycle": overlays,
            "orientations_within_rounding_tolerance": common, "table_transverse_ranges_mm": table,
            "prior_modeled_threshold_mm": threshold["minimum_total_variation_enclosure_mm"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    *bound, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh axes study")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    result = evaluate(*bound, args.freeze_sha256)
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, result)
    else:
        need(path.read_bytes() == encode(result), "byte-identical axis replay")
    print(digest(path))


if __name__ == "__main__":
    main()
