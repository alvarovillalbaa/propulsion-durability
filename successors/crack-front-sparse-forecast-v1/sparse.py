"""Reconstruct a front from fixed readings and bound a paired contrast."""

from bisect import bisect_right
from fractions import Fraction as Q
from math import ceil, floor


def interpolate_readings(sites, readings, x):
    right = bisect_right(sites, x)
    if right == 0:
        return readings[0]
    if right == len(sites):
        return readings[-1]
    left = right - 1
    a, b = sites[left], sites[right]
    return ((b - x) * readings[left] + (x - a) * readings[right]) / (b - a)


def restore(grid, donor, sites, donor_readings, observed):
    residuals = tuple(a - b for a, b in zip(observed, donor_readings, strict=True))
    middle = residuals[1]
    return {
        'center_shift': [value + middle for value in donor],
        'three_linear': [interpolate_readings(sites, observed, x) for x in grid],
        'three_corrected': [
            value + interpolate_readings(sites, residuals, x)
            for x, value in zip(grid, donor, strict=True)
        ],
    }


def paired_segment(a0, a1, b0, b1, width, radius, area):
    """Integrate extrema of |a+e|-|b+e| over pointwise bounded shared error."""
    diff0, diff1 = a0 - b0, a1 - b1
    if diff0 * diff1 < 0:
        share = diff0 / (diff0 - diff1)
        mid = a0 + share * (a1 - a0)
        first = paired_segment(a0, mid, b0, mid, width * share, radius, area)
        last = paired_segment(mid, a1, mid, b1, width * (1 - share), radius, area)
        return first[0] + last[0], first[1] + last[1]
    if diff0 == diff1 == 0:
        return Q(0), Q(0)
    ordinates = (a0, a1, b0, b1)
    if min(ordinates) >= radius:
        integrated = (diff0 + diff1) * width / 2
        return integrated, integrated
    if max(ordinates) <= -radius:
        integrated = -(diff0 + diff1) * width / 2
        return integrated, integrated
    first = area(a0 - radius, a1 - radius, width) - area(b0 - radius, b1 - radius, width)
    last = area(a0 + radius, a1 + radius, width) - area(b0 + radius, b1 + radius, width)
    return min(first, last), max(first, last)


def branch_audit(a0, a1, b0, b1, width, radius):
    """Integrate by midpoint after splitting every change of the active branch."""
    pairs = [
        (a0 - b0, a1 - b1),
        (a0 + radius, a1 + radius),
        (a0 - radius, a1 - radius),
        (b0 + radius, b1 + radius),
        (b0 - radius, b1 - radius),
    ]
    cuts = sorted({Q(0), Q(1), *(-u / (v - u) for u, v in pairs if u * v < 0)})
    lower = upper = Q(0)
    for lo, hi in zip(cuts, cuts[1:]):
        m = (lo + hi) / 2
        a, b = (1 - m) * a0 + m * a1, (1 - m) * b0 + m * b1
        values = [abs(a + e) - abs(b + e) for e in (-radius, radius)]
        lower += min(values) * width * (hi - lo)
        upper += max(values) * width * (hi - lo)
    return lower, upper


def paired_bounds(grid, spatial, uniform, radius, scale, area):
    lower = upper = audited = 0
    segments = zip(grid, grid[1:], spatial, spatial[1:], uniform, uniform[1:])
    for i, (left, right, a0, a1, b0, b1) in enumerate(segments):
        width = right - left
        lo, hi = paired_segment(a0, a1, b0, b1, width, radius, area)
        if i % 101 == 0 or (a0 - b0) * (a1 - b1) < 0:
            if (lo, hi) != branch_audit(a0, a1, b0, b1, width, radius):
                raise ValueError('independent branch integral disagrees')
            audited += 1
        lower += floor(lo * scale)
        upper += ceil(hi * scale)
    span = grid[-1] - grid[0]
    return [Q(lower, scale) / span, Q(upper, scale) / span], audited
