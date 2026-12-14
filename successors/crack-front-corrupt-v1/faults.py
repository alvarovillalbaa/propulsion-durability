"""Compatible peak unions and exact shared-report witnesses."""

from fractions import Fraction as Q
from itertools import combinations, pairwise


def directed(x, site, rise, fall):
    return rise * (x - site) if x >= site else fall * (site - x)


def merge(intervals):
    union = []
    for low, high in sorted(intervals):
        if union and low <= union[-1][1]:
            union[-1][1] = max(union[-1][1], high)
        else:
            union.append([low, high])
    return union


def explanations(readings, sites, width, fit, peak_interval):
    rise, fall, diameter, axial = fit
    nodes = range(len(sites))
    possible = set(nodes)
    for i, j in combinations(nodes, 2):
        change, step = readings[j] - readings[i], sites[j] - sites[i]
        if max(change - rise * step, -change - fall * step) > diameter + 2 * axial:
            possible.intersection_update((i, j))
    out = {}
    for omitted in sorted(possible):
        band = peak_interval(readings[:omitted] + readings[omitted + 1:],
                             sites[:omitted] + sites[omitted + 1:], width, *fit)
        if band is None:
            raise ValueError("pairwise admissibility must imply a feasible tube")
        out[omitted] = band[:2]
    return out


def sites_and_peaks(sites, width, rise, fall):
    interior = [(rise * a + fall * b) / (rise + fall) for a, b in pairwise(sites)]
    return [Q(0), *interior, width]


def witness(sites, width, fit):
    rise, fall, diameter, axial = fit
    biggest = None
    for a, b in combinations(range(len(sites)), 2):
        common = [pos for i, pos in enumerate(sites) if i not in (a, b)]
        candidates = sites_and_peaks(common, width, rise, fall)
        gap, peak_at = max((min(directed(x, site, rise, fall) for site in common), x) for x in candidates)
        if biggest is None or gap > biggest[0]:
            biggest = gap, peak_at, common, (a, b), candidates
    gap, peak_at, common, (a, b), candidates = biggest
    radius = diameter / 2
    left = max((x for x in common if x < peak_at), default=None)
    right = min((x for x in common if x > peak_at), default=None)

    def offset(x):
        if x == peak_at:
            return radius
        if left is not None and left < x < peak_at:
            return radius * (2 * (x - left) / (peak_at - left) - 1)
        if right is not None and peak_at < x < right:
            return radius * (2 * (right - x) / (right - peak_at) - 1)
        return -radius

    knots = []
    for x in sorted({*sites, *candidates}):
        trend = axial + radius + min(directed(x, sample, rise, fall) for sample in common)
        knots.append([x, trend, trend + offset(x)])
    high_at = {x: y for x, _, y in knots}
    observations = [Q(0)] * len(sites)
    observations[a], observations[b] = -axial, high_at[sites[b]]
    return {"shared_pair_omitted": [a, b], "high_peak_position_mm": peak_at, "low_constant_front_mm": -axial,
            "high_front_knots_mm": knots, "readings_mm": observations, "geometric_radius_mm": gap,
            "sharp_hull_width_mm": gap + diameter + 2 * axial}
