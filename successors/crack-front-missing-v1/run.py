"""Freeze, capture and replay exact crack-front layouts under known losses."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
import importlib.util
from itertools import combinations, pairwise
import json
from pathlib import Path
import sys

from layout import cover, solve


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("crack-front-directional-v1")
RECEIPT = OWNER / "docs/results/2026/11-25/crack-front-directional-verification.json"
FILES = ("README.md", "protocol.json", "layout.py", "audit.py", "run.py", "tests/test_layout.py")


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), default=str) + "\n").encode()


def bind(plan):
    require(digest(RECEIPT) == plan["directional_receipt_sha256"], "pinned directional evidence")
    receipt = load(RECEIPT)
    require(receipt["status"] == "PASS" and receipt["source"]["doi"] == plan["dataset_doi"], "accepted source")
    for path, pin in receipt["artifacts_sha256"].items():
        require(digest(OWNER / path) == pin, f"unchanged directional artifact {path}")
    for path, pin in load(PARENT / "freeze.json")["files_sha256"].items():
        require(digest(PARENT / path) == pin, f"unchanged directional module {path}")
    spec = importlib.util.spec_from_file_location("directional_source", PARENT / "run.py")
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(PARENT))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.pop(0)
    return module, load(PARENT / "protocol.json"), load(PARENT / "results/study.json")


def archive(bound, width):
    module, protocol, reference = bound
    symmetric, symmetric_plan, _ = module.bind(protocol)
    peak_study, _, peak_plan, _ = symmetric.bind(symmetric_plan)
    source_plan, benchmark = peak_study.upstream(peak_plan)
    fronts, counts = peak_study.admit(peak_plan, source_plan, benchmark)
    require(counts["source_rows"] == reference["counts"]["source_rows"] and len(fronts) == reference["counts"]["source_bodies"]
            and list(map(Q, peak_plan["transverse_mm"])) == [0, width], "complete geometric source domain")
    return fronts, counts["source_rows"]


def fold_input(fold, axial):
    rise, fall, diameter = (Q(fold[key]) for key in ("rise_mm_per_mm", "fall_mm_per_mm", "tube_diameter_mm"))
    saved = fold["by_axial_error"][str(axial)]
    require([row["target"] for row in saved["cases"]] == fold["target_profiles"], "frozen reserved identities")
    return (rise, fall, diameter, axial), saved


def layouts(sites, missing, width, fit):
    rise, fall, diameter, axial = fit
    selections = list(combinations(range(len(sites)), len(sites) - missing))
    radii = [cover([sites[i] for i in retained], width, rise, fall) for retained in selections]
    worst = max(radii)
    return selections, {"sites_mm": sites, "radius_mm": worst, "sharp_width_mm": worst + diameter + 2 * axial,
                        "worst_loss_patterns": radii.count(worst), "patterns": len(selections)}


def score(sites, selections, frame, parent_row, width, fit, source):
    rise, fall, diameter, axial = fit
    samples = [frame.at(pos) for pos in sites]
    peak = max(frame.extension)
    member = parent_row["whole_front_compatible"]
    require(peak == Q(parent_row["peak_mm"]), "exact archive target peak")
    summary = {"target": parent_row["target"], "whole_front_compatible": member, "peak_mm": peak,
               "readings_mm": samples, "nominal_bounded": 0, "all_errors_consistent": 0,
               "all_errors_include_peak": 0, "widest_nominal_mm": None}
    widest = []
    for kept in selections:
        readings, probes = ([vals[i] for i in kept] for vals in (samples, sites))
        band = source.peak_interval(readings, probes, width, rise, fall, diameter, axial)
        if band is None:
            continue
        low, high, consistent = band
        summary["nominal_bounded"] += 1
        summary["all_errors_consistent"] += consistent
        summary["all_errors_include_peak"] += consistent and low + axial <= peak <= high - axial
        widest.append(high - low)
    summary["widest_nominal_mm"] = max(widest, default=None)
    require(not member or summary["all_errors_include_peak"] == len(selections), "admitted front guarantee")
    return summary


def arm(sites, missing, width, fit, saved, fronts, source):
    selections, result = layouts(sites, missing, width, fit)
    result["frames"] = [score(sites, selections, fronts[tuple(row["target"])][0], row, width, fit, source)
                        for row in saved["cases"]]
    require(all(row["widest_nominal_mm"] is None or row["widest_nominal_mm"] <= result["sharp_width_mm"]
                for row in result["frames"]), "archive interval obeys sharp design bound")
    return result


def evaluate(plan, bound, pin):
    module, _, parent = bound
    width, spacing, axial = [Q(plan[k]) for k in ("span_mm", "minimum_transverse_spacing_mm", "axial_error_mm")]
    fronts, rows = archive(bound, width)
    folds, role_count = {}, 0
    for name, fold in parent["folds"].items():
        fit, saved = fold_input(fold, axial)
        rise, fall, _, _ = fit
        parent_sites = tuple(map(Q, fold["sites_mm"]))
        anchor = arm(parent_sites, 0, width, fit, saved, fronts, module)
        reference = Q(saved["sharp_width_mm"])
        require(anchor["sharp_width_mm"] == reference, "frozen intact sharp width")
        for row, prior in zip(anchor["frames"], saved["cases"], strict=True):
            require((row["nominal_bounded"] == 1) == (prior["status"] == "bounded")
                    and row["readings_mm"] == list(map(Q, prior["readings_mm"]))
                    and (row["all_errors_include_peak"] == 1) == prior.get("all_perturbations_include_peak", False),
                    "frozen sparse readings and coverage reproduced")
        role_count += len(anchor["frames"])
        loss_designs = {}
        for loss, counts in plan["design_grid"].items():
            missing = int(loss)
            cases = []
            for count in counts:
                sites, radius, witness, cycles = solve(count, missing, width, spacing, rise, fall)
                nominal = module.optimal_layout(rise, fall, width, count)
                for grid in (sites, nominal):
                    require(0 <= grid[0] <= grid[-1] <= width and min(b - a for a, b in pairwise(grid)) >= spacing,
                            "valid fixed layout and transverse separation")
                optimal, control = [arm(grid, missing, width, fit, saved, fronts, module) for grid in (sites, nominal)]
                require(optimal["radius_mm"] == radius <= control["radius_mm"], "minimax certificate and control order")
                cases.append({"count": count, "optimal": optimal, "intact_spacing_control": control,
                              "tight_cycle": witness, "positive_slope_cycles": cycles})
                role_count += sum(a["patterns"] * len(a["frames"]) for a in (optimal, control))
            qualifying = [c["count"] for c in cases if c["optimal"]["sharp_width_mm"] <= reference]
            loss_designs[loss] = {"first_qualifying_count": min(qualifying, default=None), "designs": cases}
        folds[name] = {"intact_reference": anchor, "by_missing_count": loss_designs}
    high = folds["40_to_50_Nm"]["by_missing_count"]
    winners = {loss: next((x["optimal"] for x in item["designs"] if x["count"] == item["first_qualifying_count"]), None)
               for loss, item in high.items()}
    primary = all(result is not None and len(result["frames"]) == 8 and
                  all(frame["all_errors_include_peak"] == result["patterns"] for frame in result["frames"])
                  for result in winners.values())
    return {"status": "PASS", "version": plan["version"], "freeze_sha256": pin,
            "primary_criterion_met": primary, "archive_source_rows": rows, "archived_frame_loss_roles": role_count,
            "folds": folds}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = load(HERE / "protocol.json")
    bound = bind(plan)
    freeze = HERE / "freeze.json"
    payload = {"version": plan["version"], "before_first_optimization_and_scoring": True,
               "files_sha256": {p: digest(HERE / p) for p in FILES}}
    if args.action == "freeze":
        with freeze.open("xb") as f:
            f.write(encode(payload))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(digest(freeze) == pin and load(freeze) == payload, "external freeze pin and unchanged method")
    output = HERE / "results"
    if args.action == "capture":
        output.mkdir()

    def retain(name, data):
        path, raw = output / name, encode(data)
        if args.action == "capture":
            with path.open("xb") as f:
                f.write(raw)
        else:
            require(path.read_bytes() == raw, f"byte-identical {name}")
        return digest(path)

    retain("first-attempt.json", {"exclusive": True, "freeze_sha256": pin})
    result = evaluate(plan, bound, pin)
    print(json.dumps({"status": "PASS", "study_sha256": retain("study.json", result),
                      "primary_criterion_met": result["primary_criterion_met"],
                      "archived_frame_loss_roles": result["archived_frame_loss_roles"]}))


if __name__ == "__main__":
    main()
