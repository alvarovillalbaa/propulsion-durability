"""Build label-blind fatigue intervals for all training-optimal weights."""

import argparse
from collections import defaultdict
from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("opole-optimal-weight-sensitivity-v1.0.1")
RECEIPT = OWNER / "docs/results/2026/12-03/opole-optimal-weight-sensitivity-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("protocol.json", "README.md", "run_optimal_intervals.py", "audit_optimal_intervals.py")

sys.path.insert(0, str(PARENT))
import rerun_sensitivity as parent
from run_optimal_sensitivity import all_axes, claim, digest, lines, need, outcome, programme, read, read_tests, rectangles, risks, stamp
from audit_optimal_sensitivity import masks_for_axis


def bind():
    plan = read(HERE / "protocol.json")
    receipt = read(RECEIPT)
    pin = plan["weight_sensitivity_receipt_sha256"]
    need(digest(RECEIPT) == pin and receipt["byte_identical_replay"]
         and receipt["status"] == receipt["independent_audit"]["status"] == "PASS", "pinned weight sensitivity proof")
    for path, expected in receipt["files_sha256"].items():
        src = OWNER / path
        need(src.is_relative_to(OWNER) and src.resolve() == src and digest(src) == expected, "confined pinned input")
    inputs, _, method = parent.bind()
    before = parent.OUT / "study.json"
    need(digest(parent.FREEZE) == receipt["freeze_sha256"] and read(parent.FREEZE) == method
         and digest(before) == receipt["study_sha256"] and read(parent.OUT / "first-attempt.json") == {
             "study": method["study"], "freeze_sha256": receipt["freeze_sha256"]}, "same exact prior capture")
    freeze = {"study": plan["study"], "weight_sensitivity_receipt_sha256": pin,
              "files_sha256": {name: digest(HERE / name) for name in FILES}}
    return inputs, read(before), freeze


def query_geometry(held_ids, train, relations, factor):
    adverse = {box for box, ratio in risks(train, relations).items() if ratio > factor}
    ordered = sorted(train, key=lambda row: (row[2], row[0]))
    queries = []
    for held in held_ids:
        items = []
        for i, _, life, event in ordered:
            if (box := relations.get((i, held))) is not None:
                items.append((box, True, life))
            if event and (box := relations.get((held, i))) is not None:
                items.append((box, False, factor * life))
        queries.append(items)
    return adverse, queries


def families(held_ids, train, relations, factor):
    adverse, queries = query_geometry(held_ids, train, relations, factor)
    boxes = adverse | {box for items in queries for box, _, _ in items}
    (_, xr, xs), (_, yr, ys) = all_axes(boxes)
    full = (1 << len(ys)) - 1
    legal = [full ^ blocked for blocked in stamp(adverse, xr, yr, len(xs))]
    result = []
    for items in queries:
        lower = sum(1 << i for i, (_, lo, _) in enumerate(items) if lo)
        upper = ((1 << len(items)) - 1) ^ lower
        x = masks_for_axis(items, xr, len(xs), 0)
        y = masks_for_axis(items, yr, len(ys), 1)
        seen = set()
        for xmask, valid in zip(x, legal, strict=True):
            while valid:
                bit = valid & -valid
                valid ^= bit
                active = xmask & y[bit.bit_length() - 1]
                lo, hi = active & lower, active & upper
                seen.add((lo.bit_length() - 1, (hi & -hi).bit_length() - 1))
        result.append({(items[lo][2] if lo >= 0 else None, items[hi][2] if hi >= 0 else None) for lo, hi in seen})
    return result, sum(v.bit_count() for v in legal)


def lower_key(value):
    return (value is not None, value or 0)


def upper_key(value):
    return (value is None, value or 0)


def interval_key(pair):
    return lower_key(pair[0]), upper_key(pair[1])


def write_interval(pair):
    return [str(v) if v is not None else None for v in pair] if pair is not None else None


def sets(intervals):
    need(bool(intervals), "an admitted family is nonempty")
    ordered = sorted(intervals, key=interval_key)
    merged = []
    strongest_lower = max((lo for lo, _ in ordered), key=lower_key)
    strongest_upper = min((hi for _, hi in ordered), key=upper_key)
    overlap = ((strongest_lower, strongest_upper) if strongest_lower is None or strongest_upper is None
               or strongest_lower <= strongest_upper else None)
    all_finite = True
    for lo, hi in ordered:
        need(lo is None or hi is None or 0 < lo <= hi, "each single-fit life interval is feasible")
        all_finite &= lo is not None and hi is not None
        if merged and (lo is None or merged[-1][1] is None or lo <= merged[-1][1]):
            merged[-1] = merged[-1][0], max(merged[-1][1], hi, key=upper_key)
        else:
            merged.append((lo, hi))
    return ordered, merged, (merged[0][0], merged[-1][1]), overlap, all_finite


def candidate_state(interval, factor, n, event):
    lo, hi = interval
    point_squared = factor * n**2
    excluded = (event and lo is not None and point_squared < lo**2) or (hi is not None and hi**2 < point_squared)
    return outcome(event, lo is not None, hi is not None, excluded)


