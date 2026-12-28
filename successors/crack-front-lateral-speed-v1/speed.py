"""Find the critical pair travel and verify an extending path."""

from fractions import Fraction as Q
from itertools import pairwise

from joint import extrema
from monotone import segment_path

ORIENTATIONS = {"increasing": (Q(0), Q(1)), "decreasing": (Q(1), Q(0))}


def pair_extrema(fronts, radius, cap):
    return {name: extrema(fronts, times, radius, cap) for name, times in ORIENTATIONS.items()}


def first_possible(probe, lo, hi, tolerance):
    lower, upper = probe(lo), probe(hi)

    def possible(card):
        return any(pair[1][0] >= 0 for pair in card.values())

    if possible(lower) or not possible(upper):
        raise ValueError("The initial caps must bracket the first nonnegative contrast change")
    while hi - lo > tolerance:
        middle = (lo + hi) / 2
        result = probe(middle)
        if possible(result):
            hi, upper = middle, result
        else:
            lo, lower = middle, result
    return lo, lower, hi, upper


def valley(fronts, positions, shifts, unit):
    measured = [f.at(s) for f, s in zip(fronts, shifts, strict=True)]
    changes = [b - a for a, b in pairwise(measured)]
    earliest = max((i + 1 for i, x in enumerate(changes) if x < 0), default=0)
    latest = min((i for i, x in enumerate(changes) if x > 0), default=len(measured) - 1)
    if earliest > latest:
        return None
    travel = [abs(b - a) for a, b in pairwise(shifts)]
    maximum = max(d * unit / (b - a) for d, (a, b) in zip(travel, pairwise(positions), strict=True))
    return {"lateral_shifts_mm": shifts, "contrast_mm2": measured, "pivot": earliest,
            "absolute_variation_mm": sum(travel), "peak_rate_mm_per_cycle_unit": maximum,
            "constant_bow_contribution_mm2": Q(0)}


def extend_extremizer(fronts, positions, i, j, extrema_by_direction, unit):
    trials = []
    for direction, (_, high) in extrema_by_direction.items():
        value, s, travel = high
        if value < 0:
            continue
        a, b = (s + t * travel for t in ORIENTATIONS[direction])
        path = segment_path(positions, i, j, a, b)
        fit = valley(fronts, positions, path, unit)
        if fit is not None:
            trials.append(fit)
    return min(trials, key=lambda w: (w["absolute_variation_mm"], w["lateral_shifts_mm"]), default=None)
