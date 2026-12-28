"""Verify all translated-strip extrema and exact graph radius certificates."""

import argparse
from bisect import bisect_left, bisect_right
from collections import Counter
from fractions import Fraction as Q
from itertools import pairwise

from run_robust import COMMON, INDEPENDENT, ROSTER, admit, bind, encode, frames, need, recorded
from audit_shared import audit as audit_radii, read_rates, literal_rows
from shared import Chain


def extreme_candidates(curve, lo, hi):
    begin, end = bisect_left(curve.positions, lo), bisect_right(curve.positions, hi)
    return [curve.at(lo), curve.at(hi), *curve.extension[begin:end]]


def pair_bounds(a, b, strip, radius, common):
    lo, hi = strip
    if common:
        points = {lo - radius, hi + radius}
        points.update(x for c in (a, b) for x in c.positions if lo - radius <= x <= hi + radius)
        values = [b.at(x) - a.at(x) for x in points]
        return (min(values), max(values)), len(points)

    points = {lo, hi}
    for c in (a, b):
        for x in c.positions:
            points.update(y for y in (x - radius, x + radius) if lo <= y <= hi)
    minima, maxima = [], []
    for y in points:
        first = extreme_candidates(a, y - radius, y + radius)
        second = extreme_candidates(b, y - radius, y + radius)
        minima.append(min(second) - max(first))
        maxima.append(max(second) - min(first))
    return (min(minima), max(maxima)), len(points)


def literal_geometry(specimens, saved, strip, edge, radius, common, counts):
    groups = {}
    need(set(saved) == set(specimens), "full translated geometry roster")
    for name, curves in specimens.items():
        row = saved[name]
        lows, highs = strip[0] - radius, strip[1] + radius
        need(all(c.positions[0] <= lows < highs <= c.positions[-1] for c in curves), "supported strip")
        clearances = tuple(edge - max(extreme_candidates(c, lows, highs)) for c in curves)
        need(encode(clearances) == encode(row["clearances_mm"]), "exact edge clearance across translations")
        spans = tuple(b - a for a, b in pairwise(ROSTER[name]))
        bounds = []
        for n, (a, b), interval in zip(spans, pairwise(curves), row["intervals"], strict=True):
            (low, high), size = pair_bounds(a, b, strip, radius, common)
            bounds.append((low / n, high / n))
            need(encode(bounds[-1]) == encode(interval["rate_range_mm_per_cycle"])
                 and interval["event_coordinates"] == size, "exact translated rate extrema")
            for value, witness in zip((low, high), interval["extrema"], strict=True):
                x, y = map(Q, witness["source_y_mm"])
                nominal = Q(witness["nominal_y_mm"])
                need(strip[0] <= nominal <= strip[1] and abs(x-nominal) <= radius and abs(y-nominal) <= radius
                     and (not common or x == y) and b.at(y) - a.at(x) == value, "admissible attaining translations")
            counts["transverse_event_coordinates"] += size
            counts["transverse_extrema"] += 2
        groups[name] = Chain(tuple(bounds), spans, clearances)
    return groups


def contained(inner, outer):
    return all(a <= c <= d <= b for (a, b), (c, d) in zip(outer.observed, inner.observed, strict=True)) and all(
        c >= d for c, d in zip(inner.clearances, outer.clearances, strict=True))


def audit(args, marker, saved):
    radii, inputs, original_strip, predecessor = args
    specimens = frames(inputs, literal_rows)
    rates, centers, width, rows = read_rates(inputs[2])
    strip = tuple(map(Q, original_strip["nominal_strip_mm"]))
    edge = Q(inputs[1]["reinforcement_front_extension_mm"])
    need(all(saved[k] == v for k, v in marker.items())
         and encode(ROSTER) == encode(saved["roster"])
         and encode(centers) == encode(saved["energy_centers_J_m2"])
         and tuple(map(Q, saved["nominal_strip_mm"])) == strip
         and set(saved["transverse_cases"]) == set(map(str, radii)), "full frozen study identity")
    counts = Counter()
    previous = {}
    for radius in radii:
        case = saved["transverse_cases"][str(radius)]
        need(set(case) == ({COMMON, INDEPENDENT} if radius else {COMMON}), "registered shift models")
        for mode in (COMMON, INDEPENDENT) if radius else (COMMON,):
            panel = case[mode]
            common = mode == COMMON
            model = literal_geometry(specimens, panel["observations"], strip, edge, radius, common, counts)
            if radius == 0:
                need(encode(panel["arms"]) == encode(predecessor["arms"]), "complete zero-radius parity")
                previous[INDEPENDENT] = model
            else:
                need(all(contained(previous[mode][k], g) for k, g in model.items()), "nested uncertainty radii")
                if not common:
                    need(all(contained(previous[COMMON][k], g) for k, g in model.items()), "common translations are a subset")
            counts["coupon_pair_cells"] += audit_radii(panel, model, rates, centers, width)
            counts["shift_models"] += 1
            counts["coupon_cases"] += len(panel["arms"])
            counts["shared_and_individual_minima_or_exclusions"] += 3 * len(panel["arms"])
            counts["separate_energy_checks"] += len(panel["arms"])
            previous[mode] = model
    need(counts["shift_models"] == 11 and counts["coupon_cases"] == 66
         and counts["transverse_extrema"] == 66 and len(rates) == 5 and len(centers) == 27,
         "complete model, specimen and coupon audit")
    return {"status": "PASS", **counts, "coupon_rows": rows, "frames": sum(map(len, specimens.values())),
            "profile_rows": sum(len(c.positions) for curves in specimens.values() for c in curves)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    args = cli.parse_args()
    inputs, freeze = bind()
    marker = admit(freeze, args.freeze_sha256)
    saved = recorded(marker, args.study_sha256)
    result = audit(inputs, marker, saved)
    print(encode(result | {"study_sha256": args.study_sha256}).decode(), end="")


if __name__ == "__main__":
    main()
