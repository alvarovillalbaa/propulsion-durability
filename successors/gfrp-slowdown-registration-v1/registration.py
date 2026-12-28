"""Sharp lower bounds for a weighted set of laterally shifted fronts."""

from collections import deque
from fractions import Fraction as Q


def locations(curves, radius, edges):
    low, high = edges[0], edges[-1]
    return sorted(set(edges) | {k + shift for curve in curves for k in curve.positions
                               for shift in (-radius, radius) if low < k + shift < high})


def windows(curve, weight, radius, targets):
    """Sweep weighted interior-knot minima and compare with window endpoints."""
    positions = curve.positions
    values = [weight * x for x in curve.extension]
    smallest = deque()
    j = 0
    for y in targets:
        left = max(positions[0], y - radius)
        right = min(positions[-1], y + radius)
        while j < len(positions) and positions[j] <= right:
            while smallest and values[j] < values[smallest[-1]]:
                smallest.pop()
            smallest.append(j)
            j += 1
        while smallest and positions[smallest[0]] < left:
            smallest.popleft()
        low = min((weight * curve.at(left), left), (weight * curve.at(right), right))
        if smallest:
            i = smallest[0]
            low = min(low, (values[i], positions[i]))
        yield low


def certificate(bound, weights):
    value, position, witness = bound
    return {
        "minimum_mm_per_cycle": value,
        "target_transverse_mm": position,
        "source_transverse_mm": witness,
        "axial_allowance_erasing_strict_slowdown_mm": max(Q(0), value) / sum(map(abs, weights)),
    }


def limits(curves, weights, radius, edges, strip=False):
    grid = locations(curves, radius, edges)
    rows = zip(*(windows(c, w, radius, grid) for c, w in zip(curves, weights, strict=True)), strict=True)
    joined = [(sum(q for q, _ in row), y, tuple(p for _, p in row))
              for y, row in zip(grid, rows, strict=True)]
    result = {"common": certificate(min(joined), weights)}
    if strip:
        result["strip"] = certificate(min(row for row in joined if edges[1] <= row[1] <= edges[2]), weights)
    return result


def threshold(curves, weights, edges, summaries, radii, tolerance):
    def positive(report):
        return report["minimum_mm_per_cycle"] > 0

    if not positive(summaries[0]):
        return {"status": "at_zero", "mm": [Q(0), Q(0)]}
    if positive(summaries[-1]):
        return {"status": "beyond_range", "tested_through_mm": radii[-1]}
    i = next(i for i, report in enumerate(summaries) if not positive(report))
    low, high = radii[i - 1:i + 1]
    witnesses = [summaries[i - 1], summaries[i]]
    while high - low > tolerance:
        candidate = (low + high) / 2
        report = limits(curves, weights, candidate, (edges[0], edges[-1]))["common"]
        if positive(report):
            low, witnesses[0] = candidate, report
        else:
            high, witnesses[1] = candidate, report
    return {"status": "bracketed", "mm": [low, high], "endpoint_certificates": witnesses}
