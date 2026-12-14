"""Check a smoother feasible axial correction after the frozen two-box capture."""

import argparse
from bisect import bisect_right
from fractions import Fraction as Q
from itertools import pairwise
from pathlib import Path
import sys

STUDY = Path(__file__).resolve().parents[1] / "successors/gfrp-smooth-registration-v1"
sys.path.insert(0, str(STUDY))

from run_smooth import Primitive, bind, digest, encode, growth, inputs, need, read, subdivide
from audit_smooth import CumulativeMoments

WIDTHS = ("1/2", "3/4", "1", "5/4", "3/2", "7/4", "2", "9/4", "5/2", "11/4", "3")
DEPTH = 3


class ThirdPrimitive(Primitive):
    def __init__(self, base):
        self.x, self.y, self.slopes = base.x, base.y, base.slopes
        self.first, self.second = base.first, base.second
        self.third = [Q(0)]
        for i, (a, b) in enumerate(pairwise(self.x)):
            self.third.append(self.third_value(i, b-a))

    def third_value(self, i, dt):
        return (self.third[i]+self.second[i]*dt+self.first[i]*dt**2/2
                + self.y[i]*dt**3/6+self.slopes[i]*dt**4/24)

    def value_and_primitives(self, x):
        i = self.interval(x)
        dt = x-self.x[i]
        return self.y[i]+self.slopes[i]*dt, self.integrate(i, dt)[1], self.third_value(i, dt)


def third_difference(values):
    a, b, c, d = values
    return -a+3*b-3*c+d


def joint_grid(xs, r):
    return sorted({*xs, *(x+k*r for x in xs for k in (-3, -1, 1, 3) if xs[0] < x+k*r < xs[-1])})


def primary(base, r, allowed):
    xs = joint_grid(base.x, r)
    denom = (2*r)**3

    def values(x):
        actual = base.value_and_primitives(x)[0]
        records = [base.value_and_primitives(x+k*r) for k in (-3, -1, 1, 3)]
        d3, d1, shift = (third_difference(row)/denom for row in zip(*records, strict=True))
        return actual-shift, d1, d3

    point = [values(x) for x in xs]
    bound = max(abs(d3) for _, _, d3 in point)/2
    node_values = [value for value, _, _ in point]
    pieces = []
    for (a, b), ((ya, da, _), (yb, db, _)) in zip(pairwise(xs), pairwise(point), strict=True):
        raw = base.slope((a+b)/2)
        p1, p3 = ya+(b-a)*(raw-da)/4, yb-(b-a)*(raw-db)/4
        ym = values((a+b)/2)[0]
        p2 = (16*ym-ya-4*p1-4*p3-yb)/6
        pieces.append((ya, p1, p2, p3, yb))
    sample_width = max(node_values)-min(node_values)
    lo, hi = min(min(c) for c in pieces), max(max(c) for c in pieces)
    depth = 0
    if sample_width <= allowed < hi-lo:
        depth = DEPTH
        bounds = [subdivide(c, depth) for c in pieces]
        lo, hi = min(a for a, _ in bounds), max(b for _, b in bounds)
    return bound, lo, hi, sample_width, depth, len(pieces)


class SecondMoments(CumulativeMoments):
    def __init__(self, x, y):
        super().__init__(x, y)
        self.moment2 = [Q(0)]
        for (a, b), (u, v) in zip(pairwise(x), pairwise(y), strict=True):
            self.moment2.append(self.moment2[-1]+self.second_moment(a, b-a, u, v))

    @staticmethod
    def second_moment(a, dt, u, v):
        return a**2*dt*(u+v)/2 + a*dt**2*(u+2*v)/3 + dt**3*(u+3*v)/12

    def value_and_integral(self, x):
        xs, ys = self.x, self.y
        i = min(len(xs)-2, max(0, bisect_right(xs, x)-1))
        a = xs[i]
        dt = x-a
        u = ys[i]
        y = u+(ys[i+1]-u)*dt/(xs[i+1]-a)
        area = self.integral[i]+dt*(u+y)/2
        moment = self.moment[i]+a*dt*(u+y)/2+dt**2*(u+2*y)/6
        second = self.moment2[i]+self.second_moment(a, dt, u, y)
        return y, (x*x*area-2*x*moment+second)/2


