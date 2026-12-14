"""Extremize the ordered area over translation boxes and relative-motion strips."""

from fractions import Fraction as Q

from ordered_area import forced_growth
from placement_area import bounds, coefficients as unconstrained_coefficients, point_value, strip_vertices
from relative import arrangement, coefficients, integrate_arrangement, quadratic, relative_domain, shifts, value


def lower_at(sites, early, late, width, fit, noise, u, v):
    first, last = (tuple(x + delta for x in sites) for delta in (u, v))
    p, m, d = fit
    tilt = (p - m) / 2
    old, new = (tuple(y - tilt * x for y, x in zip(data, coords, strict=True))
                for data, coords in ((early, first), (late, last)))
    return forced_growth(first, old, last, new, width, (p + m) / 2, d + noise)


def optimize(sites, early, late, width, fit, noise, radius, caps, area_interval, integrate=coefficients, domain=relative_domain):
    prior = [unconstrained_coefficients(sites, y, width, fit, noise, area_interval) for y in (early, late)]
    if None in prior:
        return {key: {"status": "individual_conflict", "uncoupled": None, "ordered": None} for key in caps}

    independent = {k: bounds(*prior, strip_vertices(radius, cap)) for k, cap in caps.items()}
    points, spans = domain(sites, early, late, fit, noise, radius, tuple(caps.values()))
    lower, upper = {}, {}

    def record(w, path, amount=None, stationary=False):
        u, v = (value(a, w) for a in path)
        hi = point_value(prior[1], v)[1] - point_value(prior[0], u)[0]
        admissible = w in points or any(a < w < b for a, b in spans)
        for name, cap in caps.items():
            if abs(w) > cap:
                continue
            if not admissible and not any(a <= w <= b and max(abs(a), abs(b)) <= cap for a, b in spans):
                continue
            if name not in upper or (hi, admissible) > upper[name][:2]:
                upper[name] = (hi, admissible, u, v)
            if amount is None:
                amount = lower_at(sites, early, late, width, fit, noise, u, v)
            current = (amount, not admissible, stationary, u, v)
            if name not in lower or current < lower[name]:
                lower[name] = current

    for w in sorted(points):
        for e in (0, 1):
            record(w, shifts(radius, -1 if w < 0 else 1, e))
    for side in (-1, 1):
        support = [(a, b) for a, b in spans if side * (a + b) > 0]
        if not support:
            continue
        for endpoint in (0, 1):
            path = shifts(radius, side, endpoint)
            cells = arrangement(sites, early, late, width, fit, noise, path, support[0][0], support[-1][1])
            for a, b, poly in integrate_arrangement(cells, integrate):
                for x, y in support:
                    begin, end = max(a, x), min(b, y)
                    if begin >= end:
                        continue
                    for w in (begin, end):
                        record(w, path, quadratic(poly, w))
                    if (poly[1] == poly[2] == 0) or fit[0] + fit[1] == 0:
                        middle = (begin + end) / 2
                        record(middle, path, quadratic(poly, middle))
                    if poly[2] > 0:
                        stationary = -poly[1] / (2 * poly[2])
                        if begin < stationary < end:
                            record(stationary, path, quadratic(poly, stationary), True)

    reports = {}
    for arm in caps:
        uncoupled = independent[arm]
        if arm not in lower:
            reports[arm] = {"status": "pointwise_conflict", "uncoupled": uncoupled, "ordered": None}
            continue
        lo, excluded, stationary, x0, y0 = lower[arm]
        hi, admitted, x1, y1 = upper[arm]
        if not max(Q(0), uncoupled[0]) <= lo <= hi <= uncoupled[1]:
            raise ValueError("ordered hull must be inside the previous nonnegative interval")
        reports[arm] = {"status": "bounded", "uncoupled": uncoupled, "ordered": (lo, hi),
                        "lower_shift_mm": (x0, y0), "upper_shift_mm": (x1, y1),
                        "lower_shift_admitted": not excluded, "upper_shift_admitted": admitted,
                        "stationary_cell_lower": stationary}
    return reports
