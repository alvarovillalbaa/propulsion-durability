"""Audit the two orientation-free cuts and the literal attaining history."""

import argparse
from fractions import Fraction as Q
from itertools import pairwise

from run_speed import CURVATURE, admit, bind, encode, need, recorded
from audit_joint import RawFront, SOURCE_AUDIT, feasible, independent_range, literal_change


def check_pair(card, fs, radius, cap):
    need(set(card) == {"increasing", "decreasing"}, "both directions occupy the full pair box")
    verified = {}
    for direction, data in card.items():
        times = (Q(0), Q(1)) if direction == "increasing" else (Q(1), Q(0))
        coords = [list(map(Q, row)) for row in data]
        for value, s, w in coords:
            need(feasible(s, w, radius, cap) and literal_change(fs, times, s, w) == value,
                 "literal pair extremum in its projected box")
        verified[direction] = tuple(row[0] for row in coords)
        need(verified[direction] == independent_range(fs, times, radius, cap), "independent exact pair extrema")
    return min(r[0] for r in verified.values()), max(r[1] for r in verified.values())


def audit(plan, scope, design, settings, geometry, prior, result, pin):
    specimen = plan["specimen"]
    _, roster = CURVATURE.source_profiles(design)
    dates = sorted(roster[specimen])
    radius, bow = Q(scope["absolute_transverse_radius_mm"]), Q(settings["absolute_bow_limit_mm"])
    edges = tuple(map(Q, design["band_edges_mm"]))
    coefficient = (edges[-1] - edges[0]) / 4
    unit = plan["rate_cycle_unit"]
    need(result["study"] == plan["study"] and result["freeze_sha256"] == pin and result["specimen"] == specimen
         and result["cycles"] == dates == prior["cycles"] and result["rate_cycle_unit"] == unit
         and Q(result["absolute_shift_radius_mm"]) == radius and Q(result["inherited_absolute_bow_limit_mm"]) == bow
         and Q(geometry["single_image_contrast_error_mm2_per_mm_bow"]) == coefficient, "same chronology and units")
    coords = [SOURCE_AUDIT.read_coordinates(roster[specimen][c], specimen == "DEM_02") for c in dates]
    fronts = [RawFront(x, edges, radius) for x in coords]

    forced, critical = result["forced_advance"], result["critical_pair"]
    need(forced["cycles"] == plan["forced_advance_cycles"] and critical["cycles"] == plan["binding_pair_cycles"]
         and Q(forced["travel_cap_mm"]) == 2 * radius, "registered adjacent cuts over the full shift box")
    a, b = map(dates.index, forced["cycles"])
    i, j = map(dates.index, critical["cycles"])
    need(a + 1 == b == i == j - 1, "advance precedes the critical pair")
    advance_min, _ = check_pair(forced["extrema"], (fronts[a], fronts[b]), radius, 2 * radius)
    lo, hi = map(Q, critical["first_nonnegative_travel_bracket_mm"])
    tolerance, cap = (Q(plan[key]) for key in ("pair_travel_resolution_mm", "initial_pair_travel_upper_mm"))
    need(0 <= lo < hi <= cap and hi - lo <= tolerance, "valid critical pair displacement bracket")
    _, strict_fall = check_pair(critical["lower_cap_extrema"], (fronts[i], fronts[j]), radius, lo)
    _, nonnegative = check_pair(critical["upper_cap_extrema"], (fronts[i], fronts[j]), radius, hi)
    need(advance_min > 0 and strict_fall < 0 <= nonnegative, "strict advance then fall excludes every valley at the lower cap")

    witness = result["witness"]
    shifts = list(map(Q, witness["lateral_shifts_mm"]))
    contrasts = list(map(Q, witness["contrast_mm2"]))
    constant = Q(witness["constant_bow_contribution_mm2"])
    need(len(shifts) == 8 and all(abs(s) <= radius for s in shifts) and abs(constant) <= coefficient * bow,
         "full witness inside the absolute shift and bow boxes")
    need(contrasts == [front.value(s) + constant for front, s in zip(fronts, shifts, strict=True)],
         "literal full-image contrasts with one constant bow")
    pivot = witness["pivot"]
    need(0 <= pivot <= a and all(y <= x if k < pivot else x <= y for k, (x, y) in enumerate(pairwise(contrasts))),
         "all eight images admit the claimed valley")

    if result["witness_source"] == "pair extremum extension":
        need(all(s == shifts[i] for s in shifts[:i]) and all(s == shifts[j] for s in shifts[j+1:]),
             "lateral travel confined to the critical pair")
        allowed = []
        for direction, rows in critical["upper_cap_extrema"].items():
            value, s, w = map(Q, rows[1])
            if value >= 0:
                allowed.append((s, s + w) if direction == "increasing" else (s + w, s))
        need((shifts[i], shifts[j]) in allowed, "whole witness extends an attained pair maximum")
    else:
        prior_path = prior["results"][str(cap)]["decreasing"]["local_rate_arms"]["unbounded"]["witness"]
        need(result["witness_source"] == "inherited unrestricted witness" and shifts == list(map(Q, prior_path["shifts_mm"])),
             "literal inherited fallback")
    steps = [abs(y - x) for x, y in pairwise(shifts)]
    travel = sum(steps)
    peak = max(c * unit / (y - x) for c, (x, y) in zip(steps, pairwise(dates), strict=True))
    scale = Q(unit, dates[j] - dates[i])
    travel_bound = list(map(Q, result["minimum_total_variation_enclosure_mm"]))
    rate_bound = list(map(Q, result["minimum_peak_rate_enclosure_mm_per_cycle_unit"]))
    need(lo < travel <= cap and lo * scale < peak
         and travel == Q(witness["absolute_variation_mm"]) and peak == Q(witness["peak_rate_mm_per_cycle_unit"])
         and travel_bound == [lo, travel] and rate_bound == [lo * scale, peak], "complete variation and peak rate bounds")
    need(result["meets_resolution"] is (travel - lo <= tolerance and peak - lo * scale <= scale * tolerance),
         "declared numerical resolution for both bounds")
    return {"status": "PASS", "archived_profiles": len(fronts), "literal_coordinate_rows": sum(len(x) for x, _ in coords),
            "pair_direction_domains_independently_checked": 6, "literal_witness_contrasts": len(shifts),
            "advance_floor_mm2": advance_min, "critical_pair_fall_ceiling_mm2_at_lower": strict_fall,
            "total_variation_enclosure_mm": travel_bound, "rate_enclosure_mm_per_cycle_unit": rate_bound}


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
