"""Freeze and replay the projected crack-front area study."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
from itertools import pairwise
import json
from pathlib import Path
import sys

from area import area_interval, centers, required_diameter, sharp_width

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
BENCHMARK = HERE.with_name("benchmark-crack-front-v1")
DIRECTIONAL = HERE.with_name("crack-front-directional-v1")
RECEIPTS = OWNER / "docs/results/2026/11-25"
FROZEN = ("README.md", "protocol.json", "area.py", "run.py", "audit.py", "tests/test_area.py")


def require(condition, label):
    if not condition:
        raise ValueError(label)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def save(path, data, replay=False):
    content = (json.dumps(data, sort_keys=True, separators=(",", ":"), default=str, allow_nan=False) + "\n").encode()
    if replay:
        require(path.read_bytes() == content, f"byte-identical replay {path.name}")
    else:
        with path.open("xb") as writer:
            writer.write(content)


def bind(plan):
    directed_receipt = RECEIPTS / "crack-front-directional-verification.json"
    bench_receipt = RECEIPTS / "benchmark-crack-front-verification.json"
    require(digest(directed_receipt) == plan["directional_receipt_sha256"] and
            digest(bench_receipt) == plan["benchmark_receipt_sha256"], "both parent receipts must match the protocol")
    directed, bench = load(directed_receipt), load(bench_receipt)
    require(directed["source"]["doi"] == bench["dataset_doi"] == plan["dataset_doi"], "same primary archive")
    for path, pin in directed["artifacts_sha256"].items():
        require(digest(OWNER / path) == pin, f"pinned directional artifact {path}")
    bench_freeze, bench_result = BENCHMARK / "freeze.json", BENCHMARK / "results/study.json"
    require(digest(bench_freeze) == bench["freeze_sha256"] and digest(bench_result) == bench["study_sha256"],
            "pinned benchmark results and freeze")
    files = load(bench_freeze)["files_sha256"]
    for name in ("fronts.py", "checks.py", "protocol.json"):
        require(digest(BENCHMARK / name) == files[name], f"pinned benchmark source {name}")
    source = load(BENCHMARK / "protocol.json")
    require(source["transverse_span_mm"] == [0, plan["resample_span_mm"]], "complete common span")
    return source, load(bench_result), load(DIRECTIONAL / "results/study.json")


def read_archive(source, benchmark, width):
    sys.path.insert(0, str(BENCHMARK))
    try:
        from fronts import bind as bind_source, crop, read
        from checks import reread
    finally:
        sys.path.pop(0)
    reference = {(v["specimen"], v["cycle"]): v for v in benchmark["snapshots"]}
    frames, source_rows = {}, 0
    for specimen, cohort in bind_source(source).items():
        for cycle, filename in cohort.items():
            raw = read(filename, specimen == "DEM_02")
            require(raw == reread(filename, specimen == "DEM_02"), "independent archive decoding")
            shape = crop(raw, Q(0), width)
            area = sum((b - a) * (u + v) / 2 for (a, u), (b, v) in pairwise(zip(shape.positions, shape.extension)))
            row = reference[specimen, cycle]
            require(Q(row["width_mean_mm"]) * width == area and row["source_rows"] == len(raw.positions),
                    "same archived area and profile identity")
            frames[specimen, cycle] = shape, area
            source_rows += len(raw.positions)
    require(len(frames) == len(reference) == 24 and source_rows == 43640, "full archive roster")
    return frames, source_rows


def candidates(fold, width, sites):
    items = []
    for _, raw_diameter, raw_rise, raw_fall in fold["candidate_fits"]:
        diameter, rise, fall = map(Q, (raw_diameter, raw_rise, raw_fall))
        items.append((sharp_width(sites, width, rise, fall, diameter, Q(0)), diameter, rise, fall))
    return min(items), items


def evaluate(frames, keys, sites, width, fit, error):
    rise, fall, diameter = fit
    rows = []
    worst = sharp_width(sites, width, *fit, error)
    witness = [(rise - fall) * x / 2 for x in sites]
    lower, upper = area_interval(sites, witness, width, *fit, error)
    require(upper - lower == worst, "tilted flat measurements attain the sharp width")
    for key in keys:
        shape, truth = frames[key]
        readings = [shape.at(x) for x in sites]
        interval = area_interval(sites, readings, width, *fit, error)
        core = area_interval(sites, readings, width, *fit, Q(0))
        defect = required_diameter(shape, rise, fall)
        covered = core is not None and core[0] <= truth <= core[1]
        require(defect > diameter or covered, "whole-profile membership implies robust area coverage")
        require(interval is None or interval[1] - interval[0] <= worst, "nominal interval lies within sharp width")
        rows.append({"target": key, "area_mm2": truth, "readings_mm": readings,
                     "required_tube_diameter_mm": defect, "whole_profile_compatible": defect <= diameter,
                     "nominal_bounds_mm2": interval, "nominally_covered": interval is not None and interval[0] <= truth <= interval[1],
                     "all_error_vectors_consistent": core is not None, "all_error_vectors_cover": covered})
    widths = [b - a for a, b in (r["nominal_bounds_mm2"] for r in rows if r["nominal_bounds_mm2"] is not None)]
    start, end = rows[0], rows[-1]
    delta = None
    if start["nominal_bounds_mm2"] is not None and end["nominal_bounds_mm2"] is not None:
        a, b = start["nominal_bounds_mm2"]
        c, d = end["nominal_bounds_mm2"]
        delta = [c - b, d - a]
    return {"sharp_width_mm2": worst, "sharp_mean_extension_width_mm": worst / width,
            "nominal_coverage": sum(r["nominally_covered"] for r in rows),
            "robust_coverage": sum(r["all_error_vectors_cover"] for r in rows),
            "full_profile_members": sum(r["whole_profile_compatible"] for r in rows),
            "contradictory": len(rows) - len(widths), "maximum_nominal_width_mm2": max(widths, default=None),
            "mean_nominal_width_mm2": sum(widths) / len(widths) if widths else None,
            "first_to_last": {"observed_mm2": end["area_mm2"] - start["area_mm2"], "bounds_mm2": delta}, "cases": rows}


def analyze(plan, parent, pin):
    source, benchmark, directional = parent
    width = Q(plan["resample_span_mm"])
    frames, count = read_archive(source, benchmark, width)
    center = centers(width, plan["probe_count"])
    folds = {}
    for name, old in directional["folds"].items():
        donors = list(map(tuple, old["donor_profiles"]))
        keys = sorted(map(tuple, old["target_profiles"]))
        require(not {k[0] for k in keys} & {k[0] for k in donors}, "same whole-specimen roles")
        peak_sites = tuple(map(Q, old["sites_mm"]))
        peak_fit = tuple(Q(old[k]) for k in ("rise_mm_per_mm", "fall_mm_per_mm", "tube_diameter_mm"))
        (_, diameter, rise, fall), trials = candidates(old, width, center)
        definitions = {"peak_fit_peak_sites": (peak_sites, peak_fit), "peak_fit_center_sites": (center, peak_fit),
                       "area_fit_center_sites": (center, (rise, fall, diameter))}
        designs = {}
        for label, (sites, fit) in definitions.items():
            require(all(required_diameter(frames[k][0], *fit[:2]) <= fit[2] for k in donors), "all donor shapes admitted")
            designs[label] = {"sites_mm": sites, "fit_rise_fall_diameter": fit,
                              "by_axial_error": {key: evaluate(frames, keys, sites, width, fit, Q(key))
                                                 for key in plan["axial_error_mm"]}}
        folds[name] = {"candidate_width_diameter_rise_fall": trials, "designs": designs}
    primary = folds["40_to_50_Nm"]["designs"]
    new, before = (primary[key]["by_axial_error"]["1/4"] for key in ("area_fit_center_sites", "peak_fit_peak_sites"))
    return {"version": plan["version"], "freeze_sha256": pin, "source_rows": count, "archived_profiles": len(frames),
            "folds": folds, "primary_criterion_met": new["sharp_width_mm2"] < before["sharp_width_mm2"] and new["robust_coverage"] == 8}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = load(HERE / "protocol.json")
    parent = bind(plan)
    freeze = HERE / "freeze.json"
    manifest = {"version": plan["version"], "before_first_area_optimization_and_score": True,
                "files_sha256": {path: digest(HERE / path) for path in FROZEN}}
    if args.operation == "freeze":
        save(freeze, manifest)
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(digest(freeze) == pin and load(freeze) == manifest, "external pin and unchanged area protocol required")
    out = HERE / "results"
    replay = args.operation == "replay"
    if not replay:
        out.mkdir()
    save(out / "first-attempt.json", {"exclusive": True, "freeze_sha256": pin}, replay)
    data = analyze(plan, parent, pin)
    save(out / "study.json", data, replay)
    print(json.dumps({"status": "PASS", "source_rows": data["source_rows"], "criterion": data["primary_criterion_met"],
                      "study_sha256": digest(out / "study.json")}))


if __name__ == "__main__":
    main()
