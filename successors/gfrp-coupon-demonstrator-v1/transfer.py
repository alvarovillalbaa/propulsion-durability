"""Exact local rate comparison and inverse support on the measured bins."""

from fractions import Fraction as Q
from itertools import pairwise
from statistics import median


def energy_sensitivity(plan):
    # Length and moment in mm and N mm, then N/mm to J/m².
    ratio = Q(plan["symmetric_poisson_sensitivity"])
    moment = 1000 * plan["nominal_moment_Nm"]
    h = Q(plan["arm_thickness_mm"])
    modulus = Q(plan["flexural_modulus_MPa"])
    b = Q(plan["plate_width_mm"])
    return 12000 * (1 - ratio * ratio) * moment**2 / (modulus * h**3 * b**2)


def near_drive(tapes, query, radius, minimum):
    records, available = {}, []
    for name, rows in tapes.items():
        values = [rate for g, rate in rows if query - radius <= g <= query + radius]
        lo, hi = min(g for g, _ in rows), max(g for g, _ in rows)
        rate = median(values) if values else None
        eligible = lo <= query <= hi and len(values) >= minimum and rate > 0
        records[name] = {"energy_support_J_m2": [lo, hi], "rows_in_window": len(values),
                         "median_rate_mm_per_cycle": rate, "eligible": eligible}
        if eligible:
            available.append(rate)
    return {"query_J_m2": query, "coupons": records,
            "rate_range_mm_per_cycle": [min(available), max(available)] if len(available) == len(tapes) else None}


def merge(parts):
    result = []
    for a, b in sorted(parts):
        if result and a <= result[-1][1]:
            result[-1][1] = max(b, result[-1][1])
        else:
            result.append([a, b])
    return result


def equivalent_drive(rate, curves, centers, width):
    if rate <= 0:
        return []
    parts = []
    for energy in centers:
        values = [track[energy] for track in curves.values()]
        if min(values) <= rate <= max(values):
            parts.append([energy, energy])
    for x0, x1 in pairwise(centers):
        if x1 - x0 != width:
            continue
        ends = [(track[x0] - rate, track[x1] - rate) for track in curves.values()]
        cuts = sorted({Q(0), Q(1)} | {a / (a - b) for a, b in ends if a * b < 0})
        for left, right in pairwise(cuts):
            mid = (left + right) / 2
            values = [a + (b - a) * mid for a, b in ends]
            if min(values) <= 0 <= max(values):
                parts.append([x0 + left * width, x0 + right * width])
        for t in cuts[1:-1]:
            bound = x0 + t * width
            parts.append([bound, bound])
    return merge(parts)


def displacement_allowance(observed, cycles, rates):
    lo, hi = [r * cycles for r in rates]
    return {"coupon_growth_mm": [lo, hi], "minimum_endpoint_halfwidth_mm": max(lo - observed, observed - hi, 0) / 2}
