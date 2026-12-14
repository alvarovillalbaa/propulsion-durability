"""Fit and audit three-point crack-front readings on two load-schedule groups."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
from statistics import median
import sys
from typing import NamedTuple


HERE = Path(__file__).resolve().parent
FROZEN = ("README.md", "protocol.json", "run.py")


class Observed(NamedTuple):
    specimen: str
    cycle: int
    source_rows: int
    leading: Q
    deficits: tuple


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True, default=str) + "\n").encode()


def read_observations(plan, sites):
    parent = HERE.parent / plan["parent"]
    freeze = load(parent / "freeze.json")
    require(digest(parent / "freeze.json") == plan["parent_freeze_sha256"], "parent freeze pin")
    for name in ("fronts.py", "checks.py", "protocol.json"):
        require(digest(parent / name) == freeze["files_sha256"][name], f"parent input {name}")
    sys.path.insert(0, str(parent))
    from checks import interpolate, reread
    from fronts import bind, crop, read

    prior_plan = load(parent / "protocol.json")
    require(plan["dataset_doi"] == prior_plan["dataset_doi"], "matching source DOI")
    low, high = map(Q, plan["span_mm"])
    require([low, high] == prior_plan["transverse_span_mm"], "matching source span")
    records = []
    for specimen, snapshots in sorted(bind(prior_plan).items()):
        for cycle, path in sorted(snapshots.items()):
            header = specimen == "DEM_02"
            raw = read(path, header)
            curve = crop(raw, low, high)
            peak = max(curve.extension)
            probes = [curve.at(site) for site in sites]

            reference = reread(path, header)
            require(raw == reference, "independent coordinate decode")
            end_values = interpolate(reference, [low, high])
            reference_peak = max(*end_values, *(a for y, a in zip(*reference) if low < y < high))
            require(peak == reference_peak and probes == interpolate(reference, sites),
                    "independent leading extension and site interpolation")
            records.append(Observed(specimen, cycle, len(raw.positions), peak, tuple(peak - a for a in probes)))
    require(sum(rec.source_rows for rec in records) == plan["source_row_count"], "exact source row count")
    return records


def scores(records, layout):
    return [min(rec.deficits[i] for i in layout) for rec in records]


def optimize(records, layouts):
    best_key = None
    worst_ties = 0
    for layout in layouts:
        losses = scores(records, layout)
        key = (max(losses), sum(losses), layout)
        if best_key is None or key[0] < best_key[0]:
            best_key, worst_ties = key, 1
        elif key[0] == best_key[0]:
            worst_ties += 1
            best_key = min(best_key, key)
    return best_key, worst_ties


def certify(records, layouts, best_key, worst_ties):
    threshold, donor_sum, winning_layout = best_key
    full_mask = (1 << len(records)) - 1
    by_site = list(zip(*(rec.deficits for rec in records), strict=True))
    inclusive = [sum(1 << j for j, loss in enumerate(col) if loss <= threshold) for col in by_site]
    strict = [sum(1 << j for j, loss in enumerate(col) if loss < threshold) for col in by_site]
    below = attaining = 0
    tie_keys = []
    for a, b, c in layouts:
        if strict[a] | strict[b] | strict[c] == full_mask:
            below += 1
        if inclusive[a] | inclusive[b] | inclusive[c] == full_mask:
            attaining += 1
            captured_extension = sum(
                rec.leading - min(v) for rec, v in zip(
                    records, zip(by_site[a], by_site[b], by_site[c], strict=True), strict=True
                )
            )
            tie_keys.append((-captured_extension, (a, b, c)))
    require(below == 0 and attaining == worst_ties > 0, "independent strict and attaining threshold cover")
    largest_capture, winner = min(tie_keys)
    require(winner == winning_layout and sum(rec.leading for rec in records) + largest_capture == donor_sum,
            "independent secondary objective and placement tie-break")
    return {"strictly_better_layouts": below, "attaining_layouts": attaining, "eligible_layouts": len(layouts)}


def descriptive(losses):
    return {"maximum_mm": max(losses), "median_mm": median(losses), "mean_mm": sum(losses) / len(losses)}


def matched(candidate, fixed):
    comparison = Counter(
        "lower" if first < second else "higher" if first > second else "tied"
        for first, second in zip(candidate, fixed, strict=True)
    )
    return {name: comparison[name] for name in ("lower", "tied", "higher")}


def describe_fit(donors, choices, sites):
    key, ties = optimize(donors, choices)
    worst, total, layout = key
    audit = certify(donors, choices, key, ties)
    return layout, {
        "coordinates_mm": [sites[i] for i in layout], "donor_worst_mm": worst,
        "donor_mean_mm": total / len(donors), "certificate": audit,
    }


def calculate(plan, pin):
    low, high = plan["span_mm"]
    fixed = tuple(map(Q, plan["fixed_three_mm"]))
    sites = sorted(set(map(Q, range(low, high + 1, plan["candidate_grid_step_mm"]))) | set(fixed))
    fixed_indices = tuple(sites.index(pos) for pos in fixed)
    center = fixed_indices[1]
    free = list(combinations(range(len(sites)), 3))
    families = {"center_required": [layout for layout in free if center in layout], "free": free}
    records = read_observations(plan, sites)
    groups = {
        name: [rec for rec in records if rec.specimen in specimens]
        for name, specimens in plan["load_schedule_groups"].items()
    }
    require(set(groups) == {"one_step", "two_steps"}
            and len(groups["one_step"]) == 8 and len(groups["two_steps"]) == 16
            and sorted(groups["one_step"] + groups["two_steps"]) == sorted(records),
            "complete two-group holdout without split demonstrators")
    folds = []
    for donor, target in (("one_step", "two_steps"), ("two_steps", "one_step")):
        train, holdout = groups[donor], groups[target]
        base = scores(holdout, fixed_indices)
        losses = {"fixed": base, "center_only": scores(holdout, (center,))}
        fits = {}
        for name, choices in families.items():
            layout, fit = describe_fit(train, choices, sites)
            predicted = scores(holdout, layout)
            losses[name] = predicted
            fits[name] = {
                **fit,
                "matched_miss_vs_fixed": matched(predicted, base),
                "held_out_misses_above_donor_max": sum(loss > fit["donor_worst_mm"] for loss in predicted),
                "max_excess_over_donor_max_mm": max(Q(0), max(predicted) - fit["donor_worst_mm"]),
            }
        folds.append({
            "donor": donor, "target": target, "donor_snapshots": len(train), "target_snapshots": len(holdout),
            "fits": fits, "held_out_summary": {key: descriptive(vals) for key, vals in losses.items()},
            "snapshots": [
                {"specimen": rec.specimen, "cycle": rec.cycle, "leading_mm": rec.leading,
                 "miss_mm": {name: vals[i] for name, vals in losses.items()}}
                for i, rec in enumerate(holdout)
            ],
        })
    return {
        "version": plan["version"], "freeze_sha256": pin, "dataset_doi": plan["dataset_doi"],
        "parent_freeze_sha256": plan["parent_freeze_sha256"],
        "candidates_mm": sites, "fixed_sites_mm": fixed, "snapshot_count": len(records),
        "source_rows": sum(rec.source_rows for rec in records),
        "primary_improvement_in_both_directions": all(
            fold["held_out_summary"]["center_required"]["maximum_mm"] < fold["held_out_summary"]["fixed"]["maximum_mm"]
            for fold in folds
        ),
        "folds": folds,
        "all_snapshot_retrospective": {name: describe_fit(records, choices, sites)[1] for name, choices in families.items()},
    }


def freeze_payload(plan):
    return {"version": plan["version"], "before_first_layout_optimization": True,
            "files_sha256": {name: digest(HERE / name) for name in FROZEN}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = load(HERE / "protocol.json")
    freeze_path = HERE / "freeze.json"
    if args.action == "freeze":
        with freeze_path.open("xb") as stream:
            stream.write(encoded(freeze_payload(plan)))
        print(digest(freeze_path))
        return
    pin = args.freeze_sha256
    require(digest(freeze_path) == pin and load(freeze_path) == freeze_payload(plan), "external freeze and frozen files")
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
        require(dest.read_bytes() == result, "byte-identical scientific replay")
    print(json.dumps({"status": "PASS", "freeze_sha256": pin, "study_sha256": digest(dest)}))


if __name__ == "__main__":
    main()
