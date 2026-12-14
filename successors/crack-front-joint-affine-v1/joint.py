"""Rational extrema of adjacent contrast changes on an affine shift path."""

from fractions import Fraction as Q
from itertools import pairwise, product


def polygon(radius, cap):
    return list(dict.fromkeys([(-radius, Q(0)), (radius, Q(0)), (radius - cap, cap), (-radius, cap)]))


def crossing_times(knots, start, speed):
    return ((k - start) / speed for k in knots if min(start, start + speed) < k < max(start, start + speed))


def stationary(front):
    points = set()
    for left, right in pairwise(front.knots):
        a, b, _ = front.piece(left)
        if a:
            value = -b / (2 * a)
            if left <= value <= right:
                points.add(value)
        elif b == 0:
            points.update((left, right))
    return sorted(points)


def edge_candidates(fronts, timing, a, b):
    start = [a[0] + a[1] * t for t in timing]
    speed = [b[0] + b[1] * t - x for t, x in zip(timing, start, strict=True)]
    marks = {Q(0), Q(1)}
    for f, x, dx in zip(fronts, start, speed, strict=True):
        marks.update(crossing_times(f.knots, x, dx))
    pieces = sorted(marks)
    for left, right in pairwise(pieces):
        middle = (left + right) / 2
        terms = []
        for f, x, dx in zip(fronts, start, speed, strict=True):
            k, l, _ = f.piece(x + dx * middle)
            terms.append((k * dx * dx, (2 * k * x + l) * dx))
        quad = terms[1][0] - terms[0][0]
        if quad:
            critical = (terms[0][1] - terms[1][1]) / (2 * quad)
            if left < critical < right:
                marks.add(critical)
    return {(a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u) for u in marks}


def extrema(fronts, timing, radius, cap):
    boundary = polygon(radius, cap)
    points = set(boundary)
    for a, b in pairwise(boundary + boundary[:1]):
        points.update(edge_candidates(fronts, timing, a, b))
    if cap:
        # The shift-pair map is invertible because the recorded cycles differ.
        for first, second in product(*(stationary(f) for f in fronts)):
            travel = (second - first) / (timing[1] - timing[0])
            offset = first - timing[0] * travel
            if 0 <= travel <= cap and -radius <= offset <= radius - travel:
                points.add((offset, travel))
    values = [(fronts[1].at(s + w * timing[1]) - fronts[0].at(s + w * timing[0]), s, w) for s, w in points]
    return min(values), max(values)


def pivot_floors(pairs, steps, coefficient):
    advances = [lo[0] / (coefficient * dt) for (lo, _), dt in zip(pairs, steps, strict=True)]
    retreats = [-hi[0] / (coefficient * dt) for (_, hi), dt in zip(pairs, steps, strict=True)]
    return [max(Q(0), *advances[:pivot], *retreats[pivot:]) for pivot in range(len(pairs) + 1)]
