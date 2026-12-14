"""Exact ordered spatial envelopes under one continuous common shift."""

from fractions import Fraction as Q
from itertools import pairwise, product


def sites_and_heights(sites, reports, drift, retreat, tilt):
    rows = []
    for i, row in enumerate(reports):
        points = tuple(x + i * drift for x in sites)
        rows.append(tuple((x, v - tilt * x + i * retreat) for x, v in zip(points, row, strict=True)))
    return rows


def conflict(rows, slope, diameter, error, indices):
    for j in indices:
        for i in indices:
            if i > j:
                continue
            for (a, (x, low)), (b, (y, high)) in product(enumerate(rows[i]), enumerate(rows[j])):
                excess = low - high - 2 * error - slope * abs(x-y) - (diameter if x != y else 0)
                if excess > 0:
                    return {"earlier": i, "later": j, "lower_probe": a, "upper_probe": b, "excess_mm": excess}
    return None


def cone(points, slope, padding, sign, left, right):
    knots = sorted({left, right, *(x for x, _ in points)})
    pieces = []
    for a, b in pairwise(knots):
        front = {}
        for x, h in points:
            m = -slope if x <= a else slope
            c = sign*h - padding - m*x
            front[m] = max(c, front.get(m, c))
        pivots = {a, b}
        if len(front) == 2:
            c, d = front[-slope], front[slope]
            root = (c-d)/(2*slope)
            if a < root < b:
                pivots.add(root)
        for u, v in pairwise(sorted(pivots)):
            m,c = max(front.items(), key=lambda line: line[0] * (u+v)/2 + line[1])
            pieces.append((u, v, m, c))
    return pieces


def combine(first, second, positive):
    out = []
    i = j = 0
    while i < len(first) and j < len(second):
        a,b,m,c = first[i]
        x,y,p,d = second[j]
        begin, end = max(a,x), min(b,y)
        scale = 1 if positive else -1
        slope, offset = scale*(m+p), scale*(c+d)
        if begin < end:
            cuts = {begin, end}
            if positive and slope:
                root = -offset/slope
                if begin < root < end:
                    cuts.add(root)
            for l,r in pairwise(sorted(cuts)):
                out.append((l,r,slope,offset) if not positive or slope*(l+r)/2 + offset >= 0 else (l,r,Q(0),Q(0)))
        i += b <= y
        j += y <= b
    return out


def area(parts, left, right):
    total = Q(0)
    for a,b,m,c in parts:
        lo,hi = max(a,left), min(b,right)
        if lo < hi:
            total += (hi-lo)*(m*(lo+hi)/2+c)
    return total


def evaluate(parts, x):
    return next(m*x+c for a,b,m,c in parts if a <= x <= b)


def extrema(parts, width, lo, hi, minimize):
    def derivative(u):
        return evaluate(parts, -u) - evaluate(parts, width-u)

    roots = {lo, hi}
    for a,b,_,_ in parts:
        roots.update(x for cut in (a,b) for x in (-cut, width-cut) if lo < x < hi)
    candidates = set(roots)
    for a,b in pairwise(sorted(roots)):
        p,q = derivative(a), derivative(b)
        if p*q < 0:
            candidates.add(a + (b-a)*p/(p-q))
    at = [(area(parts,-u,width-u),u) for u in sorted(candidates)]
    return min(at) if minimize else max(at, key=lambda pair: (pair[0], -pair[1]))


def interval(rows, width, fit, error, box, drift, retreat, joint):
    rise, fall, diameter = fit
    slope = (rise+fall)/2
    last = len(rows) - 1
    u_min = -box - min(Q(0), last*drift)
    u_max = box - max(Q(0), last*drift)
    if u_min > u_max:
        return {"status": "empty_shift_domain"}
    indices = list(range(last+1)) if joint else [0, last]
    failed = conflict(rows, slope, diameter, error, indices)
    if failed is not None:
        return {"status": "incompatible_fronts", "shift_interval_mm": (u_min,u_max), "conflict": failed}
    a,b = -u_max, width-u_min
    if any(not a < x < b for row in rows for x, _ in row):
        raise ValueError("placement keeps all probes inside the integration domain")
    padding = diameter+error
    all_points = tuple(point for i in indices for point in rows[i])
    lower = cone(all_points, slope, padding, 1, a,b)
    neg_upper = cone(all_points, slope, padding, -1, a,b)
    low = combine(lower, neg_upper, True)
    high = combine(cone(rows[0], slope, padding, 1, a,b), cone(rows[-1], slope, padding, -1, a,b), False)
    l,u = extrema(low, width,u_min,u_max,True)
    h,v = extrema(high,width,u_min,u_max,False)
    lifted = last*retreat*width
    return {"status": "bounded", "shift_interval_mm": (u_min,u_max), "area_interval_mm2": (l-lifted,h-lifted),
            "lower_initial_shift_mm": u, "upper_initial_shift_mm": v}
