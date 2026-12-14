"""Exact whole-strip compatibility on piecewise-linear rate envelopes."""

from fractions import Fraction as Q
from itertools import combinations, pairwise


def at(line, t):
    left, right = line
    return left + t * (right - left)


def zero(left, right):
    return left / (left - right)


def clip(domain, line):
    lo, hi = domain
    a, b = at(line, lo), at(line, hi)
    if a <= 0 and b <= 0:
        return domain
    if a > 0 and b > 0:
        return None
    root = zero(*line)
    return (lo, root) if a <= 0 else (root, hi)


def envelope_cells(centers, rates, step):
    for energy in centers:
        values = [track[energy] for track in rates.values()]
        lo, hi = min(values), max(values)
        yield energy, energy, (lo, lo), (hi, hi)
    for x, y in pairwise(centers):
        if y - x != step:
            continue
        lines = [(track[x], track[y]) for track in rates.values()]
        cross = {Q(0), Q(1)}
        for (a, b), (c, d) in combinations(lines, 2):
            if (a-c) * (b-d) < 0:
                cross.add(zero(a-c, b-d))
        for start, end in pairwise(sorted(cross)):
            left = [at(line, start) for line in lines]
            right = [at(line, end) for line in lines]
            yield x + step*start, x + step*end, (min(left), min(right)), (max(left), max(right))


def fits(low, high, observed):
    a, b = observed
    sub = clip((Q(0), Q(1)), tuple(v - a for v in low))
    return clip(sub, tuple(b - v for v in high)) if sub is not None else None


def closest(low, high, observed):
    a, b = observed
    lower = tuple(v-a for v in low)
    upper = tuple(v-b for v in high)
    feasible = clip((Q(0), Q(1)), tuple(x-y for x, y in zip(lower, upper, strict=True)))
    if feasible is None:
        return
    lo, hi = feasible
    candidates = {lo, hi}
    for line in (lower, upper):
        if at(line, lo)*at(line, hi) < 0:
            candidates.add(zero(*line))
    for t in candidates:
        left, right = at(lower, t), at(upper, t)
        yield t, max(left, min(Q(0), right))


def merged(parts):
    joined = []
    for lo, hi in sorted(parts):
        if joined and lo <= joined[-1][1]:
            joined[-1][1] = max(joined[-1][1], hi)
        else:
            joined.append([lo, hi])
    return joined


def compare(cells, observed):
    some, whole = [], []
    corrections = []
    for x, y, lower, upper in cells:
        for rates, bands in ((observed[::-1], some), (observed, whole)):
            feasible = fits(lower, upper, rates)
            if feasible is not None:
                bands.append(tuple(at((x, y), t) for t in feasible))
        corrections.extend((abs(correction), at((x, y), t), correction)
                           for t, correction in closest(lower, upper, observed))
    optimum = min(corrections, default=None)
    return {"overlap_drive_J_m2": merged(some), "whole_strip_drive_J_m2": merged(whole),
            "best_uniform_rate_correction": None if optimum is None else {
                "absolute_mm_per_cycle": optimum[0], "energy_J_m2": optimum[1],
                "signed_mm_per_cycle": optimum[2],
            }}
