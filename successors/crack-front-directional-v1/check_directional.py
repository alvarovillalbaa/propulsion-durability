"""Independent exact support and interval checks for the directional study."""

from fractions import Fraction as Q
from itertools import combinations, pairwise, product


def support(curves, sign, slope):
    values = [(Q(0), Q(0), Q(0))]
    for curve in curves:
        right_value, near, far = None, None, None
        for x, v in reversed(list(zip(curve.positions, curve.extension, strict=True))):
            scaled = sign * v - slope * x
            if right_value is None or scaled > right_value:
                right_value, near, far = scaled, x, x
                continue
            values.append((right_value - scaled, near - x, far - x))
            if scaled == right_value:
                near = x
    height = max(v[0] for v in values)
    active = [v for v in values if v[0] == height]
    return height, min(v[1] for v in active), max(v[2] for v in active)


def check_frontier(knots, curves, sign):
    exact = [support(curves, sign, slope) for slope, _ in knots]
    assert [v[0] for v in exact] == [d for _, d in knots] and knots[-1][1] == 0
    for i, ((a, d), (b, e)) in enumerate(pairwise(knots)):
        secant = (d - e) / (b - a)
        assert d > e and secant == exact[i][1] == exact[i + 1][2]
    return len(knots)


def independent_band(readings, probes, width, rise, fall, diameter, error):
    def distance(x, y):
        return rise * (y - x) if y >= x else fall * (x - y)

    if any(b > a + distance(x, y) + diameter + 2 * error
           for (a, x), (b, y) in product(zip(readings, probes), repeat=2)):
        return None
    candidates = {Q(0), width, *probes}
    if rise + fall:
        for (x, a), (y, b) in combinations(zip(probes, readings), 2):
            knot = (b - a + fall * y + rise * x) / (rise + fall)
            if x <= knot <= y:
                candidates.add(knot)
    top = max(min(v + distance(x, y) for v, x in zip(readings, probes, strict=True))
              for y in candidates)
    return max(readings) - error, top + diameter + error


def check_corners(readings, probes, width, rise, fall, diameter, error, nominal):
    args = probes, width, rise, fall, diameter, error
    independent = independent_band(readings, *args)
    if nominal is None:
        assert independent is None
        return 0
    assert independent == nominal[:2]
    vertices = [independent_band([v + s * error for v, s in zip(readings, signs, strict=True)], *args)
                for signs in product((-1, 1), repeat=len(probes))]
    valid = [v for v in vertices if v is not None]
    assert (len(valid) == len(vertices)) == nominal[2]
    assert min(v[1] for v in valid) == nominal[1] - error
    assert max(v[0] for v in valid) == nominal[0] + error
    return len(vertices)
