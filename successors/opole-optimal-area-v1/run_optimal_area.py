"""Measure life-envelope sensitivity to exact planar coefficient area."""

import argparse
from collections import defaultdict
from fractions import Fraction as Q
from itertools import pairwise
from math import lcm
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("opole-optimal-intervals-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/opole-optimal-intervals-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"

sys.path.insert(0, str(PARENT))
import run_optimal_intervals as parent
from run_optimal_intervals import all_axes, claim, digest, lower_key, masks_for_axis, need, read, stamp, upper_key, write_interval
from rerun_sensitivity import encoded


def bind():
    plan = read(HERE / "protocol.json")
    proof = read(RECEIPT)
    pin = plan["intervals_receipt_sha256"]
    need(digest(RECEIPT) == pin and proof["byte_identical_replay"]
         and proof["status"] == proof["independent_audit"]["status"] == "PASS", "pinned interval-family receipt")
    for relative, expected in proof["files_sha256"].items():
        path = OWNER / relative
        need(path.resolve() == path and path.is_relative_to(OWNER) and digest(path) == expected, "confined verified input")
    inputs, sensitivity, frozen = parent.bind()
    before = PARENT / "results/study.json"
    need(digest(parent.FREEZE) == proof["freeze_sha256"] and read(parent.FREEZE) == frozen
         and digest(before) == proof["study_sha256"], "same exact prior capture")
    files = ("protocol.json", "README.md", "run_optimal_area.py", "audit_optimal_area.py")
    method = {"study": plan["study"], "intervals_receipt_sha256": pin,
              "files_sha256": {name: digest(HERE / name) for name in files}}
    return inputs, sensitivity, read(before), tuple(map(Q, plan["tail_limits"])), method


def bits(mask):
    while mask:
        bit = mask & -mask
        mask -= bit
        yield bit.bit_length() - 1


def open_widths(knots):
    scale = lcm(*(k.denominator for k in knots))
    marks = [int(k * scale) for k in knots]
    return {2 * i + 1: b - a for i, (a, b) in enumerate(pairwise(marks))}, scale


def area_families(held_ids, train, relations, factor):
    adverse, queries = parent.query_geometry(held_ids, train, relations, factor)
    boxes = adverse | {box for items in queries for box, _, _ in items}
    (xk, xr, xs), (yk, yr, ys) = all_axes(boxes)
    x_width, x_scale = open_widths(xk)
    y_width, y_scale = open_widths(yk)
    full = (1 << len(ys)) - 1
    legal = [full ^ blocked for blocked in stamp(adverse, xr, yr, len(xs))]
    area_cells = [(x, y, wx * y_width[y]) for x, wx in x_width.items() for y in bits(legal[x]) if y in y_width]
    total = sum(size for _, _, size in area_cells)
    families = []
    for items in queries:
        lower = sum(1 << i for i, (_, is_lower, _) in enumerate(items) if is_lower)
        upper = ((1 << len(items)) - 1) ^ lower
        x_masks = masks_for_axis(items, xr, len(xs), 0)
        y_masks = masks_for_axis(items, yr, len(ys), 1)
        mass = defaultdict(int)
        seen = set()
        for x, valid in enumerate(legal):
            for y in bits(valid):
                active = x_masks[x] & y_masks[y]
                lo, hi = active & lower, active & upper
                pair = (items[lo.bit_length() - 1][2] if lo else None,
                        items[(hi & -hi).bit_length() - 1][2] if hi else None)
                seen.add(pair)
                if x in x_width and y in y_width:
                    mass[pair] += x_width[x] * y_width[y]
        need(sum(mass.values()) == total, "partition conserves optimal area")
        families.append((seen, mass))
    return families, Q(total, x_scale * y_scale), total, len(area_cells), sum(m.bit_count() for m in legal)


def ppm(value):
    scaled = value * 10**6
    return [scaled.numerator // scaled.denominator, -(-scaled.numerator // scaled.denominator)]


def endpoint(mass, column, total, tail):
    weights = defaultdict(int)
    for pair, area in mass.items():
        weights[pair[column]] += area
    ordered = sorted(weights, key=upper_key if column else lower_key, reverse=bool(column))
    removed = 0
    for value in ordered:
        if removed + weights[value] > tail * total:
            return value
        removed += weights[value]
    raise ValueError("tail left no endpoint")


def encloses(envelope, pair):
    return lower_key(envelope[0]) <= lower_key(pair[0]) and upper_key(envelope[1]) >= upper_key(pair[1])


def compatible(pair, metric, event):
    lo, hi = pair
    return (not event or lo is None or lo**2 <= metric) and (hi is None or metric <= hi**2)


def score(old, mass, factor, total, tails):
    retained = {"row": old["row"], "event": old["event"], "prior_finite": old["finite_for_all"],
                "prior_admits": old["envelope_admits"], "envelopes": {}}
    if not total:
        return retained
    intervals = [(tail, (endpoint(mass, 0, total, tail), endpoint(mass, 1, total, tail))) for tail in tails]
    metric = factor * Q(old["cycles"])**2
    prior = tuple(Q(v) if v is not None else None for v in old["envelope"])
    retained["legacy_pair_count"] = len(old["single_fit_intervals"])
    retained["positive_area_pair_count"] = len(mass)
    retained["two_sided_area_ppm"] = ppm(Q(sum(v for (lo, hi), v in mass.items() if lo is not None and hi is not None), total))
    retained["compatible_area_ppm"] = ppm(Q(sum(v for pair, v in mass.items() if compatible(pair, metric, old["event"])), total))
    for tail, interval in intervals:
        lo, hi = interval
        kept = sum(value for pair, value in mass.items() if encloses(interval, pair))
        need(kept >= (1 - 2 * tail) * total and encloses(prior, interval)
             and (lo is None or hi is None or 0 < lo <= hi), "nested valid area envelope meets retained area floor")
        retained["envelopes"][str(1 - 2 * tail)] = {
            "interval": write_interval(interval), "enclosed_fit_area_ppm": ppm(Q(kept, total)),
            "admits": compatible(interval, metric, old["event"]), "finite": lo is not None and hi is not None,
            "legacy_width_over_new_width": str((prior[1] / prior[0]) / (hi / lo))
            if old["finite_for_all"] and lo is not None and hi is not None else None,
        }
    return retained


def summarize(folds, tails):
    summary = {}
    for material, programs in folds.items():
        rows = [r for f in programs.values() for r in f["rows"]]
        summary[material] = {"programmes": len(programs), "zero_area_programmes": sum(f["positive_area_cells"] == 0 for f in programs.values()),
                             "failures": sum(r["event"] for r in rows), "runouts": sum(not r["event"] for r in rows), "retention": {}}
        for tail in tails:
            tag = str(1 - 2 * tail)
            eligible = [r for r in rows if r["envelopes"]]
            failures = [r for r in eligible if r["event"]]
            finite = [r for r in failures if r["envelopes"][tag]["finite"]]
            common = [r for r in finite if r["prior_finite"]]
            ratios = sorted(Q(r["envelopes"][tag]["legacy_width_over_new_width"]) for r in common)
            median = (ratios[(len(ratios)-1)//2] + ratios[len(ratios)//2]) / 2 if ratios else None
            summary[material]["retention"][tag] = {
                "scored_failures": len(failures), "finite_failures": len(finite),
                "finite_admissions": sum(r["envelopes"][tag]["admits"] for r in finite),
                "common_finite_failures": len(common),
                "legacy_admissions_on_common": sum(r["prior_admits"] for r in common),
                "admissions_on_common": sum(r["envelopes"][tag]["admits"] for r in common),
                "median_width_reduction_on_common": str(median) if median is not None else None,
                "max_width_reduction_on_common": str(ratios[-1]) if ratios else None,
                "runouts_excluded": sum(not r["event"] and not r["envelopes"][tag]["admits"] for r in eligible),
                "legacy_runouts_excluded_on_evaluated": sum(not r["event"] and not r["prior_admits"] for r in eligible),
            }
    return summary


def evaluate(inputs, sensitivity, previous, tails, marker):
    prior, original, source, _ = inputs
    zero = Q(original["axial_zero_band_MPa"])
    folds = {}
    for material, rows in parent.read_tests(source, original["sheets"]):
        relations = parent.rectangles({i: parent.lines(stress, zero) for i, stress, _, _ in rows})
        groups = defaultdict(list)
        for row in rows:
            groups[parent.programme(prior, row[1], zero)].append(row)
        need(groups.keys() == previous["folds"][material].keys(), "same whole-programme holdouts")
        folds[material] = {}
        for name, held in sorted(groups.items()):
            old = previous["folds"][material][name]
            train = [row for key, group in groups.items() if key != name for row in group]
            factor = Q(sensitivity["folds"][material][name]["factor_squared"])
            families, fraction, total, count, cells = area_families([r[0] for r in held], train, relations, factor)
            need(factor == Q(old["factor_squared"]) and cells == old["cells"], "same exact optimal fit set")
            scored = []
            for test, record, (family, mass) in zip(held, old["rows"], families, strict=True):
                need(test[0] == record["row"] and test[2] == Q(record["cycles"]) and test[3] == record["event"]
                     and {tuple(write_interval(pair)) for pair in family} == {tuple(p) for p in record["single_fit_intervals"]},
                     "same tests and full family, including boundary-only anchors")
                scored.append(score(record, mass, factor, total, tails))
            folds[material][name] = {"optimal_area_ppm_of_unit_square": ppm(fraction), "positive_area_cells": count, "rows": scored}
    return marker | {"coordinate": previous["coordinate"], "folds": folds, "summary": summarize(folds, tails)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh exact area study")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(digest(FREEZE) == args.freeze_sha256 and read(FREEZE) == method, "pinned exact area method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, study = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        with study.open("xb") as stream:
            stream.write(encoded(evaluate(*inputs, marker)))
        print(digest(study))
        return
    need(read(first) == marker and digest(study) == args.study_sha256, "pinned exact area result")
    if args.action == "replay":
        need(encoded(evaluate(*inputs, marker)) == study.read_bytes(), "byte-identical exact area replay")
        print(args.study_sha256)
    else:
        from audit_optimal_area import audit
        sys.stdout.buffer.write(encoded(audit(*inputs, read(study), marker) | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
