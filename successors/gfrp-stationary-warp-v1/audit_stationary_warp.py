"""Verify exact spline witnesses and restricted-sample dual exclusions."""

from bisect import bisect_right
from collections import defaultdict
from fractions import Fraction as Q
from itertools import combinations, pairwise

from run_bow import digest, need, read


def gain_basis(x, a, b):
    q = min(b, x)
    if q <= a:
        return Q(0)
    return (x*x*(q-a)-x*(q*q-a*a)+(q**3-a**3)/3)/2


def chord(y, a, b, values):
    p, q = values
    return ((b-y)*p+(y-a)*q)/(b-a)


def dual_row(data, shifts, cap, key):
    frames, cycles, strip, width, error, knots, _ = data
    if key.startswith("cap:"):
        i = int(key.split(":")[1])
        need(0 <= i < len(knots)-1, "registered jerk bound")
        return {f"j:{i}": Q(1)}, Q(2)
    i, j, y, sign = key.split(":")
    i, j, y, sign = int(i), int(j), Q(y), int(sign)
    a, b = strip
    need(0 <= i < j < len(frames) and a <= y <= b and sign in (-1, 1), "admitted finite point dual")
    coefficients = {"excess": Q(-1)}
    constant = Q(0)
    for k, side in ((i, -1), (j, 1)):
        s = shifts[k]
        f = frames[k]
        constant += side*(f.at(y+s)-chord(y, a, b, (f.at(a+s), f.at(b+s))))
        for cell, (l, r) in enumerate(pairwise(knots)):
            kernel = gain_basis(y+s, l, r)-chord(y, a, b, (gain_basis(a+s, l, r), gain_basis(b+s, l, r)))
            term = side*kernel*cap
            constant += term
            name = f"j:{cell}"
            coefficients[name] = coefficients.get(name, Q(0))-sign*term
        if k:
            for col, weight in enumerate(((b-y)/(b-a), (y-a)/(b-a))):
                coefficients[f"a:{k}:{col}:-1"] = -sign*side*weight
                coefficients[f"a:{k}:{col}:1"] = sign*side*weight
    h = (cycles[j]-cycles[i])*width if sign == 1 else Q(0)
    return coefficients, h+2*error-1-sign*constant


def verify_dual(data, shifts, case, cap):
    seen = set()
    sums = defaultdict(Q)
    bound = Q(0)
    for key, raw in case["dual"]:
        w = Q(raw)
        need(w > 0 and key not in seen, "positive unique certified dual rows")
        seen.add(key)
        row, value = dual_row(data, shifts, cap, key)
        bound += w*value
        for n, v in row.items():
            sums[n] += w*v
    need(sums["excess"] == -1 and all(v >= 0 for k, v in sums.items() if k != "excess")
         and -bound-1 == Q(case["lower_excess_mm"]) > 0, "positive exact finite-family exclusion")
    return len(seen)


class CumulativeJerk:
    def __init__(self, x, jerk):
        self.x, self.jerk = x, jerk
        self.moments = [(Q(0), Q(0), Q(0))]
        for current, (a, b) in zip(jerk, pairwise(x), strict=True):
            self.moments.append(tuple(v+current*(b**p-a**p)/p
                                      for p, v in enumerate(self.moments[-1], 1)))

    def at(self, x):
        cell = min(len(self.jerk)-1, bisect_right(self.x, x)-1)
        need(cell >= 0 and x <= self.x[-1], "complete cubic support")
        a = self.x[cell]
        m0, m1, m2 = (old+self.jerk[cell]*(x**p-a**p)/p
                      for p, old in enumerate(self.moments[cell], 1))
        return (m0*x*x-2*m1*x+m2)/2


