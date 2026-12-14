"""Rebuild measured rates and check every coupon-pair linear constraint."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from itertools import pairwise, product

from run_drive import admit, bind, encode, need, recorded
from audit_coupon import audit_input
from audit_spatial import literal_rows


def intersection(halfspaces):
    left, right = Q(0), Q(1)
    for a, b in halfspaces:
        slope = b - a
        if slope > 0:
            left = max(left, -a / slope)
        elif slope < 0:
            right = min(right, -a / slope)
        elif a < 0:
            return None
    return (left, right) if left <= right else None


def coverage(intervals):
    result = []
    for a, b in sorted(set(intervals)):
        if not result or result[-1][1] < a:
            result.append([a, b])
        elif b > result[-1][1]:
            result[-1][1] = b
    return result


def admissible(centers, rates, step, bounds, counts):
    lo, hi = bounds
    coarse = [(x, x) for x in centers] + [(x, y) for x, y in pairwise(centers) if y-x == step]
    inside, overlap = [], []
    best = None
    for x, y in coarse:
        for lower, upper in product(rates.values(), repeat=2):
            counts["coupon_pair_cells_checked"] += 1
            lx, ly = lower[x], lower[y]
            ux, uy = upper[x], upper[y]
            for a, b, destination in ((lo, hi, inside), (hi, lo, overlap)):
                domain = intersection(((a-lx, a-ly), (ux-b, uy-b)))
                if domain is not None:
                    destination.append(tuple((1-t)*x+t*y for t in domain))
                    if destination is inside:
                        best = Q(0)
            feasible = intersection(((ux-hi-lx+lo, uy-hi-ly+lo),))
            if feasible is None:
                continue
            for t in feasible:
                lower_at_t = (1-t)*lx + t*ly - lo
                upper_at_t = (1-t)*ux + t*uy - hi
                amount = max(Q(0), lower_at_t, -upper_at_t)
                best = amount if best is None else min(best, amount)
    return coverage(overlap), coverage(inside), best


def bounds_at(centers, rates, step, energy):
    if energy in centers:
        values = [curve[energy] for curve in rates.values()]
        return min(values), max(values)
    for lo, hi in pairwise(centers):
        if hi-lo == step and lo < energy < hi:
            values = [((hi-energy)*curve[lo]+(energy-lo)*curve[hi])/step for curve in rates.values()]
            return min(values), max(values)
    raise ValueError("attaining drive stays inside measured bin support")


def verify_comparison(centers, rates, step, observed, result, counts):
    any_point, entire, least = admissible(centers, rates, step, observed, counts)
    need(encode(result["overlap_drive_J_m2"]) == encode(any_point)
         and encode(result["whole_strip_drive_J_m2"]) == encode(entire), "independent whole-strip and overlap clipping")
    saved = result["best_uniform_rate_correction"]
    if least is None:
        need(saved is None, "no width-preserving correction on supported bins")
    else:
        need(saved is not None and Q(saved["absolute_mm_per_cycle"]) == least, "independent exact correction minimum")
        bias, g = Q(saved["signed_mm_per_cycle"]), Q(saved["energy_J_m2"])
        low, high = bounds_at(centers, rates, step, g)
        need(abs(bias) == least and low <= observed[0]+bias <= observed[1]+bias <= high,
             "attaining whole-strip correction witness")
    counts["drive_comparisons_checked"] += 1


def audit(plan, bridge, source, fronts, prior, evidence, result, pin):
    counts = Counter()
    settings, original = source["plan"], source["coupon"]
    width = source["width"]
    origin = Q(settings["energy_min_J_m2"])
    rates = {}
    for name, path in source["tapes"].items():
        rows, bins = audit_input(path, original["coupons"][name], settings)
        counts["literal_coupon_rows_checked"] += rows
        rates[name] = {origin + (i+Q(1, 2))*width: Q(bins[i][1]) for i in original["cohort_bins"]}
        counts["coupon_shared_medians_checked"] += len(rates[name])
    centers = [g for g in sorted(next(iter(rates.values()))) if all(row[g] > 0 for row in rates.values())]
    edges = bridge["reinforcement_transverse_strip_mm"]
    left, right = map(Q, edges)
    reinforcement = Q(bridge["reinforcement_front_extension_mm"])
    need(result["study"] == plan["study"] and result["freeze_sha256"] == pin
         and result["nominal_strip_mm"] == edges and list(map(Q, result["coupon_centers_J_m2"])) == centers
         and set(result["specimens"]) == set(fronts), "same study, measured bins and geometry")
    group = {}
    for name, files in fronts.items():
        labels = list(files)
        data = [literal_rows(path) for path in files.values()]
        counts["literal_front_rows_checked"] += sum(len(f.positions) for f in data)
        counts["profiles_checked"] += len(data)
        selected = []
        for (start, end), (a, b), row, old, spatial in zip(
                pairwise(labels), pairwise(data), result["specimens"][name], prior["specimens"][name]["intervals"],
                evidence["specimens"][name]["intervals"], strict=True):
            sample = {left, right} | {x for f in (a, b) for x in f.positions if left < x < right}
            limits = [(b.at(y) - a.at(y))/(end-start) for y in sample]
            observed = (min(limits), max(limits))
            guard = max(f.at(y) for f in (a, b) for y in sample) < reinforcement
            need(row["cycles"] == old["cycles"] == [start, end]
                 and row["both_observed_strips_before_edge"] == old["both_observed_strips_before_edge"] == guard
                 and tuple(map(Q, row["observed_rate_range_mm_per_cycle"])) == observed
                 and tuple(Q(spatial["growth_mm"]["strip"][key]) / (end-start) for key in ("minimum", "maximum"))
                 == observed, "literal strip endpoints and complete geometry guard")
            counts["spatial_intervals_checked"] += 1
            counts["merged_front_knots_checked"] += len(sample)
            if not guard:
                need(row["strip_comparison"] is None and row["center_drive_J_m2"] is None, "pre-edge comparison only")
                continue
            position = Q(bridge["center_transverse_mm"])
            rate = (b.at(position)-a.at(position))/(end-start)
            _, center, _ = admissible(centers, rates, width, (rate, rate), counts)
            need(encode(row["center_drive_J_m2"]) == encode(center) == encode(old["equivalent_drive_J_m2"]),
                 "inherited center inversion")
            verify_comparison(centers, rates, width, observed, row["strip_comparison"], counts)
            selected.append(([start, end], observed))
        if len(selected) > 1:
            group[name] = selected
    need(set(result["joint_pre_edge"]) == set(group), "complete joint pre-edge comparison")
    for name, selected in group.items():
        card = result["joint_pre_edge"][name]
        pooled = min(span[0] for _, span in selected), max(span[1] for _, span in selected)
        need(card["cycles"] == [pair for pair, _ in selected]
             and tuple(map(Q, card["observed_rate_range_mm_per_cycle"])) == pooled, "same joint strip range")
        verify_comparison(centers, rates, width, pooled, card, counts)
    return {"status": "PASS", **counts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    *inputs, freeze = bind()
    result = recorded(admit(freeze, args.freeze_sha256), args.study_sha256)
    report = audit(*inputs, result, args.freeze_sha256)
    print(encode(report | {"study_sha256": args.study_sha256}).decode(), end="")


if __name__ == "__main__":
    main()
