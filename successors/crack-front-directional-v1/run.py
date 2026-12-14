"""Capture the donor-certified directional crack-front minimum."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

from check_directional import check_corners, check_frontier
from directional import defect, fit, frontier, optimal_layout, peak_interval


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("crack-front-discrepancy-v1")
RECEIPT = OWNER / "docs/results/2026/11-25/crack-front-discrepancy-verification.json"
FILES = ("README.md", "protocol.json", "directional.py", "check_directional.py", "run.py", "tests/test_directional.py")


def require(ok, label):
    if not ok:
        raise ValueError(label)


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), default=str) + "\n").encode()


def bind(plan):
    require(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned symmetric receipt")
    receipt = load(RECEIPT)
    require(receipt["status"] == "PASS" and receipt["source"]["doi"] == plan["dataset_doi"],
            "accepted same measured fronts")
    for name, pin in receipt["sha256"].items():
        require(digest(OWNER / name) == pin, f"unchanged symmetric artifact {name}")
    freeze = load(PARENT / "freeze.json")
    for name, pin in freeze["files_sha256"].items():
        require(digest(PARENT / name) == pin, f"unchanged symmetric source {name}")
    spec = importlib.util.spec_from_file_location("symmetric_front_run", PARENT / "run.py")
    parent = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(PARENT))
    try:
        spec.loader.exec_module(parent)
    finally:
        sys.path.pop(0)
    return parent, load(PARENT / "protocol.json"), load(PARENT / "results/study.json")


def score(fronts, targets, sites, width, params, symmetric, counts):
    sharp, diameter, rise, fall = params
    archive = []
    for key in targets:
        front = fronts[key][0]
        required = max(defect([front], 1, rise).excess, defect([front], -1, fall).excess)
        archive.append((key, [front.at(x) for x in sites], max(front.extension), required))
    results = {}
    for radius, baseline in symmetric.items():
        error = Q(radius)
        rows = []
        for key, readings, peak, required in archive:
            actual = peak_interval(readings, sites, width, rise, fall, diameter, error)
            counts["independent_corners"] += check_corners(
                readings, sites, width, rise, fall, diameter, error, actual)
            member = required <= diameter
            row = {"target": key, "readings_mm": readings, "peak_mm": peak,
                   "required_tube_diameter_mm": required, "whole_front_compatible": member,
                   "status": "contradictory" if actual is None else "bounded"}
            if actual is not None:
                lower, upper, consistent = actual
                miss = max(Q(0), peak - (upper - error))
                row.update({"lower_mm": lower, "upper_mm": upper, "width_mm": upper - lower,
                            "all_perturbations_consistent": consistent,
                            "nominal_peak_included": lower <= peak <= upper,
                            "all_perturbations_include_peak": consistent and not miss and lower + error <= peak,
                            "worst_upper_miss_mm": miss})
                require(upper - lower <= sharp + 2 * error, "certified width upper bound")
            require(not member or row.get("all_perturbations_include_peak"), "admitted front implies coverage")
            rows.append(row)
        bounded = [r for r in rows if r["status"] == "bounded"]
        results[radius] = {
            "sharp_width_mm": sharp + 2 * error,
            "symmetric_sharp_width_mm": Q(baseline["tube_sharp_width_mm"]),
            "widest_nominal_mm": max((r["width_mm"] for r in bounded), default=None),
            "contradictory": len(rows) - len(bounded),
            "nominal_peaks_included": sum(r["nominal_peak_included"] for r in bounded),
            "all_perturbations_include_peak": sum(r["all_perturbations_include_peak"] for r in bounded),
            "whole_front_compatible": sum(r["whole_front_compatible"] for r in rows), "cases": rows,
        }
        counts["scored_roles"] += len(rows)
    return results


def calculate(plan, parent, parent_plan, previous, pin):
    peak_study, _, peak_plan, raw = parent.bind(parent_plan)
    source_plan, benchmark = peak_study.upstream(peak_plan)
    fronts, c = peak_study.admit(peak_plan, source_plan, benchmark)
    require(c["source_rows"] == 43640 and len(fronts) == 24, "exact admitted archive")
    a, b = map(Q, peak_plan["transverse_mm"])
    require(a == 0, "zero-based physical coordinates")
    width = b - a
    n = plan["readings"]
    results = {}
    counts = {"source_rows": c["source_rows"], "source_bodies": len(fronts), "verified_frontier_knots": 0,
              "diameter_candidates": 0, "scored_roles": 0, "independent_corners": 0}
    for name, old in previous["folds"].items():
        donor = [tuple(x) for x in old["donor_profiles"]]
        target = [tuple(x) for x in old["target_profiles"]]
        require([list(k) for k in donor] == raw["folds"][name]["donor_profiles"]
                and [list(k) for k in target] == raw["folds"][name]["target_profiles"]
                and not {x[0] for x in donor} & {x[0] for x in target}, "original whole-specimen roles")
        training = [fronts[k][0] for k in donor]
        rises, falls = (frontier(training, sign) for sign in (1, -1))
        for knots, sign in ((rises, 1), (falls, -1)):
            counts["verified_frontier_knots"] += check_frontier(knots, training, sign)
        params, candidates = fit(rises, falls, width, n)
        sharp, diameter, rise, fall = params
        counts["diameter_candidates"] += len(candidates)
        symmetric_width = Q(old["fit"]["width"])
        require(sharp <= symmetric_width, "the inherited symmetric layout is feasible")
        sites = optimal_layout(rise, fall, width, n)
        constant = [Q(0)] * n
        worst = peak_interval(constant, sites, width, rise, fall, diameter, Q(0))
        require(worst[1] - worst[0] == sharp, "flat probe readings attain the stated interval width")
        centers = optimal_layout(Q(1), Q(1), width, n)
        fixed = peak_interval(constant, centers, width, rise, fall, diameter, Q(0))
        results[name] = {
            "donor_profiles": donor, "target_profiles": target, "sites_mm": sites,
            "rise_mm_per_mm": rise, "fall_mm_per_mm": fall, "tube_diameter_mm": diameter,
            "radius_mm": diameter / 2, "fixed_center_width_without_axial_error_mm": fixed[1] - fixed[0],
            "rise_frontier": rises, "fall_frontier": falls, "candidate_fits": candidates,
            "by_axial_error": score(fronts, target, sites, width, params, old["radii"], counts)
        }
    require(counts["scored_roles"] == 32, "same reserved roles and axial tolerances")
    primary = results["40_to_50_Nm"]["by_axial_error"]["1/4"]
    return {"version": plan["version"], "status": "PASS", "freeze_sha256": pin, "counts": counts,
            "primary_criterion_met": (primary["sharp_width_mm"] < primary["symmetric_sharp_width_mm"]
                                      and primary["all_perturbations_include_peak"] == 8),
            "folds": results}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    args = cli.parse_args()
    plan = load(HERE / "protocol.json")
    ancestors = bind(plan)
    freeze = HERE / "freeze.json"
    payload = {"version": plan["version"], "before_first_directional_fit_and_score": True,
               "files_sha256": {p: digest(HERE / p) for p in FILES}}
    if args.action == "freeze":
        with freeze.open("xb") as writer:
            writer.write(encode(payload))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(pin == digest(freeze) and load(freeze) == payload, "external pin and unchanged directional study")
    out = HERE / "results"
    if args.action == "capture":
        out.mkdir()

    def retain(name, value):
        path, body = out / name, encode(value)
        if args.action == "capture":
            with path.open("xb") as writer:
                writer.write(body)
        else:
            require(path.read_bytes() == body, f"exact replay of {name}")

    retain("first-attempt.json", {"exclusive": True, "freeze_sha256": pin})
    value = calculate(plan, *ancestors, pin)
    retain("study.json", value)
    print(json.dumps({"status": "PASS", "criterion_met": value["primary_criterion_met"],
                      "study_sha256": digest(out / "study.json"), "counts": value["counts"]}))


if __name__ == "__main__":
    main()
