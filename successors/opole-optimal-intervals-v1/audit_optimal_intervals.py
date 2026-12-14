"""Verify paired life anchors and exact interval sets from literal source rows."""

from collections import defaultdict
from fractions import Fraction as Q
from itertools import pairwise, product

from audit_optimal_sensitivity import training_boxes
from audit_program_transfer import literal_programme, raw_rows
from audit_separate_weights import dominance_region, literal_point
from run_optimal_intervals import need, summarize


def stored(value):
    return tuple(Q(v) if v is not None else None for v in value) if value is not None else None


def paint(ordered, x, legal):
    painted = {}
    for lo, hi, ymask, value in ordered:
        if lo <= x <= hi and (hits := ymask & legal):
            painted[value] = painted.get(value, 0) | hits
            legal ^= hits
            if not legal:
                break
    if legal:
        painted[None] = legal
    return painted


def independent_pairs(held_ids, train, relations, factor):
    adverse = training_boxes(train, relations, factor)
    queries = []
    for h in held_ids:
        lower = [(relations[s, h], life) for s, (_, life, _) in train.items() if (s, h) in relations]
        upper = [(relations[h, s], life * factor) for s, (_, life, event) in train.items() if event and (h, s) in relations]
        queries.append((lower, upper))
    boxes = adverse | {box for groups in queries for group in groups for box, _ in group}
    ranks = [{v: i * 2 for i, v in enumerate(sorted({Q(0), Q(1), *(k for box in boxes for k in box[j])}))}
             for j in (0, 1)]
    xr, yr = ranks
    legal = [(1 << (2 * len(yr) - 1)) - 1] * (2 * len(xr) - 1)

    def rectangle(box):
        (a, b), (c, d) = box
        x0, x1, y0, y1 = xr[a], xr[b], yr[c], yr[d]
        return x0, x1, (1 << (y1 + 1)) - (1 << y0)

    for box in adverse:
        x0, x1, ys = rectangle(box)
        for i in range(x0, x1 + 1):
            legal[i] &= ~ys
    active = [(i, mask) for i, mask in enumerate(legal) if mask]
    families = []
    for lower, upper in queries:
        high_first = sorted(((*rectangle(box), n) for box, n in lower), key=lambda item: -item[-1])
        low_first = sorted(((*rectangle(box), n) for box, n in upper), key=lambda item: item[-1])
        found = set()
        for i, admissible in active:
            a, b = paint(high_first, i, admissible), paint(low_first, i, admissible)
            for (lo, ys), (hi, zs) in product(a.items(), b.items()):
                if ys & zs:
                    found.add((lo, hi))
        families.append(found)
    return families, sum(mask.bit_count() for _, mask in active)


def inside(pair, p):
    return pair is not None and (pair[0] is None or pair[0] <= p) and (pair[1] is None or p <= pair[1])


def validate_sets(family, row):
    union = [stored(pair) for pair in row["union"]]
    envelope, intersection = (stored(row[key]) for key in ("envelope", "intersection"))
    need(union and all(lo is None or hi is None or lo <= hi for lo, hi in union)
         and envelope == (union[0][0], union[-1][1]) and all(
        a[1] is not None and b[0] is not None and a[1] < b[0] for a, b in pairwise(union)),
        "ordered disjoint union and its minimal enclosing interval")
    ends = sorted({v for pair in [*family, *union, envelope, intersection] if pair is not None for v in pair if v is not None})
    probes = [*ends, *((a+b)/2 for a, b in pairwise(ends))]
    probes.extend((ends[0] - 1, ends[-1] + 1) if ends else (Q(0),))
    for x in probes:
        admitted = [inside(pair, x) for pair in family]
        need(any(admitted) == any(inside(part, x) for part in union)
             and all(admitted) == inside(intersection, x)
             and (not any(admitted) or inside(envelope, x)), "exact union, hull and intersection throughout endpoint strata")
    need(row["finite_for_all"] == all(lo is not None and hi is not None for lo, hi in family), "all-optima support")
    return len(probes)


def direct_chosen(stress, train, factor, weights, zero):
    point = literal_point(stress, zero, weights)
    lows, highs = [], []
    for other, life, event in train.values():
        comparison = literal_point(other, zero, weights)
        if all(a >= b for a, b in zip(comparison, point, strict=True)):
            lows.append(life)
        if event and all(a <= b for a, b in zip(comparison, point, strict=True)):
            highs.append(factor * life)
    return max(lows, default=None), min(highs, default=None)


def compatible(pair, metric, event):
    if pair is None:
        return False
    lo, hi = pair
    return (not event or lo is None or lo**2 <= metric) and (hi is None or metric <= hi**2)


def audit(inputs, past, saved, marker):
    prior, original, source, archived = inputs
    need(all(saved[k] == v for k, v in marker.items()) and saved["coordinate"] == "cycles_times_sqrt_factor_squared",
         "same normalized interval capture")
    literal = raw_rows(source)
    need(literal.keys() == saved["folds"].keys(), "complete materials")
    zero = Q(original["axial_zero_band_MPa"])
    cells = instances = probes = visits = stops = 0
    for material, rows in literal.items():
        groups = defaultdict(dict)
        for i, row in rows.items():
            groups[literal_programme(row[0], zero, prior)][i] = row
        need(groups.keys() == saved["folds"][material].keys(), "same holdout programs")
        relations = {(i, j): box for i, j in product(rows, repeat=2)
                     if (box := dominance_region(rows[i][0], rows[j][0], zero)) is not None}
        for name, held in groups.items():
            train = {i: row for i, row in rows.items() if i not in held}
            control = past["folds"][material][name]
            weights = tuple(map(Q, archived["folds"][material][name]["weights"]))
            factor = Q(control["factor_squared"])
            record = saved["folds"][material][name]
            families, checked = independent_pairs(held, train, relations, factor)
            need(checked == record["cells"] and factor == Q(record["factor_squared"]), "all optimal cells reconstructed")
            for (i, (stress, n, event)), family, row in zip(held.items(), families, record["rows"], strict=True):
                need(row["row"] == i and Q(row["cycles"]) == n and row["event"] == event, "same source test and stop")
                need(len(row["single_fit_intervals"]) == len(family)
                     and {stored(pair) for pair in row["single_fit_intervals"]} == family, "complete exact paired life intervals")
                need(stored(row["chosen"]) == direct_chosen(stress, train, factor, weights, zero),
                     "literal archived single-fit interval")
                probes += validate_sets(family, row)
                metric = factor * n**2
                need(row["chosen_admits"] == compatible(stored(row["chosen"]), metric, event)
                     and row["union_admits"] == any(compatible(pair, metric, event) for pair in family)
                     and row["envelope_admits"] == compatible(stored(row["envelope"]), metric, event)
                     and row["intersection_admits"] == (row["intersection"] is not None
                                                         and all(compatible(pair, metric, event) for pair in family)),
                     "exact observed point containment and runout scoring")
                instances += len(family)
                stops += not event
                visits += 1
            cells += checked
    need((visits, stops) == (300, 14) and summarize(saved["folds"]) == saved["summary"], "same full scorecard")
    return {"status": "PASS", "literal_source_rows": visits, "runouts": stops, "admitted_coefficient_cells": cells,
            "distinct_single_fit_intervals_checked": instances, "endpoint_partition_checks": probes}
