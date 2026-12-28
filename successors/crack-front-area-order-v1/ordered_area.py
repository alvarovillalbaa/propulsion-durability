"""Sharp change objectives for two directional front tubes with temporal order."""

from fractions import Fraction as Q
from itertools import combinations, pairwise, product


def integrate_max(lines, a, b):
    cuts = {a, b}
    for (m, c), (p, d) in combinations(lines, 2):
        if m != p:
            q = (d - c) / (m - p)
            if a < q < b:
                cuts.add(q)
    return sum((y - x) * max(m * (x + y) / 2 + c for m, c in lines) for x, y in pairwise(sorted(cuts)))


def cone_lines(points, heights, left, slope):
    lines = {}
    for x, y in zip(points, heights, strict=True):
        m = -slope if x <= left else slope
        c = y - m * x
        lines[m] = max(lines.get(m, c), c)
    return lines.items()


def forced_growth(first, early, last, late, width, slope, radius):
    """Integrate the positive part of the later lower minus earlier upper cone."""
    below = [-y - radius for y in early]
    above = [y - radius for y in late]
    edges = sorted({Q(0), width, *first, *last})
    total = Q(0)
    for a, b in pairwise(edges):
        lines = {Q(0): Q(0)}
        for (m, c), (p, d) in product(cone_lines(first, below, a, slope), cone_lines(last, above, a, slope)):
            lines[m + p] = max(lines.get(m + p, c + d), c + d)
        total += integrate_max(tuple(lines.items()), a, b)
    return total


def fixed(first, early, last, late, width, fit, noise, area_interval):
    before = area_interval(first, early, width, *fit, noise)
    after = area_interval(last, late, width, *fit, noise)
    if before is None or after is None:
        return {"status": "individual_conflict", "uncoupled": None, "ordered": None}
    uncoupled = (after[0] - before[1], after[1] - before[0])
    rise, fall, diameter = fit
    tilt, slope = (rise - fall) / 2, (rise + fall) / 2
    old = tuple(v - tilt * x for v, x in zip(early, first, strict=True))
    new = tuple(v - tilt * x for v, x in zip(late, last, strict=True))
    for (x, a), (y, b) in product(zip(first, old, strict=True), zip(last, new, strict=True)):
        if a - b > 2 * noise + slope * abs(x - y) + (diameter if x != y else 0):
            return {"status": "pointwise_conflict", "uncoupled": uncoupled, "ordered": None}
    lower = forced_growth(first, old, last, new, width, slope, noise + diameter)
    if not max(Q(0), uncoupled[0]) <= lower <= uncoupled[1]:
        raise ValueError("ordered lower bound inside the nonnegative interval")
    return {"status": "bounded", "uncoupled": uncoupled, "ordered": (lower, uncoupled[1])}


def aggregate(endpoints):
    status = endpoints[0]["status"]
    if not all(c["status"] == status for c in endpoints):
        raise ValueError("shared translation must preserve all compatibility tests")

    def hull(key):
        intervals = [card[key] for card in endpoints]
        return None if intervals[0] is None else (min(v[0] for v in intervals), max(v[1] for v in intervals))

    return {"status": status, "uncoupled": hull("uncoupled"), "ordered": hull("ordered")}
