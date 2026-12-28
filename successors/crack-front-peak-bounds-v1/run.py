"""Capture or replay conditional leading-extension intervals."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
import sys

from audit import verify_bounds
from envelope import Metric, bounds, radius, slope_profile


HERE = Path(__file__).resolve().parent
BENCHMARK = HERE.parent / "benchmark-crack-front-v1"
OWNER = HERE.parents[1]
RECEIPT = OWNER / "docs/results/2026/11-25/benchmark-crack-front-verification.json"
FROZEN = ("README.md", "protocol.json", "audit.py", "envelope.py", "run.py", "tests/test_envelope.py")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2, default=str) + "\n").encode()


def upstream(plan):
    require(digest(RECEIPT) == plan["benchmark_receipt_sha256"], "pinned geometry receipt")
    receipt = load(RECEIPT)
    require(receipt["status"] == "PASS" and receipt["dataset_doi"] == plan["dataset_doi"],
            "accepted archive and geometry evidence")
    freeze = BENCHMARK / "freeze.json"
    prior = BENCHMARK / "results/study.json"
    require(digest(freeze) == receipt["freeze_sha256"] and digest(prior) == receipt["study_sha256"],
            "unchanged benchmark freeze and result")
    manifest = load(freeze)["files_sha256"]
    for name in ("fronts.py", "checks.py", "protocol.json"):
        require(digest(BENCHMARK / name) == manifest[name], f"unchanged benchmark {name}")
    return load(BENCHMARK / "protocol.json"), load(prior)


def admit(plan, source_plan, prior):
    sys.path.insert(0, str(BENCHMARK))
    try:
        from checks import reread
        from fronts import bind, crop, read
    finally:
        sys.path.pop(0)
    edges = tuple(map(Q, plan["zones_mm"]))
    a, b = map(Q, plan["transverse_mm"])
    require((edges[0], edges[-1]) == (a, b) and [a, b] == source_plan["transverse_span_mm"],
            "common archived support")
    reference = {(r["specimen"], r["cycle"]): r for r in prior["snapshots"]}
    profiles = {}
    counts = Counter()
    for name, cohort in bind(source_plan).items():
        for cycle, source in sorted(cohort.items()):
            raw = read(source, name == "DEM_02")
            require(raw == reread(source, name == "DEM_02"), "independent source decode")
            trimmed = crop(raw, a, b)
            item = reference[name, cycle]
            require(item["source_rows"] == len(raw.positions)
                    and Q(item["leading_mm"]) == max(trimmed.extension), "prior coordinate role and leading value")
            profiles[name, cycle] = (trimmed, slope_profile(trimmed, edges))
            counts.update({"source_bodies": 1, "source_rows": len(raw.positions),
                           "cropped_segments": len(trimmed.positions) - 1})
    require(len(profiles) == len(reference) == 24 and counts["source_rows"] == 43640,
            "complete published profile set")
    return profiles, counts


def designs(edges, caps):
    total = max(caps)
    global_metric = Metric.make((edges[0], edges[-1]), (total,))
    zonal_metric = Metric.make(edges, caps)
    uniform = global_metric.optimal_sites()
    fixed = tuple(edges[0] + Q(i, 4) * (edges[-1] - edges[0]) for i in (1, 2, 3))
    return {
        "global_fixed_quarters": (global_metric, fixed),
        "global_uniform_minimax": (global_metric, uniform),
        "zonal_uniform": (zonal_metric, uniform),
        "zonal_metric_minimax": (zonal_metric, zonal_metric.optimal_sites()),
    }


def score(curve, slopes, metric, sites, r, zonal):
    coords = tuple(metric.to_metric(x) for x in sites)
    end = metric.s[-1]
    measured = [curve.at(y) for y in sites]
    band = bounds(coords, measured, end, r)
    checks = verify_bounds(coords, measured, end, r, band)
    peak = max(curve.extension)
    caps = metric.caps if zonal else metric.caps * len(slopes)
    slope_ratio = max(a / b for a, b in zip(slopes, caps, strict=True))
    result = {"probe_extensions_mm": measured, "peak_mm": peak, "required_cap_multiplier": slope_ratio,
              "whole_front_compatible": slope_ratio <= 1, "bounds": band}
    if band["status"] == "bounded":
        band["upper_peak_y_mm"] = metric.to_physical(band["upper_peak_s_mm"])
        band["nominal_includes_peak"] = band["lower_mm"] <= peak <= band["upper_mm"]
        band["worst_upper_miss_mm"] = max(Q(0), peak - band["minimum_upper_with_reading_error_mm"])
        band["all_perturbations_include_peak"] = (
            band["all_perturbations_consistent"] and band["worst_upper_miss_mm"] == 0
            and band["maximum_lower_with_reading_error_mm"] <= peak)
        require(not result["whole_front_compatible"] or band["all_perturbations_include_peak"],
                "a compatible archive must satisfy all allowable reading bands")
    else:
        require(not result["whole_front_compatible"], "a compatible archive cannot contradict its probes")
    return result, checks


def study(plan, source_plan, prior, pin):
    profiles, counts = admit(plan, source_plan, prior)
    edges = tuple(map(Q, plan["zones_mm"]))
    radii = plan["axial_error_radii_mm"]
    floor = Q(plan["positive_slope_floor"])
    folds = {}
    for item in plan["folds"]:
        donor = [key for key in profiles
                 if key[0] in item["donors"] and key[1] <= plan["low_moment_last_cycle"][key[0]]]
        target = [key for key in profiles if key[0] == item["target"] and key[1] <= item["target_last_cycle"]]
        require(len(donor) == 4 * len(item["donors"]) and len(target) in (4, 8)
                and not {k[0] for k in target} & {k[0] for k in donor}, "whole-specimen holdout and load phase")
        caps = [max(floor, *column) for column in zip(*(profiles[k][1] for k in donor), strict=True)]
        result = {"donor_profiles": donor, "target_profiles": target, "slopes_cap_by_zone": caps, "arms": {}}
        counts["heldout_roles"] += len(target)
        for label, (metric, sites) in designs(edges, caps).items():
            coords = [metric.to_metric(x) for x in sites]
            covering = radius(coords, metric.s[-1])
            if label.endswith("minimax"):
                require(covering * 6 == metric.s[-1], "covering radius meets three-probe lower bound")
            arm = {"sites_mm": sites, "metric_sites_mm": coords, "cover_radius_mm": covering,
                   "metric_end_mm": metric.s[-1], "by_axial_error": {}}
            for name in radii:
                r = Q(name)
                records = []
                for key in target:
                    row, checks = score(*profiles[key], metric, sites, r, label.startswith("zonal"))
                    records.append({"target": key, **row})
                    counts["scored_roles"] += 1
                    counts["independently_checked_error_corners"] += checks
                bounded = [row["bounds"] for row in records if row["bounds"]["status"] == "bounded"]
                widths = [x["width_mm"] for x in bounded]
                arm["by_axial_error"][name] = {
                    "sharp_worst_case_width_mm": 2 * r + covering,
                    "widest_archived_interval_mm": max(widths, default=None),
                    "mean_archived_width_mm": sum(widths) / len(widths) if widths else None,
                    "sparse_contradictions": len(target) - len(bounded),
                    "whole_front_compatible": sum(x["whole_front_compatible"] for x in records),
                    "nominal_peak_inclusions": sum(x["nominal_includes_peak"] for x in bounded),
                    "all_perturbations_peak_inclusions": sum(x["all_perturbations_include_peak"] for x in bounded),
                    "worst_upper_miss_mm": max((x["worst_upper_miss_mm"] for x in bounded), default=None),
                    "cases": records
                }
            result["arms"][label] = arm
        folds[item["id"]] = result
    require((counts["heldout_roles"], counts["scored_roles"]) == (16, 128), "all registered comparisons")
    return {"status": "PASS", "version": plan["version"], "freeze_sha256": pin,
            "zones_mm": edges, "counts": dict(counts), "folds": folds}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    args = cli.parse_args()
    plan = load(HERE / "protocol.json")
    parents = upstream(plan)
    freeze = HERE / "freeze.json"
    payload = {"version": plan["version"], "before_first_score": True,
               "files_sha256": {name: digest(HERE / name) for name in FROZEN}}
    if args.action == "freeze":
        with freeze.open("xb") as stream:
            stream.write(encoded(payload))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(pin == digest(freeze) and load(freeze) == payload, "external pin and unchanged study")
    out = HERE / "results"
    if args.action == "capture":
        out.mkdir()

    def retain(name, item):
        path = out / name
        body = encoded(item)
        if args.action == "capture":
            with path.open("xb") as stream:
                stream.write(body)
        else:
            require(path.read_bytes() == body, f"byte-identical replay {name}")

    retain("first-attempt.json", {"freeze_sha256": pin, "exclusive": True})
    value = study(plan, *parents, pin)
    retain("study.json", value)
    print(json.dumps({"status": "PASS", "study_sha256": digest(out / "study.json"), "counts": value["counts"]}))


if __name__ == "__main__":
    main()
