"""Feasible relative placements and the exact moving cone arrangement."""

from collections import defaultdict
from fractions import Fraction as Q
from itertools import combinations, pairwise, product


def value(line, x):
    m, c = line
    return m * x + c


def root(line, other):
    m, c = line
    k, b = other
    return (b - c) / (m - k) if m != k else None


def crossing_points(lines, left, right):
    points = [root(a, b) for a, b in combinations(lines, 2)]
    return {x for x in points if x is not None and left < x < right}


def relative_domain(sites, early, late, fit, noise, radius, caps):
    rise, fall, diameter = fit
    tilt, slope = (rise - fall) / 2, (rise + fall) / 2
    cap = 2 * radius
    pairs = [(y - x, a - b) for (x, a), (y, b) in product(zip(sites, early), zip(sites, late))]
    cuts = {Q(0), *(a for t in caps for a in (-t, t))}
    for gap, report in pairs:
        if -cap <= -gap <= cap:
            cuts.add(-gap)
        for side in (-1, 1):
            weight = tilt - side * slope
            if weight:
                w = (2 * noise + diameter - report) / weight - gap
                if -cap < w < cap and side * (gap + w) > 0:
                    cuts.add(w)

    def allowed(w):
        for gap, report in pairs:
            delta = gap + w
            reach = slope * abs(delta) + (diameter if delta else 0)
            if report + tilt * delta > 2 * noise + reach:
                return False
        return True

    cuts = sorted(cuts)
    points = {w for w in cuts if allowed(w)}
    spans = [(a, b) for a, b in pairwise(cuts) if allowed((a + b) / 2)]
    return points, spans


def shifts(radius, side, endpoint):
    """Affine translations on an edge at a fixed sign of relative motion."""
    if (side, endpoint) == (-1, 0):
        return (Q(-1), -radius), (Q(0), -radius)
    if (side, endpoint) == (1, 0):
        return (Q(0), -radius), (Q(1), -radius)
    if (side, endpoint) == (-1, 1):
        return (Q(0), radius), (Q(1), radius)
    return (Q(-1), radius), (Q(0), radius)


def arrangement(sites, early, late, width, fit, noise, path, lo, hi):
    """Yield spatial slabs with fixed affine active cone segments in relative shift."""
    p, m, d = fit
    k, t = (p + m) / 2, (p - m) / 2
    points = [([(move, x + offset) for x in sites], heights, sign)
              for (move, offset), heights, sign in zip(path, (early, late), (-1, 1), strict=True)]
    tracks = [(Q(0), Q(0)), (Q(0), width), *(z for curves, _, _ in points for z in curves)]
    motion = sorted({lo, hi, *crossing_points(tracks, lo, hi)})
    for span_left, span_right in pairwise(motion):
        w = (span_left + span_right) / 2
        ordered = sorted(set(tracks), key=lambda z: value(z, w))
        for left, right in pairwise(ordered):
            x = (value(left, w) + value(right, w)) / 2
            families = []
            for curves, readings, sign in points:
                f = []
                for z, y in zip(curves, readings, strict=True):
                    local = -k if value(z, w) <= x else k
                    factor = -sign * t - local
                    f.append((local, (factor * z[0], sign * y - noise - d + factor * z[1])))
                families.append(f)
            options = defaultdict(set)
            options[Q(0)].add((Q(0), Q(0)))
            for (s, a), (r, b) in product(*families):
                options[s + r].add((a[0] + b[0], a[1] + b[1]))
            changes = {span_left, span_right}
            for group in options.values():
                changes.update(crossing_points(tuple(group), span_left, span_right))
            for a, b in pairwise(sorted(changes)):
                probe = (a + b) / 2
                lines = [(s, max(group, key=lambda q: value(q, probe))) for s, group in options.items()]
                crossings = [((d[0] - c[0]) / (s - r), (d[1] - c[1]) / (s - r))
                             for (s, c), (r, d) in combinations(lines, 2)]
                axes = {left, right, *crossings}
                for u, v in pairwise(sorted({a, b, *crossing_points(tuple(axes), a, b)})):
                    yield u, v, left, right, lines, axes


def coefficients(cell):
    lo, hi, left, right, lines, axes = cell
    midpoint = (lo + hi) / 2
    between = sorted({left, right, *(q for q in axes if value(left, midpoint) < value(q, midpoint) < value(right, midpoint))},
                     key=lambda q: value(q, midpoint))
    c0 = c1 = c2 = Q(0)
    for a, b in pairwise(between):
        x = (value(a, midpoint) + value(b, midpoint)) / 2
        slope, intercept = max(lines, key=lambda z: z[0] * x + value(z[1], midpoint))
        dm, dc = b[0] - a[0], b[1] - a[1]
        avg_m = intercept[0] + slope * (a[0] + b[0]) / 2
        avg_c = intercept[1] + slope * (a[1] + b[1]) / 2
        c0 += dc * avg_c
        c1 += dm * avg_c + dc * avg_m
        c2 += dm * avg_m
    return c0, c1, c2


def integrate_arrangement(cells, method=coefficients):
    events = defaultdict(lambda: [Q(0), Q(0), Q(0)])
    for cell in cells:
        a, b = cell[:2]
        for i, c in enumerate(method(cell)):
            events[a][i] += c
            events[b][i] -= c
    polynomial = [Q(0), Q(0), Q(0)]
    for a, b in pairwise(sorted(events)):
        polynomial = [x + y for x, y in zip(polynomial, events[a], strict=True)]
        yield a, b, tuple(polynomial)


def quadratic(poly, x):
    a, b, c = poly
    return a + x * (b + c * x)
