"""Recheck sharp envelopes using intersections of the original cones."""

from fractions import Fraction as Q
from itertools import combinations, product


def cone_range(sites, readings, end, r):
    def lower(x):
        return max(y - r - abs(s - x) for s, y in zip(sites, readings, strict=True))

    def upper(x):
        return min(y + r + abs(s - x) for s, y in zip(sites, readings, strict=True))

    if any(lower(s) > upper(s) for s in sites):
        return None
    dividers = sorted({Q(0), end, *sites})
    candidates = set(dividers)
    for lo, hi in zip(dividers, dividers[1:]):
        arms = [(y + r + abs(s - lo), -1 if s >= hi else 1)
                for s, y in zip(sites, readings, strict=True)]
        for (a, da), (b, db) in combinations(arms, 2):
            if da != db:
                x = lo + (b - a) / (da - db)
                if lo < x < hi:
                    candidates.add(x)
    return max(lower(s) for s in sites), max(upper(x) for x in candidates), upper


def verify_bounds(sites, readings, end, r, accepted):
    band = cone_range(sites, readings, end, r)
    if band is None:
        if accepted["status"] != "contradiction":
            raise ValueError("independent sparse contradiction")
        return 0
    if accepted["status"] != "bounded":
        raise ValueError("independent sparse feasibility")
    low, high, upper = band
    if (low != accepted["lower_mm"] or high != accepted["upper_mm"]
            or upper(accepted["upper_peak_s_mm"]) != high):
        raise ValueError("exact upper extremizer and attained lower limit")
    attained = []
    for signs in product((-1, 1), repeat=len(sites)):
        shifted = [y + sign * r for y, sign in zip(readings, signs, strict=True)]
        attained.append(cone_range(sites, shifted, end, r))
    feasible = [b for b in attained if b is not None]
    if (max(x[0] for x in feasible) != accepted["maximum_lower_with_reading_error_mm"]
            or min(x[1] for x in feasible) != accepted["minimum_upper_with_reading_error_mm"]
            or (len(feasible) == len(attained)) != accepted["all_perturbations_consistent"]):
        raise ValueError("all corner perturbations and their attained bounds")
    return len(attained)
