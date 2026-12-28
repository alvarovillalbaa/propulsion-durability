"""Exact vertical hull width and affine-invariant translated contrasts."""

from bisect import bisect_left, bisect_right
from fractions import Fraction as Q
from itertools import pairwise


def slope(a, b):
    return (b[1] - a[1]) / (b[0] - a[0])


def hull(points, direction):
    edge = []
    for point in points:
        while len(edge) > 1 and direction*(slope(edge[-2], edge[-1])-slope(edge[-1], point)) >= 0:
            edge.pop()
        edge.append(point)
    return edge


def section(edge, positions, y):
    i = bisect_left(positions, y)
    if positions[i] == y:
        return edge[i][1], i, None
    left, right = edge[i-1], edge[i]
    return left[1] + (y-left[0])*slope(left, right), None, (left[0], right[0])


def one_fit(points):
    lower, upper = (hull(points, sign) for sign in (1, -1))
    lx, ux = ([y for y, _ in edge] for edge in (lower, upper))
    gaps = []
    for y in sorted(set(lx) | set(ux)):
        low, li, ll = section(lower, lx, y)
        high, ui, ul = section(upper, ux, y)
        gaps.append((high - low, y, (li, ll), (ui, ul)))
    gap, y, (li, ll), (ui, ul) = max(gaps)
    if gap == 0:
        return {"width_mm": gap, "slope": slope(points[0], points[-1]), "triangle_mm": None}
    if li is not None:
        m = slope(upper[bisect_left(ux, y)-1], upper[bisect_left(ux, y)])
        triangle = ul[0], y, ul[1]
    else:
        m = slope(lower[bisect_left(lx, y)-1], lower[bisect_left(lx, y)])
        triangle = ll[0], y, ll[1]
    return {"width_mm": gap, "slope": m, "triangle_mm": triangle}


def difference(a, b, strip, shifts):
    left, right = strip
    grid = {left, right}
    for curve, shift in zip((a, b), shifts, strict=True):
        grid.update(y-shift for y in curve.positions if left+shift < y < right+shift)
    u, v = shifts
    return [(y, b.at(y+v) - a.at(y+u)) for y in sorted(grid)]


def contrast(curve, triangle, shift):
    a, b, c = triangle
    weight = (c-b)/(c-a)
    return curve.at(b+shift) - weight*curve.at(a+shift) - (1-weight)*curve.at(c+shift)


def contrast_range(curve, triangle, shifts):
    lo, hi = shifts
    knots = {lo, hi}
    for pos in triangle:
        slice_low, slice_high = bisect_right(curve.positions, pos+lo), bisect_left(curve.positions, pos+hi)
        knots.update(k-pos for k in curve.positions[slice_low:slice_high])
    values = [contrast(curve, triangle, s) for s in knots]
    return min(values), max(values)


def certificate(a, b, box, triangle):
    if triangle is None:
        return {"triangle_mm": None, "lower_width_mm": Q(0)}
    first, second = (contrast_range(curve, triangle, step) for curve, step in zip((a, b), box, strict=True))
    lo, hi = second[0]-first[1], second[1]-first[0]
    return {"triangle_mm": triangle, "early_contrast_mm": first, "late_contrast_mm": second,
            "lower_width_mm": max(Q(0), lo, -hi)}


def robust_cover(a, b, strip, radius, threshold, limit, nominal_triangle):
    cover = []
    pending = [("", ((-radius, radius), (-radius, radius)))]
    while pending:
        path, box = pending.pop()
        first = certificate(a, b, box, nominal_triangle)
        if first["lower_width_mm"] <= threshold:
            middle = tuple((lo + hi)/2 for lo, hi in box)
            local = one_fit(difference(a, b, strip, middle))
            second = certificate(a, b, box, local["triangle_mm"])
            first = max((first, second), key=lambda record: record["lower_width_mm"])
        if first["lower_width_mm"] > threshold or len(path) == limit:
            cover.append({"path": path, **first})
            continue
        axis = len(path) % 2
        lo, hi = box[axis]
        mid = (lo+hi)/2
        for half, projection in (("1", (mid, hi)), ("0", (lo, mid))):
            pending.append((path+half, box[:axis] + (projection,) + box[axis+1:]))
    return cover
