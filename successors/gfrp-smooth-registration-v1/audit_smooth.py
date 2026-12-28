"""Verify the shift cover and twice-averaged smooth witnesses independently."""

from bisect import bisect_right
from fractions import Fraction as Q
from itertools import combinations, pairwise
from math import prod

from audit_relative import probe_roster, superlevel
from run_bow import digest, need, read


def independent_stencils(plan, core):
    a, b = core
    n = plan["contrast_grid_intervals"]
    mesh = [((n-i)*a+i*b)/n for i in range(n+1)]
    shapes = set(combinations(mesh, 4))
    for d in map(Q, plan["local_stencil_steps_mm"]):
        x = a
        while x+3*d <= b:
            shapes.add((x, x+d, x+2*d, x+3*d))
            x += d
    return shapes


def support(raw, shapes):
    terms = [tuple(map(Q, t)) for t in raw]
    need(len(terms) == 4 and tuple(x for x, _ in terms) in shapes, "registered four-point stencil")
    need(all(sum(w*x**power for x, w in terms) == 0 for power in (0, 1, 2))
         and sum(w for _, w in terms if w > 0) == 1, "unit positive mass and quadratic cancellation")
    weight = abs(sum(w*x**3 for x, w in terms))/3
    need(weight > 0, "positive derivative scale")
    return terms, weight


def score(frames, stencil, shift, allowed):
    terms, weight = stencil
    a, b = frames
    contrast = sum(w*(b.at(x+shift)-a.at(x)) for x, w in terms)
    return (contrast-allowed)/weight


def verify_leaf(frames, terms, a, b, allowed, minimum):
    cut = {a, b}
    for stencil, _ in terms:
        for x, _ in stencil:
            cut.update(y-x for y in frames[1].positions if a < y-x < b)
    endpoints = [tuple(score(frames, s, d, allowed) for s in terms) for d in sorted(cut)]
    hit = False
    for left, right in pairwise(endpoints):
        above = sorted(r for u, v in zip(left, right, strict=True)
                       if (r := superlevel(u, v, minimum)) is not None)
        need(above and above[0][0] == 0 and max(high for _, high in above) == 1
             and (len(above) == 1 or above[1][0] <= above[0][1]), "continuous relative-shift coverage")
        below = [superlevel(-u, -v, -minimum) for u, v in zip(left, right, strict=True)]
        if all(r is not None for r in below):
            hit |= max(low for low, _ in below) <= min(high for _, high in below)
    need(hit, "attained finite-support envelope minimum")
    return len(cut)-1


def verify_projection(plan, frames, core, radius, allowed, result):
    shapes = independent_stencils(plan, core)
    a, b = frames

    def full(d):
        gap = {x: b.at(x+d)-a.at(x) for xs in shapes for x in xs}
        best = Q(0)
        for xs in shapes:
            raw = [1/prod(x-y for y in xs if y != x) for x in xs]
            norm = sum(abs(w) for w in raw)/2
            # Unnormalized divided differences return the cubic coefficient.
            best = max(best, 3*(abs(sum(w*gap[x] for x, w in zip(xs, raw, strict=True)))-norm*allowed))
        return best

    anchor = support(result["nominal_support"], shapes)
    nominal = full(Q(0))
    need(result["supports"] == len(shapes) and nominal == Q(result["nominal_value_per_mm2"])
         and nominal == max(Q(0), score(frames, anchor, Q(0), allowed)), "same nominal finite grid")
    spans = {}
    cursor, count = -2*radius, 0
    for leaf in result["leaves"]:
        lo, hi = map(Q, leaf["shift_mm"])
        need(lo == cursor < hi <= 2*radius, "ordered continuous shift cover")
        stencil = support(leaf["support"], shapes)
        value = Q(leaf["contrast_minimum_per_mm2"])
        count += verify_leaf(frames, (anchor, stencil), lo, hi, allowed, value)
        cursor = hi
        spans[lo, hi] = value
    budget = plan["maximum_relative_shift_splits"]
    mids, splits = probe_roster(spans, radius, budget)
    shift = Q(result["best_relative_shift_mm"])
    need(cursor == 2*radius and str(shift) in mids and splits == result["splits"]
         and len(spans) == splits+1, "complete registered dyadic cover")
    lower, upper = max(Q(0), min(spans.values())), full(shift)
    need(0 <= lower <= upper <= nominal and [lower, upper] == list(map(Q, result["minimum_grid_per_mm2"]))
         and (upper-lower <= Q(plan["contrast_bound_width_per_mm2"]) or splits == budget),
         "verified projected lower certificate and stopping rule")
    return lower, shift, count


