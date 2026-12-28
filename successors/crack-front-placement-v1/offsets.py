"""Exact extrema for independent site displacement and shared alignment error."""

from bisect import bisect_left, bisect_right
from itertools import combinations


def interval_minimum(curve, site, radius):
    left, right = site - radius, site + radius
    inner = slice(bisect_right(curve.positions, left), bisect_left(curve.positions, right))
    candidates = [(curve.at(left), left), (curve.at(right), right)]
    candidates.extend(zip(curve.extension[inner], curve.positions[inner], strict=True))
    return min(candidates)


def possible_strictly_lower(left, right, y_left, y_right, limit):
    """Check whether all affine readings are strictly below the limit inside a segment."""
    lower, upper = left, right
    for a, b in zip(y_left, y_right, strict=True):
        if min(a, b) >= limit:
            return False
        if max(a, b) < limit:
            continue
        cut = left + (limit - a) * (right - left) / (b - a)
        if b > a:
            upper = min(upper, cut)
        else:
            lower = max(lower, cut)
    return lower < upper


def common_minimum(curve, sites, radius):
    offsets = {-radius, radius}
    for site in sites:
        interior = slice(
            bisect_right(curve.positions, site - radius),
            bisect_left(curve.positions, site + radius),
        )
        offsets.update(y - site for y in curve.positions[interior])
    knots = sorted(offsets)
    at_knots = [tuple(curve.at(site + offset) for site in sites) for offset in knots]
    best = min((max(values), offset) for offset, values in zip(knots, at_knots, strict=True))
    segments = list(zip(knots, knots[1:], at_knots, at_knots[1:]))
    for a, b, left, right in segments:
        for i, j in combinations(range(len(sites)), 2):
            before, after = left[i] - left[j], right[i] - right[j]
            if before * after < 0:
                q = before / (before - after)
                value = max(x + q * (y - x) for x, y in zip(left, right, strict=True))
                best = min(best, (value, a + q * (b - a)))

    value, at = best
    if (
        max(curve.at(site + at) for site in sites) != value
        or any(max(values) < value for values in at_knots)
        or any(possible_strictly_lower(a, b, left, right, value) for a, b, left, right in segments)
    ):
        raise ValueError("Common displacement lacks a witness or a strict lower certificate")
    return value, at
