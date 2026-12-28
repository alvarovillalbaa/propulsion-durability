"""Bound nonquadratic axial correction at nominal scale on DEM_02."""

import argparse
from bisect import bisect_left, bisect_right
from fractions import Fraction as Q
from heapq import heappop, heappush
from itertools import combinations, pairwise
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
QUADRATIC = HERE.with_name("gfrp-quadratic-registration-v1")
RECEIPT = OWNER / "docs/results/2026/12-02/gfrp-quadratic-registration-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("protocol.json", "README.md", "run_smooth.py", "audit_smooth.py", "tests/test_smooth.py")
sys.path.insert(0, str(QUADRATIC))
import run_bow as parent
from run_bow import claim, digest, divided_weights, encode, need, read


def bind():
    plan = read(HERE / "protocol.json")
    pin = plan["quadratic_receipt_sha256"]
    need(digest(RECEIPT) == pin, "pinned quadratic-registration receipt")
    receipt = read(RECEIPT)
    need(receipt["status"] == receipt["independent_audit"]["status"] == "PASS"
         and receipt["byte_identical_replay"]
         and all(digest(OWNER / p) == h for p, h in receipt["files_sha256"].items()), "verified quadratic inputs")
    result = QUADRATIC / "results/study.json"
    need(digest(result) == receipt["study_sha256"] and digest(QUADRATIC / "freeze.json") == receipt["freeze_sha256"],
         "pinned quadratic capture")
    _, parent_plan, context, _, _, method = parent.bind()
    need(read(QUADRATIC / "freeze.json") == method, "same quadratic method")
    freeze = {"study": plan["study"], "quadratic_receipt_sha256": pin,
              "files_sha256": {name: digest(HERE / name) for name in FILES}}
    return plan, parent_plan, context, read(result), freeze


def inputs(parent_plan, context, old):
    registration, data, _, rate_width = context[0]
    strip, radius = data[2:4]
    core = strip[0]+radius, strip[1]-radius
    cycles = parent_plan["decisive_pair_cycles"]
    allowed = (cycles[1]-cycles[0])*rate_width+4*Q(registration["reading_allowance_mm"])
    need(allowed == Q(old["allowed_width_mm"]) > 0, "same admissible residual width")
    frames = parent.relative.previous.source_frames(data, parent_plan["specimen"], cycles)
    return frames, strip, core, radius, allowed