class CumulativeMoments:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.integral, self.moment = [Q(0)], [Q(0)]
        for (a, b), (u, v) in zip(pairwise(x), pairwise(y), strict=True):
            area = (b-a)*(u+v)/2
            self.integral.append(self.integral[-1]+area)
            self.moment.append(self.moment[-1]+a*area+(b-a)**2*(u+2*v)/6)

    def values(self, x):
        xs, ys = self.x, self.y
        i = min(len(xs)-2, max(0, bisect_right(xs, x)-1))
        dt = x-xs[i]
        y = ys[i]+(ys[i+1]-ys[i])*dt/(xs[i+1]-xs[i])
        area = dt*(ys[i]+y)/2
        moment = xs[i]*area+dt**2*(ys[i]+2*y)/6
        return y, x*(self.integral[i]+area)-self.moment[i]-moment


def verified_trial(moment, r, depth, allowed):
    edge = 2*r
    x = moment.x
    grid = sorted({*x, *(q-edge for q in x if x[0] < q-edge < x[-1]),
                   *(q+edge for q in x if x[0] < q+edge < x[-1])})

    def residual(t):
        y, center = moment.values(t)
        outer = moment.values(t-edge)[1]+moment.values(t+edge)[1]
        return y-(outer-2*center)/(edge**2)

    def control(a, b, u, v):
        d = (b-a)/3
        first = 27*residual(a+d)-8*u-v
        second = 27*residual(b-d)-u-8*v
        return u, (2*first-second)/18, (2*second-first)/18, v

    values = [residual(t) for t in grid]
    observed = max(values)-min(values)
    segments = [control(a, b, u, v) for (a, b), (u, v) in zip(pairwise(grid), pairwise(values), strict=True)]
    bound = max(3*abs(w-3*z+3*v-u)/(b-a)**3 for (a, b), (u, v, z, w) in
                zip(pairwise(grid), segments, strict=True))
    low, high = min(min(c) for c in segments), max(max(c) for c in segments)
    used = 0
    if observed <= allowed < high-low:
        used = depth
        n = 1 << depth
        low, high = min(values), max(values)
        for a, b in pairwise(grid):
            width = (b-a)/n
            last = residual(a)
            for i in range(n):
                sub_left, sub_right = a+i*width, a+(i+1)*width
                following = residual(sub_right)
                c = control(sub_left, sub_right, last, following)
                low, high = min(low, *c), max(high, *c)
                last = following
    status = "attained" if high-low <= allowed else "excluded_witness" if observed > allowed else "unresolved_witness"
    return (bound, low, high, observed, len(segments), used, status)


def audit(plan, parent_plan, context, old, marker, path, read_inputs):
    study = read(path)
    frames, strip, core, radius, allowed = read_inputs(parent_plan, context, old)
    need(all(study[k] == v for k, v in marker.items()) and Q(study["allowed_width_mm"]) == allowed,
         "same measured pair and residual band")
    lower, d, count = verify_projection(plan, frames, core, radius, allowed, study["projected"])
    quadratic = min(old["pair_witnesses"], key=lambda p: Q(p["scale_deviation"]))
    expected = list(dict.fromkeys(((Q(0), Q(0)), tuple(map(Q, quadratic["shifts_mm"])), (-d/2, d/2))))
    choices = []
    checked = pieces = 0
    for i, (trial, shifts) in enumerate(zip(study["trials"], expected, strict=True)):
        need(tuple(map(Q, trial["shifts_mm"])) == shifts and all(abs(s) <= radius for s in shifts),
             "admitted full-strip shifts")
        knots = set(strip)
        for s, frame in zip(shifts, frames, strict=True):
            knots.update(x-s for x in frame.positions if strip[0] < x-s < strip[1])
        xs = sorted(knots)
        gap = [frames[1].at(x+shifts[1])-frames[0].at(x+shifts[0]) for x in xs]
        moment = CumulativeMoments(xs, gap)
        for j, (record, r) in enumerate(zip(trial["results"], map(Q, plan["smoothing_half_widths_mm"]), strict=True)):
            result = verified_trial(moment, r, plan["residual_subdivision_depth"], allowed)
            expected_record = (Q(record["per_frame_third_derivative_per_mm2"]),
                               *map(Q, record["residual_range_enclosure_mm"]), Q(record["sample_width_mm"]),
                               record["pieces"], record["subdivision_depth"], record["status"])
            need(r == Q(record["half_width_mm"]) and result == expected_record,
                 "independent moment and cubic control identities")
            checked += 1
            pieces += record["pieces"]
            if result[-1] == "attained":
                choices.append((result[0], i, j))
    best = min(choices) if choices else None
    a, b = study["pair_minimum_per_mm2"]
    need(Q(a) == lower == Q(study["five_frame_lower_per_mm2"])
         and (None if b is None else Q(b)) == (None if best is None else best[0])
         and study["best_trial"] == (None if best is None else list(best[1:])), "same full-strip bracket")
    return {"status": "PASS", "study_sha256": digest(path), "relative_shift_leaves": len(study["projected"]["leaves"]),
            "contrast_pieces": count, "witness_candidates": checked, "witness_cubic_pieces": pieces}
