"""Evaluate a donor-fitted Lipschitz-plus-discrepancy front class."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

from defect import active_defect, minimize
from intervals import check_offsets, interval


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.parent / "crack-front-peak-bounds-v1"
RECEIPT = OWNER / "docs/results/2026/11-25/crack-front-peak-bounds-verification.json"
FROZEN = ("README.md", "protocol.json", "defect.py", "intervals.py", "run.py", "tests/test_defect.py")


def require(condition, label):
    if not condition:
        raise ValueError(label)


def load(p):
    return json.loads(p.read_bytes())


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def encode(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str) + "\n").encode()


def bind(plan):
    require(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned earlier peak receipt")
    receipt = load(RECEIPT)
    require(receipt["status"] == "PASS" and receipt["source"]["doi"] == plan["dataset_doi"],
            "accepted published front roster")
    for p, pin in receipt["sha256"].items():
        require(digest(OWNER / p) == pin, f"unchanged parent evidence {p}")
    for p, pin in load(PARENT / "freeze.json")["files_sha256"].items():
        require(digest(PARENT / p) == pin, f"unchanged parent method {p}")
    spec = importlib.util.spec_from_file_location("parent_peak_run", PARENT / "run.py")
    parent = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(PARENT))
    try:
        spec.loader.exec_module(parent)
        from audit import cone_range
    finally:
        sys.path.pop(0)
    old_plan = load(PARENT / "protocol.json")
    require(old_plan["axial_error_radii_mm"] == plan["axial_error_radii_mm"], "same reading tolerances")
    return parent, cone_range, old_plan, load(PARENT / "results/study.json")


def evaluate(plan, parent, oracle, old_plan, prior, pin):
    source_plan, old_data = parent.upstream(old_plan)
    profiles, counts = parent.admit(old_plan, source_plan, old_data)
    require(counts["source_rows"] == 43640 and len(profiles) == 24, "preserved exact source")
    records = {}
    for name, fold in prior["folds"].items():
        donor = [tuple(x) for x in fold["donor_profiles"]]
        targets = [tuple(x) for x in fold["target_profiles"]]
        require(not {x[0] for x in donor} & {x[0] for x in targets}, "whole-specimen holdout")
        source = [profiles[k][0] for k in donor]
        raw = fold["arms"]["global_uniform_minimax"]
        width = Q(old_plan["transverse_mm"][1]) - Q(old_plan["transverse_mm"][0])
        ceiling = max(map(Q, fold["slopes_cap_by_zone"]))
        sites = list(map(Q, raw["sites_mm"]))
        require(sites == [width * Q(k, 6) for k in (1, 3, 5)], "equal-third centers on common span")
        optimum, below, evaluations = minimize(source, width / 6, ceiling)
        output = {"donor_profiles": donor, "target_profiles": targets,
                  "fit": dict(optimum._asdict()) | {"certified_lower_width_mm": below, "evaluations": evaluations},
                  "radii": {}}
        required = {key: active_defect(profiles[key][0], optimum.slope).defect / 2 for key in targets}
        counts["heldout_roles"] += len(targets)
        for name_r in plan["axial_error_radii_mm"]:
            e = Q(name_r)
            cases = []
            baseline = raw["by_axial_error"][name_r]
            for key, prev in zip(targets, baseline["cases"], strict=True):
                front = profiles[key][0]
                readings = [front.at(x) for x in sites]
                peak = max(front.extension)
                require(list(key) == prev["target"] and peak == Q(prev["peak_mm"])
                        and readings == list(map(Q, prev["probe_extensions_mm"])), "same archived target probes")
                fit = interval(readings, sites, width, optimum.slope, optimum.radius, e, parent.bounds)
                checks = check_offsets(readings, sites, width, optimum.slope, optimum.radius, e, fit, oracle)
                counts["independent_error_corners"] += checks
                row = {"target": key, "peak_mm": peak, "required_radius_mm": required[key],
                       "whole_front_compatible": required[key] <= optimum.radius}
                if fit is None:
                    row["status"] = "contradictory"
                else:
                    lo, hi, all_readings = fit
                    miss = max(Q(0), peak - (hi - e))
                    row.update({"status": "bounded", "nominal_lower_mm": lo, "nominal_upper_mm": hi,
                                "nominal_width_mm": hi - lo, "all_perturbations_consistent": all_readings,
                                "worst_upper_miss_mm": miss,
                                "all_perturbations_include_peak": all_readings and miss == 0 and lo + e <= peak})
                    require(hi - lo <= optimum.width + 2 * e, "within sharp worst-case width")
                require(not row["whole_front_compatible"] or row.get("all_perturbations_include_peak"),
                        "whole-front membership implies robust peak inclusion")
                cases.append(row)
            widths = [x["nominal_width_mm"] for x in cases if x["status"] == "bounded"]
            output["radii"][name_r] = {
                "raw_sharp_width_mm": Q(baseline["sharp_worst_case_width_mm"]),
                "tube_sharp_width_mm": optimum.width + 2 * e,
                "widest_archived_tube_interval_mm": max(widths, default=None),
                "whole_front_compatible": sum(x["whole_front_compatible"] for x in cases),
                "all_perturbations_include_peak": sum(x.get("all_perturbations_include_peak", False) for x in cases),
                "sparse_contradictions": len(cases) - len(widths),
                "worst_upper_miss_mm": max((x["worst_upper_miss_mm"] for x in cases if x["status"] == "bounded"),
                                           default=None),
                "largest_extra_radius_needed_mm": max(Q(0), max(required.values()) - optimum.radius),
                "cases": cases
            }
            counts["tube_score_roles"] += len(cases)
        records[name] = output
    require(counts["heldout_roles"] == 16 and counts["tube_score_roles"] == 32, "complete 3-fold comparison")
    return {"status": "PASS", "version": plan["version"], "freeze_sha256": pin,
            "source_checks_and_counts": dict(counts), "folds": records}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    args = cli.parse_args()
    plan = load(HERE / "protocol.json")
    data = bind(plan)
    freeze = HERE / "freeze.json"
    prepared = {"version": plan["version"], "before_first_tube_optimization": True,
                "files_sha256": {p: digest(HERE / p) for p in FROZEN}}
    if args.action == "freeze":
        with freeze.open("xb") as writer:
            writer.write(encode(prepared))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(pin == digest(freeze) and load(freeze) == prepared, "external pin and unchanged optimization")
    out = HERE / "results"
    if args.action == "capture":
        out.mkdir()

    def save(name, item):
        path, body = out / name, encode(item)
        if args.action == "capture":
            with path.open("xb") as f:
                f.write(body)
        else:
            require(path.read_bytes() == body, f"byte-identical analysis {name}")

    save("first-attempt.json", {"freeze_sha256": pin, "exclusive": True})
    result = evaluate(plan, *data, pin)
    save("study.json", result)
    print(json.dumps({"status": "PASS", "counts": result["source_checks_and_counts"],
                      "study_sha256": digest(out / "study.json")}))


if __name__ == "__main__":
    main()