def edge_control(nodes):
    differences = nodes
    result = nodes[0]
    for k in (1, 2, 3, 4):
        differences = [b-a for a, b in pairwise(differences)]
        result += (-1)**(k-1)*differences[0]/k
    return result


def independent(moment, r, allowed):
    begin, end = moment.x[0], moment.x[-1]
    xs = sorted({*moment.x, *(x-k*r for x in moment.x for k in (-3, -1, 1, 3)
                             if begin < x-k*r < end)})
    denom = (2*r)**3

    def residual(x):
        y = moment.value_and_integral(x)[0]
        f, g, h, j = (moment.value_and_integral(x+k*r)[1] for k in (-3, -1, 1, 3))
        return y-(j-f+3*(g-h))/denom

    def control(a, b, start, stop):
        values = [start, *(residual(a+(b-a)*t/4) for t in (1, 2, 3)), stop]
        p1, p3 = edge_control(values), edge_control(values[::-1])
        p2 = (16*values[2]-start-4*p1-4*p3-stop)/6
        return start, p1, p2, p3, stop

    rv = [residual(x) for x in xs]
    width = max(rv)-min(rv)
    controls = [control(a, b, u, v) for (a, b), (u, v) in zip(pairwise(xs), pairwise(rv), strict=True)]
    bound = max(12*abs(third_difference(term))/(b-a)**3 for (a, b), p in
                zip(pairwise(xs), controls, strict=True) for term in (p[:4], p[1:]))
    lo, hi = min(min(c) for c in controls), max(max(c) for c in controls)
    depth = 0
    if width <= allowed < hi-lo:
        depth = DEPTH
        n = 1 << depth
        lo, hi = min(rv), max(rv)
        for a, b in pairwise(xs):
            step = (b-a)/n
            previous = residual(a)
            for i in range(n):
                left, right = a+i*step, a+(i+1)*step
                following = residual(right)
                c = control(left, right, previous, following)
                lo, hi = min(lo, *c), max(hi, *c)
                previous = following
    return bound, lo, hi, width, depth, len(controls)


def compare(study_pin):
    path = STUDY / "results/study.json"
    need(digest(path) == study_pin, "pinned first smooth registration result")
    _, parent_plan, context, old, method = bind()
    result = read(path)
    need(result["freeze_sha256"] == digest(STUDY / "freeze.json") and read(STUDY / "freeze.json") == method,
         "same frozen input method")
    frames, strip, _, radius, allowed = inputs(parent_plan, context, old)
    cases = []
    for trial in result["trials"]:
        shifts = tuple(map(Q, trial["shifts_mm"]))
        need(all(abs(s) <= radius for s in shifts), "admissible shifts")
        base = growth(frames, strip, shifts)
        primitive, moments = ThirdPrimitive(base), SecondMoments(base.x, base.y)
        fits = []
        for r in map(Q, WIDTHS):
            values = primary(primitive, r, allowed)
            need(values == independent(moments, r, allowed), "independent quartic residual and derivative bounds")
            derivative, low, high, width, depth, pieces = values
            status = "attained" if high-low <= allowed else "excluded_witness" if width > allowed else "unresolved_witness"
            fits.append({"half_width_mm": r, "residual_enclosure_mm": [low, high], "sample_width_mm": width,
                         "per_frame_third_derivative_per_mm2": derivative, "status": status, "pieces": pieces,
                         "depth": depth})
        cases.append({"shifts_mm": shifts, "fits": fits})
    choices = [(f["per_frame_third_derivative_per_mm2"], i, j)
               for i, case in enumerate(cases) for j, f in enumerate(case["fits"]) if f["status"] == "attained"]
    best = min(choices)
    need(Q(result["pair_minimum_per_mm2"][0]) <= best[0], "compatible lower and improved upper")
    return {"status": "PASS", "phase": "post_capture_witness_refinement", "study_sha256": study_pin,
            "allowed_width_mm": allowed, "per_frame_upper_per_mm2": best[0], "best_case": list(best[1:]),
            "candidates": cases}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--study-sha256", required=True)
    print(encode(compare(cli.parse_args().study_sha256)).decode(), end="")
