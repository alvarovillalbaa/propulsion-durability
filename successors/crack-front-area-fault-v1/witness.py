"""Indistinguishable reports and converging continuous raw fronts."""

from fractions import Fraction as Q
from itertools import pairwise


def integral(points, index):
    return sum((b[0]-a[0])*(a[index]+b[index])/2 for a,b in pairwise(points))


def construct(sites, width, fit, dropped):
    p, m, d, e = fit
    tilt, slope = (p-m)/2, (p+m)/2
    left, right = dropped
    shared = [s for j,s in enumerate(sites) if j not in dropped]
    distance = lambda x: min(abs(x-s) for s in shared)
    reports = [tilt*x for x in sites]
    for i, sign in ((left, -1), (right, 1)):
        reports[i] += sign * (e + slope*distance(sites[i]) + d)
    examples = []
    for epsilon in (Q(1,4), Q(1,8)):
        boundaries = {Q(0), width, *sites, *((a+b)/2 for a,b in pairwise(shared))}
        boundaries.update(x for s in shared for x in (s-epsilon, s+epsilon) if 0 <= x <= width)
        knots = []
        for x in sorted(boundaries):
            dx = distance(x)
            trend = e + d/2 + slope*dx
            raw = e + slope*dx + d*min(1, dx/epsilon)
            knots.append([x, tilt*x-trend, tilt*x+trend, tilt*x-raw, tilt*x+raw])
        examples.append({"epsilon_mm": epsilon, "knots": knots, "raw_area_separation_mm2": integral(knots,4)-integral(knots,3)})
    return {"shared_omissions": dropped, "reports_mm": reports, "front_examples": examples}