def score_row(row, intervals, prior, selected, factor):
    i, _, n, event = row
    ordered, union, envelope, intersection, all_finite = sets(intervals)
    states = sorted({candidate_state(pair, factor, n, event) for pair in ordered})
    need(prior["row"] == selected["row"] == i and prior["event"] == event and states == prior["possible"],
         "same confirmed support and coverage across all weights")
    low, high = (selected[key] for key in ("lower_anchor", "upper_anchor"))
    chosen = (Q(low[1]) if low is not None else None, factor * Q(high[1]) if high is not None else None)
    need(chosen in intervals and candidate_state(chosen, factor, n, event) == prior["chosen"],
         "exact archived single-fit interval and scoring")
    admits = lambda pair: pair is not None and candidate_state(pair, factor, n, event) not in (
        "two_sided_excluded", "one_sided_excluded", "bounded_excluded")
    return {"row": i, "event": event, "cycles": str(n), "single_fit_intervals": list(map(write_interval, ordered)),
            "chosen": write_interval(chosen), "union": list(map(write_interval, union)), "envelope": write_interval(envelope),
            "intersection": write_interval(intersection), "finite_for_all": all_finite,
            "chosen_admits": admits(chosen), "union_admits": any(map(admits, union)),
            "envelope_admits": admits(envelope), "intersection_admits": admits(intersection)}


def summarize(folds):
    result = {}
    for material, programmes in folds.items():
        rows = [row for fold in programmes.values() for row in fold["rows"]]
        failures = [r for r in rows if r["event"]]
        stops = [r for r in rows if not r["event"]]
        supported = [r for r in failures if r["finite_for_all"]]
        agreement = [r for r in supported if r["intersection"] is not None]
        width = lambda card: Q(card[1]) / Q(card[0])
        expansion = sorted(width(r["envelope"]) / width(r["chosen"]) for r in supported)
        result[material] = {
            "failures": len(failures), "runouts": len(stops),
            "finite_envelopes": len(supported), "finite_envelopes_admitting": sum(r["envelope_admits"] for r in supported),
            "chosen_admitting_on_finite_envelopes": sum(r["chosen_admits"] for r in supported),
            "agreement_intervals": len(agreement), "agreement_admitting": sum(r["intersection_admits"] for r in agreement),
            "chosen_admitting_on_agreement": sum(r["chosen_admits"] for r in agreement),
            "empty_intersections_on_finite_envelopes": len(supported) - len(agreement),
            "disconnected_unions": sum(len(r["union"]) > 1 for r in failures),
            "hull_only_failure_admissions": sum(r["envelope_admits"] and not r["union_admits"] for r in failures),
            "runouts_excluded_by_every_optimum": sum(not r["envelope_admits"] for r in stops),
            "envelope_to_chosen_width_ratio_median": str((expansion[(len(expansion)-1)//2] + expansion[len(expansion)//2]) / 2)
            if expansion else None,
            "envelope_to_chosen_width_ratio_max": str(expansion[-1]) if expansion else None,
        }
    return result


def evaluate(inputs, past, marker):
    prior, original, source, archived = inputs
    zero = Q(original["axial_zero_band_MPa"])
    folds = {}
    for material, rows in read_tests(source, original["sheets"]):
        relations = rectangles({i: lines(stress, zero) for i, stress, _, _ in rows})
        grouped = defaultdict(list)
        for row in rows:
            grouped[programme(prior, row[1], zero)].append(row)
        need(grouped.keys() == past["folds"][material].keys() == archived["folds"][material].keys(),
             "same programme holdouts")
        folds[material] = {}
        for name, held in sorted(grouped.items()):
            train = [row for key, group in grouped.items() if key != name for row in group]
            verified = past["folds"][material][name]
            chosen = archived["folds"][material][name]["roles"]["separate"]
            factor = Q(verified["factor_squared"])
            intervals, cells = families([h[0] for h in held], train, relations, factor)
            folds[material][name] = {
                "factor_squared": str(factor), "cells": cells,
                "rows": [score_row(h, family, old, selected, factor) for h, family, old, selected in
                         zip(held, intervals, verified["tests"], chosen["heldouts"], strict=True)],
            }
    return marker | {"coordinate": "cycles_times_sqrt_factor_squared", "folds": folds, "summary": summarize(folds)}


def main():
    from rerun_sensitivity import encoded

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh exact interval family study")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(digest(FREEZE) == args.freeze_sha256 and read(FREEZE) == method, "pinned exact interval family method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, study = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        payload = encoded(evaluate(*inputs, marker))
        with study.open("xb") as stream:
            stream.write(payload)
        print(digest(study))
        return
    need(read(first) == marker and digest(study) == args.study_sha256, "pinned exact interval family result")
    if args.action == "replay":
        need(encoded(evaluate(*inputs, marker)) == study.read_bytes(), "byte-identical exact interval family replay")
        print(args.study_sha256)
    else:
        from audit_optimal_intervals import audit
        sys.stdout.buffer.write(encoded(audit(*inputs, read(study), marker) | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
