"""Replay the frozen placement-error study and its exact certificates."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import runpy
import sys
from typing import NamedTuple

from offsets import common_minimum, interval_minimum


HERE = Path(__file__).resolve().parent
FROZEN = ("README.md", "protocol.json", "run.py", "offsets.py")


class Profile(NamedTuple):
    specimen: str
    cycle: int
    front: tuple
    peak: Q
    bounds: tuple


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True, default=str) + "\n").encode()


def inputs(plan):
    previous = HERE.parent / plan["parent"]
    freeze = load(previous / "freeze.json")
    require(digest(previous / "freeze.json") == plan["parent_freeze_sha256"], "nominal freeze pin")
    for name in ("run.py", "protocol.json"):
        require(digest(previous / name) == freeze["files_sha256"][name], f"nominal input {name}")
    result = previous / "results/study.json"
    require(digest(result) == plan["parent_result_sha256"], "accepted nominal score pin")
    archive = load(result)
    nominal_plan = load(previous / "protocol.json")
    geometry = HERE.parent / nominal_plan["parent"]
    geo_freeze = load(geometry / "freeze.json")
    require(digest(geometry / "freeze.json") == nominal_plan["parent_freeze_sha256"], "geometry freeze pin")
    for name in ("fronts.py", "checks.py", "protocol.json"):
        require(digest(geometry / name) == geo_freeze["files_sha256"][name], f"geometry input {name}")
    return nominal_plan, archive, runpy.run_path(str(previous / "run.py")), geometry


def coordinate_profiles(geometry, span, sites, radius):
    sys.path.insert(0, str(geometry))
    from checks import interpolate, reread
    from fronts import bind, crop, read

    cohort = bind(load(geometry / "protocol.json"))
    rows = []
    count = 0
    for specimen, checkpoints in sorted(cohort.items()):
        for cycle, path in sorted(checkpoints.items()):
            header = specimen == "DEM_02"
            raw = read(path, header)
            reference = reread(path, header)
            require(raw == reference, "both source coordinate readers agree")
            count += len(raw.positions)
            front = crop(raw, *span)
            peak = max(front.extension)
            bounds = tuple(interval_minimum(front, site, radius) for site in sites)
            checks = [(site - radius, site + radius, at) for site, (_, at) in zip(sites, bounds, strict=True)]
            queries = sorted({y for triplet in checks for y in triplet})
            reference_values = dict(zip(queries, interpolate(reference, queries), strict=True))
            for (left, right, at), (minimum, _) in zip(checks, bounds, strict=True):
                inside = (x for y, x in zip(*reference, strict=True) if left < y < right)
                expected = min(reference_values[left], reference_values[right], *inside)
                require(minimum == expected == reference_values[at] and left <= at <= right,
                        "interval minimum from original knots and independent interpolation")
            rows.append(Profile(specimen, cycle, front, peak, bounds))
    return rows, count


def placement_scores(target, layout, sites, radius):
    coords = tuple(sites[i] for i in layout)
    offset_min, offset_at = common_minimum(target.front, coords, radius)
    separate = [target.bounds[i] for i in layout]
    independent = target.peak - max(a for a, _ in separate)
    common = target.peak - offset_min
    require(0 <= common <= independent, "shared offsets form a subset of independent offsets")
    return {
        "independent_miss_mm": independent,
        "independent_attaining_offsets_mm": [p - site for (_, p), site in zip(separate, coords, strict=True)],
        "common_miss_mm": common, "common_attaining_offset_mm": offset_at,
    }


def fold_scores(fold, profiles, nominal_plan, algorithms, sites, radius, layouts):
    donor = set(nominal_plan["load_schedule_groups"][fold["donor"]])
    target = set(nominal_plan["load_schedule_groups"][fold["target"]])
    donor_records = [
        algorithms["Observed"](p.specimen, p.cycle, 0, p.peak, tuple(p.peak - a for a, _ in p.bounds))
        for p in profiles if p.specimen in donor
    ]
    test = [p for p in profiles if p.specimen in target]
    require(not donor & target and len(donor_records) == fold["donor_snapshots"]
            and len(test) == fold["target_snapshots"], "same grouped roster")
    robust, fit = algorithms["describe_fit"](donor_records, layouts, sites)
    comparison = {
        "fixed": tuple(sites.index(Q(pos)) for pos in nominal_plan["fixed_three_mm"]),
        "nominal": tuple(sites.index(Q(pos)) for pos in fold["fits"]["center_required"]["coordinates_mm"]),
        "robust": robust,
    }
    rows = [{
        "specimen": p.specimen, "cycle": p.cycle,
        "arms": {name: placement_scores(p, sites_idx, sites, radius) for name, sites_idx in comparison.items()},
    } for p in test]
    if radius == 0:
        require(robust == comparison["nominal"], "zero-radius refit recovers frozen nominal layout")
        prior = {(r["specimen"], r["cycle"]): r["miss_mm"] for r in fold["snapshots"]}
        for row in rows:
            old = prior[row["specimen"], row["cycle"]]
            for name, previous_arm in (("fixed", "fixed"), ("nominal", "center_required")):
                actual = row["arms"][name]
                require(actual["independent_miss_mm"] == actual["common_miss_mm"] == Q(old[previous_arm]),
                        "zero-radius held-out score matches parent")
    return {
        "donor": fold["donor"], "target": fold["target"], "robust_donor_fit": fit,
        "coordinates_mm": {name: [sites[i] for i in layout] for name, layout in comparison.items()},
        "worst_mm": {
            name: {mode: max(r["arms"][name][f"{mode}_miss_mm"] for r in rows)
                   for mode in ("independent", "common")}
            for name in comparison
        },
        "snapshots": rows,
    }


def calculate(plan, pin):
    nominal_plan, archive, algorithms, geometry = inputs(plan)
    span = tuple(map(Q, nominal_plan["span_mm"]))
    radii = list(map(Q, plan["offset_radii_mm"]))
    require(radii == sorted(set(radii)) and radii[0] == 0, "nested radii from zero")
    biggest = max(radii)
    sites = [Q(x) for x in archive["candidates_mm"] if span[0] + biggest <= Q(x) <= span[1] - biggest]
    center = sites.index(sum(span) / 2)
    layouts = [indices for indices in combinations(range(len(sites)), 3) if center in indices]
    results = []
    for radius in radii:
        profiles, count = coordinate_profiles(geometry, span, sites, radius)
        require(count == nominal_plan["source_row_count"] and len(profiles) == archive["snapshot_count"],
                "complete source roster under every radius")
        folds = [fold_scores(f, profiles, nominal_plan, algorithms, sites, radius, layouts)
                 for f in archive["folds"]]
        if results:
            for earlier, later in zip(results[-1]["folds"], folds, strict=True):
                for first, second in zip(earlier["snapshots"], later["snapshots"], strict=True):
                    for name in ("fixed", "nominal"):
                        for mode in ("independent_miss_mm", "common_miss_mm"):
                            require(first["arms"][name][mode] <= second["arms"][name][mode],
                                    "fixed-design losses respect nested displacement sets")
        results.append({"radius_mm": radius, "folds": folds})
    primary, = [item for item in results if item["radius_mm"] == Q(plan["primary_radius_mm"])]
    reading_error = Q(plan["added_reading_error_example_mm"])
    return {
        "version": plan["version"], "freeze_sha256": pin, "parent_result_sha256": plan["parent_result_sha256"],
        "dataset_doi": archive["dataset_doi"], "snapshots": archive["snapshot_count"],
        "candidate_sites_mm": sites, "candidate_layouts_per_fold": len(layouts),
        "source_rows_per_radius": count, "results": results,
        "primary_robust_improves_independent_max_in_both_transfers": all(
            f["worst_mm"]["robust"]["independent"] < f["worst_mm"]["nominal"]["independent"]
            for f in primary["folds"]
        ),
        "primary_reading_error_example_mm": {
            "error_bound": reading_error,
            "folds": [
                {name: {mode: loss + reading_error for mode, loss in vals.items()}
                 for name, vals in f["worst_mm"].items()}
                for f in primary["folds"]
            ],
        },
    }


def freeze_payload(plan):
    return {"version": plan["version"], "before_first_offset_calculation": True,
            "files_sha256": {p: digest(HERE / p) for p in FROZEN}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = load(HERE / "protocol.json")
    freeze = HERE / "freeze.json"
    if args.action == "freeze":
        with freeze.open("xb") as stream:
            stream.write(encoded(freeze_payload(plan)))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(digest(freeze) == pin and load(freeze) == freeze_payload(plan), "external freeze and experimental files")
    out = HERE / "results"
    if args.action == "capture":
        out.mkdir()
        with (out / "first-attempt.json").open("xb") as stream:
            stream.write(encoded({"freeze_sha256": pin, "exclusive": True}))
    result = encoded(calculate(plan, pin))
    dest = out / "study.json"
    if args.action == "capture":
        with dest.open("xb") as stream:
            stream.write(result)
    else:
        require(result == dest.read_bytes(), "identical scientific replay")
    print(json.dumps({"status": "PASS", "freeze_sha256": pin, "study_sha256": digest(dest)}))


if __name__ == "__main__":
    main()