def verify_upper(plan, data, shifts, case, cap):
    frames, cycles, strip, width, error, knots, _ = data
    a, b = strip
    witness = case["witness"]
    jerk = list(map(Q, witness["third_derivative_per_mm2"]))
    terms = [tuple(map(Q, record)) for record in witness["axial_endpoints_mm"]]
    need(len(jerk) == len(knots)-1 and max(map(abs, jerk)) <= cap
         and len(terms) == len(frames) and terms[0] == (Q(0), Q(0)), "admitted shared spline and affine witness")
    curve = CumulativeJerk(knots, jerk)
    ends = []
    for f, s, (u, v) in zip(frames, shifts, terms, strict=True):
        ends.append((u-f.at(a+s)+curve.at(a+s), v-f.at(b+s)+curve.at(b+s)))

    def corrected(k, y):
        x = y+shifts[k]
        return frames[k].at(x)-curve.at(x)+chord(y, a, b, ends[k])

    def control(i, j, lo, hi, p, q):
        d = (hi-lo)/3
        x, y = [corrected(j, z)-corrected(i, z) for z in (lo+d, hi-d)]
        u, v = 27*x-8*p-q, 27*y-p-8*q
        return p, (2*u-v)/18, (2*v-u)/18, q

    pairs = list(combinations(range(len(frames)), 2))
    need(set(case["continuous_pairs"]) == {f"{i}/{j}" for i, j in pairs}, "all ten purported continuous pairs")
    pieces = 0
    for i, j in pairs:
        x = {a, b}
        for k in (i, j):
            x.update(p-shifts[k] for p in (*frames[k].positions, *knots) if a < p-shifts[k] < b)
        ordered = sorted(x)
        extrema = []
        l, h = -2*error, (cycles[j]-cycles[i])*width+2*error
        points = [corrected(j, y)-corrected(i, y) for y in ordered]
        for (lo, hi), (u, v) in zip(pairwise(ordered), pairwise(points), strict=True):
            controls = control(i, j, lo, hi, u, v)
            if min(controls) >= l and max(controls) <= h:
                extrema += controls
                continue
            n = 1 << plan["residual_subdivision_depth"]
            cell = (hi-lo)/n
            previous = u
            for p in range(n):
                x0, x1 = lo+p*cell, lo+(p+1)*cell
                following = corrected(j, x1)-corrected(i, x1)
                extrema += control(i, j, x0, x1, previous, following)
                previous = following
        row = case["continuous_pairs"][f"{i}/{j}"]
        need([min(extrema), max(extrema)] == list(map(Q, row["enclosure_mm"]))
             and l <= min(extrema) <= max(extrema) <= h
             and row["pieces"] == len(ordered)-1, "stationary warp passes whole-strip residual band")
        pieces += len(ordered)-1
    return pieces


def audit(plan, data, reference, marker, path):
    outcome = read(path)
    need(all(outcome[k] == v for k, v in marker.items())
         and list(map(Q, outcome["knots_mm"])) == data[-2], "same source study and spline grid")
    caps = [reference if c == "reference" else Q(c) for c in plan["derivative_caps"]]
    counts = {"attained": 0, "excluded_spline_family": 0, "unresolved": 0}
    quad = dual = 0
    for name, result in zip(plan["template_names"], outcome["templates"], strict=True):
        shifts = list(map(Q, result["shifts_mm"]))
        need(result["template"] == name and shifts == data[-1][name], "same lateral shift template")
        cases = result["cases"]
        need(0 < len(cases) <= len(caps) and (len(cases) == len(caps) or cases[-1]["status"] == "attained"),
             "bounded template search")
        for i, case in enumerate(cases):
            cap = caps[i]
            need(cap == Q(case["cap_per_mm2"]) and len(case["rounds"]) <= plan["maximum_constraint_rounds"],
                 "same derivative and finite-search budgets")
            status = case["status"]
            counts[status] += 1
            if status == "attained":
                need(i == len(cases)-1, "stop at first continuous witness")
                quad += verify_upper(plan, data, shifts, case, cap)
            elif status == "excluded_spline_family":
                dual += verify_dual(data, shifts, case, cap)
            else:
                need(isinstance(case["detail"], str) and case["detail"], "preserved scientific uncertainty")
    return {"status": "PASS", "study_sha256": digest(path), "outcomes": counts,
            "cubic_pieces_checked": quad, "dual_terms_checked": dual}
