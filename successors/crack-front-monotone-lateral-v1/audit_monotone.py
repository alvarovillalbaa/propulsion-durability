"""Reconstruct literal fronts and verify all monotone rate bounds."""

import argparse
from fractions import Fraction as Q
from itertools import combinations, pairwise

from run_monotone import CURVATURE, admit, bind, encode, need, recorded
from audit_joint import RawFront, SOURCE_AUDIT, feasible, independent_range, literal_change


def check_arm(card, fronts, dates, scale, radius, cap, increasing, factor, coefficient, bow, affine):
    pairs = list(combinations(range(len(dates)), 2))
    timing = (Q(0), Q(1)) if increasing else (Q(1), Q(0))
    elapsed = dates[-1] - dates[0]
    speed = None if factor == "unbounded" else Q(factor) * cap / elapsed
    intervals = {}
    for (i, j), row in zip(pairs, card["pair_ranges"], strict=True):
        allowance = cap if speed is None else min(cap, speed * (dates[j] - dates[i]))
        need(row["indices"] == [i, j] and Q(row["pair_travel_cap_mm"]) == allowance,
             "exact projected pair cap from elapsed cycles")
        f = fronts[i], fronts[j]
        values = []
        for v, a, b in row["extrema_mm2_and_shifts"]:
            v, a, b = Q(v), Q(a), Q(b)
            need(feasible(a, b, radius, allowance) and literal_change(f, timing, a, b) == v,
                 "literal achieved contrast at both pair extrema")
            values.append(v)
        need(tuple(values) == independent_range(f, timing, radius, allowance), "independent full continuous pair range")
        intervals[i, j] = values

    floors = []
    for pivot in range(len(dates)):
        left = {pair: values[0] for pair, values in intervals.items() if pair[1] <= pivot}
        right = {pair: -values[1] for pair, values in intervals.items() if pair[0] >= pivot}
        correction = left | right
        if any(c > 2 * coefficient * bow for c in correction.values()):
            floors.append(None)
        else:
            floors.append(max(Q(0), *(c * scale / (coefficient * (dates[j] - dates[i]))
                                      for (i, j), c in correction.items())))
    lower, upper = Q(card["lower"]), Q(card["upper"])
    need([None if f is None else Q(f) for f in card["pivot_floors"]] == floors
         and lower == min(f for f in floors if f is not None) and lower <= upper <= affine,
         "bounded drift with all possible pivots")
    need(card["exact"] is (lower == upper), "valid exact-attainment claim")

    witness = card["witness"]
    shifts = list(map(Q, witness["shifts_mm"]))
    sign = 1 if increasing else -1
    travel = [sign * (b - a) for a, b in pairwise(shifts)]
    need(len(shifts) == len(dates) and all(abs(s) <= radius for s in shifts)
         and min(travel) >= 0 and sum(travel) <= cap
         and (speed is None or all(d <= speed * (b - a) for d, (a, b) in zip(travel, pairwise(dates), strict=True))),
         "one monotone lateral path within the local and total budgets")
    corrections = list(map(Q, witness["bow_contribution_mm2"]))
    corrected = list(map(Q, witness["corrected_contrast_mm2"]))
    for f, s, bias, v in zip(fronts, shifts, corrections, corrected, strict=True):
        need(abs(bias) <= coefficient * bow and f.value(s) + bias == v, "literal bounded bow and corrected contrast")
    attained = max(abs(b - a) * scale / (coefficient * (last - first))
                   for (a, b), (first, last) in zip(pairwise(corrections), pairwise(dates), strict=True))
    pivot = witness["pivot"]
    need(attained == Q(witness["drift"]) == upper and 0 <= pivot < len(dates)
         and all(a >= b if i < pivot else a <= b for i, (a, b) in enumerate(pairwise(corrected))),
         "witness attains the upper drift without ordered reversal")
    return lower, upper


def audit(plan, scope, design, settings, geometry, prior, study, pin):
    radius = Q(scope["absolute_transverse_radius_mm"])
    edges = tuple(map(Q, design["band_edges_mm"]))
    coefficient = (edges[-1] - edges[0]) / 4
    bow = Q(settings["absolute_bow_limit_mm"])
    scale = settings["cycle_scale"]
    specimen = plan["specimen"]
    _, roster = CURVATURE.source_profiles(design)
    dates = sorted(roster[specimen])
    need(study["study"] == plan["study"] and study["freeze_sha256"] == pin and study["specimen"] == specimen
         and study["cycles"] == dates == prior["cycles"] and study["cycle_scale"] == scale
         and coefficient == Q(geometry["single_image_contrast_error_mm2_per_mm_bow"]), "original archive and units")
    coordinates = [SOURCE_AUDIT.read_coordinates(roster[specimen][date], specimen == "DEM_02") for date in dates]
    fronts = [RawFront(x, edges, radius) for x in coordinates]
    results = study["results"]
    need(set(results) == set(plan["travel_caps_mm"]), "complete travel caps")
    bounds = {}
    for label, rows in results.items():
        need(set(rows) == set(plan["directions"]), "complete directions")
        bounds[label] = {}
        for direction, row in rows.items():
            previous = prior["arms"][label][direction]
            affine = Q(row["affine_minimum"])
            need(affine == Q(previous["lower"]) == Q(previous["upper"]), "unchanged exact affine comparator")
            arms = row["local_rate_arms"]
            need(set(arms) == set(plan["local_rate_multiples"]), "complete local-rate arms")
            entries = {}
            earlier = affine
            for factor in plan["local_rate_multiples"]:
                interval = check_arm(arms[factor], fronts, dates, scale, radius, Q(label), direction == "increasing",
                                     factor, coefficient, bow, affine)
                need(interval[0] <= earlier, "nested local rate caps")
                earlier = interval[1]
                entries[factor] = interval
            bounds[label][direction] = entries
    endpoints = [p for dirs in bounds.values() for roles in dirs.values() for p in roles.values()]
    arms = len(endpoints)
    return {"status": "PASS", "archived_profiles": len(fronts), "literal_coordinate_rows": sum(len(x) for x, _ in coordinates),
            "independent_pair_ranges": arms * len(fronts) * (len(fronts) - 1) // 2,
            "verified_pivot_floors": arms * len(fronts), "literal_path_witnesses": arms,
            "exact_arms": sum(a == b for a, b in endpoints), "brackets": bounds}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    *data, freeze = bind()
    marker = admit(freeze, args.freeze_sha256)
    study = recorded(marker, args.study_sha256)
    report = audit(*data, study, args.freeze_sha256)
    print(encode(report | {"study_sha256": args.study_sha256}).decode(), end="")