def stencils(plan, core):
    lo, hi = core
    n = plan["contrast_grid_intervals"]
    coarse = [lo+(hi-lo)*i/n for i in range(n+1)]
    shapes = set(combinations(coarse, 4))
    for step in map(Q, plan["local_stencil_steps_mm"]):
        for i in range(int((hi-lo)//step)-2):
            shapes.add(tuple(lo+(i+j)*step for j in range(4)))
    return sorted(shapes)


def allowance(terms):
    return abs(sum(w*x**3 for x, w in terms))/3


def supports(plan, core):
    result = []
    for xs in stencils(plan, core):
        terms = tuple(zip(xs, divided_weights(xs), strict=True))
        result.append((terms, allowance(terms)))
    return result


def minimize_two(frames, terms, a, b, allowed):
    early, late = frames
    shifts = {a, b}
    for support in terms:
        for x, _ in support:
            i = bisect_right(late.positions, x+a)
            j = bisect_left(late.positions, x+b)
            shifts.update(y-x for y in late.positions[i:j])
    constants = [(sum(w*early.at(x) for x, w in s)+allowed, allowance(s)) for s in terms]
    samples = [tuple((sum(w*late.at(x+d) for x, w in s)-base)/weight
                     for s, (base, weight) in zip(terms, constants, strict=True))
               for d in sorted(shifts)]
    low = min(map(max, samples))
    for (p, q), (r, s) in pairwise(samples):
        # A crossing is the only possible strict interior minimum.
        if (p-q)*(r-s) < 0:
            low = min(low, p+(r-p)*(p-q)/(p-q-r+s))
    return low


def projection(plan, frames, core, radius, allowed):
    roster = supports(plan, core)
    earlier, later = frames
    baseline = {x: earlier.at(x) for terms, _ in roster for x, _ in terms}

    def at(shift):
        observed = {x: later.at(x+shift)-y for x, y in baseline.items()}
        best = max(((abs(sum(w*observed[x] for x, w in terms))-allowed)/scale, terms)
                   for terms, scale in roster)
        value, terms = best
        sign = 1 if sum(w*observed[x] for x, w in terms) >= 0 else -1
        return max(Q(0), value), tuple((x, sign*w) for x, w in terms)

    value, anchor = at(Q(0))
    best = value, Q(0)
    leaves = [(minimize_two(frames, (anchor, anchor), -2*radius, 2*radius, allowed), -2*radius, 2*radius, anchor)]
    splits = 0
    while (splits < plan["maximum_relative_shift_splits"]
           and best[0]-max(Q(0), leaves[0][0]) > Q(plan["contrast_bound_width_per_mm2"])):
        _, low, high, _ = heappop(leaves)
        mid = (low+high)/2
        for a, b in ((low, mid), (mid, high)):
            d = (a+b)/2
            found, terms = at(d)
            best = min(best, (found, d))
            lower = minimize_two(frames, (anchor, terms), a, b, allowed)
            heappush(leaves, (lower, a, b, terms))
        splits += 1
    lower = max(Q(0), leaves[0][0])
    need(lower <= best[0], "projection enclosure")
    return {"minimum_grid_per_mm2": [lower, best[0]], "best_relative_shift_mm": best[1],
            "nominal_support": anchor, "nominal_value_per_mm2": value, "supports": len(roster), "splits": splits,
            "leaves": [{"shift_mm": [a, b], "support": terms, "contrast_minimum_per_mm2": v}
                       for v, a, b, terms in sorted(leaves, key=lambda x: x[1])]}


class Primitive:
    """Exact first and second antiderivatives of a linearly continued curve."""

    def __init__(self, x, y):
        self.x, self.y = x, y
        self.slopes = [(v-u)/(b-a) for (a, b), (u, v) in zip(pairwise(x), pairwise(y), strict=True)]
        self.first, self.second = [Q(0)], [Q(0)]
        for i, (a, b) in enumerate(pairwise(x)):
            u, v = self.integrate(i, b-a)
            self.first.append(u)
            self.second.append(v)

    def interval(self, x):
        return min(len(self.x)-2, max(0, bisect_right(self.x, x)-1))

    def integrate(self, i, dt):
        y, m = self.y[i], self.slopes[i]
        p, a = self.first[i], self.second[i]
        return p+y*dt+m*dt**2/2, a+p*dt+y*dt**2/2+m*dt**3/6

    def at(self, x):
        i = self.interval(x)
        return self.integrate(i, x-self.x[i])

    def slope(self, x):
        return self.slopes[self.interval(x)]


def subdivide(control, depth):
    if not depth:
        return min(control), max(control)
    rows = [control]
    while len(rows[-1]) > 1:
        rows.append(tuple((a+b)/2 for a, b in pairwise(rows[-1])))
    left = tuple(r[0] for r in rows)
    right = tuple(r[-1] for r in reversed(rows))
    a, b = subdivide(left, depth-1)
    c, d = subdivide(right, depth-1)
    return min(a, c), max(b, d)


def growth(frames, strip, shifts):
    x = sorted({*strip, *(p-s for f, s in zip(frames, shifts, strict=True)
                          for p in f.positions if strip[0] < p-s < strip[1])})
    a, b = frames
    return Primitive(x, [b.at(y+shifts[1])-a.at(y+shifts[0]) for y in x])


def smooth_trial(base, r, depth, allowed):
    x = base.x
    edge = 2*r
    divisor = edge**2
    knots = sorted({*x, *(q+d for q in x for d in (-edge, edge) if x[0] < q+d < x[-1])})
    checked, curv = [], Q(0)
    for q in knots:
        offsets = [base.at(q+d) for d in (-edge, Q(0), edge)]
        i = base.interval(q)
        actual = base.y[i]+base.slopes[i]*(q-x[i])
        derivative, bias = ((a-2*b+c)/divisor for a, b, c in zip(*offsets, strict=True))
        checked.append((actual-bias, derivative))
    controls = []
    for ((a, b), ((ya, da), (yb, db))) in zip(pairwise(knots), pairwise(checked), strict=True):
        mid = (a+b)/2
        raw = base.slope(mid)
        change = (base.slope(mid-edge)-2*raw+base.slope(mid+edge))/divisor
        curv = max(curv, abs(change)/2)
        controls.append((ya, ya+(b-a)*(raw-da)/3, yb-(b-a)*(raw-db)/3, yb))
    points = [y for y, _ in checked]
    observed_width = max(points)-min(points)
    low, high = min(min(c) for c in controls), max(max(c) for c in controls)
    used = 0
    if observed_width <= allowed < high-low:
        used = depth
        bounds = [subdivide(c, depth) for c in controls]
        low, high = min(a for a, _ in bounds), max(b for _, b in bounds)
    outcome = "attained" if high-low <= allowed else "excluded_witness" if observed_width > allowed else "unresolved_witness"
    return {"half_width_mm": r, "per_frame_third_derivative_per_mm2": curv,
            "residual_range_enclosure_mm": [low, high], "sample_width_mm": observed_width,
            "pieces": len(controls), "subdivision_depth": used, "status": outcome}


def evaluate(plan, parent_plan, context, old, marker):
    frames, strip, core, radius, allowed = inputs(parent_plan, context, old)
    projected = projection(plan, frames, core, radius, allowed)
    relative_shift = projected["best_relative_shift_mm"]
    quadratic = min(old["pair_witnesses"], key=lambda p: Q(p["scale_deviation"]))
    trials = []
    for shifts in dict.fromkeys(((Q(0), Q(0)), tuple(map(Q, quadratic["shifts_mm"])),
                                 (-relative_shift/2, relative_shift/2))):
        base = growth(frames, strip, shifts)
        results = [smooth_trial(base, r, plan["residual_subdivision_depth"], allowed)
                   for r in map(Q, plan["smoothing_half_widths_mm"])]
        trials.append({"shifts_mm": shifts, "results": results})
    choices = [(r["per_frame_third_derivative_per_mm2"], i, j)
               for i, t in enumerate(trials) for j, r in enumerate(t["results"]) if r["status"] == "attained"]
    best = min(choices) if choices else None
    lower = projected["minimum_grid_per_mm2"][0]
    need(best is None or lower <= best[0], "ordered feasible curvature bracket")
    return {**marker, "allowed_width_mm": allowed, "projected": projected, "trials": trials,
            "pair_minimum_per_mm2": [lower, None if best is None else best[0]],
            "five_frame_lower_per_mm2": lower, "best_trial": None if best is None else list(best[1:])}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan, parent_plan, context, old, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh smooth registration study")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    need(digest(FREEZE) == args.freeze_sha256 and read(FREEZE) == freeze, "pinned smooth registration method")
    marker = {"study": freeze["study"], "freeze_sha256": args.freeze_sha256}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
    else:
        need(read(first) == marker and digest(result) == args.study_sha256, "pinned smooth registration capture")
    if args.action == "audit":
        from audit_smooth import audit
        print(encode(audit(plan, parent_plan, context, old, marker, result, inputs)).decode(), end="")
        return
    value = evaluate(plan, parent_plan, context, old, marker)
    if args.action == "capture":
        claim(result, value)
    else:
        need(result.read_bytes() == encode(value), "byte-identical smooth registration replay")
    print(digest(result))


if __name__ == "__main__":
    main()
