"""Bracket a common quadratic correction by exact two-variable projections."""

import argparse
from fractions import Fraction as Q
from functools import lru_cache
from itertools import combinations, pairwise, product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("gfrp-autonomous-front-tilt-drift-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/gfrp-autonomous-front-tilt-drift-verification.json"
FREEZE = HERE / "freeze.json"
STUDY = HERE / "results/study.json"

sys.path.insert(0, str(PARENT))
import run_tilt_drift as parent
from run_tilt_drift import PHASES, claim, digest, encoded, load, primary, prior, require


def bind():
    plan = load(HERE / "protocol.json")
    pin = plan["parent_receipt_sha256"]
    require(digest(RECEIPT) == pin, "pinned tilt-drift receipt")
    proof = load(RECEIPT)
    require(proof["status"] == proof["independent_audit"]["status"] == "PASS" and proof["byte_identical_replay"],
            "accepted predecessor")
    files = {OWNER / p: h for p,h in proof["files_sha256"].items()} | {RECEIPT: pin}
    for path, want in files.items():
        require(path.resolve() == path and path.is_relative_to(OWNER) and digest(path) == want, "confined pinned sources")
    _, inputs, captured, cert, frozen = parent.bind()
    require(load(parent.FREEZE) == frozen and digest(parent.FREEZE) == proof["freeze_sha256"]
            and digest(parent.STUDY) == proof["study_sha256"], "retained audited tilt drift")
    files_to_hash = ("README.md", "protocol.json", "run_autonomous_bow.py", "audit_autonomous_bow.py")
    freeze = {"study": plan["study"], "source_sha256": {str(p.relative_to(OWNER)): h for p,h in files.items()},
              "files_sha256": {n: digest(HERE/n) for n in files_to_hash}}
    return plan, inputs, captured, cert, freeze


def project(rows, cap):
    """Eliminate tilt. Rows represent a*h+b*q+c <= 0."""
    lower, upper = {}, {}
    projected = []
    for row in rows:
        a,b,c = row
        if a < 0:
            lower[(-b/a,-c/a)] = row
        elif a > 0:
            upper[(b/a,c/a)] = row
        else:
            projected.append((b,c,(row,)))
    require(lower and upper, "tilt is bounded on both sides by the strip endpoints")
    left, minus_right = primary.envelope(lower), primary.envelope(upper)
    events = sorted(set(left.knots) | set(minus_right.knots))
    for bow in (events[0]-1 if events else Q(0), *events):
        a,b = left.support(bow), minus_right.support(bow)
        projected.append((a[0]+b[0], a[1]+b[1], (lower[a],upper[b])))
    lo, hi = -cap, cap
    lo_rows = ((Q(0), Q(-1), -cap),)
    hi_rows = ((Q(0), Q(1), -cap),)
    for m,b,selected in projected:
        if m == 0:
            if b > 0:
                return {"status": "excluded", "constant_contradiction": selected}
            continue
        q = -b/m
        if m < 0 and q > lo:
            lo,lo_rows = q,selected
        if m > 0 and q < hi:
            hi,hi_rows = q,selected
    certificate = {"bow_endpoints_mm": [lo,hi], "lower_rows": lo_rows, "upper_rows": hi_rows}
    if lo > hi:
        return {"status": "excluded", **certificate}
    q = min(max(Q(0),lo),hi)
    h = (left.at(q)-minus_right.at(q))/2
    return {"status": "bounded", "closest_bow_mm": q, "tilt_mm": h, **certificate}


def polyline(a, b, anchor, lever):
    return tuple(((y-anchor)/lever,a.at(y)-b.at(y)) for y in sorted(set(a.positions)|set(b.positions)))


def inequality(u, residual, sign):
    return sign*u, sign*u*u, residual


def maximum(points, sign, h, q):
    """Attain the exact maximum, including interior stationary locations."""
    def value(u,r):
        return r+sign*(h*u+q*u*u)

    best = max((value(u,r),u,r) for u,r in points)
    curvature = sign*q
    if curvature < 0:
        for (u,r),(v,s) in pairwise(points):
            slope = (s-r)/(v-u)
            x = -(slope+sign*h)/(2*curvature)
            if u < x < v:
                z = r+(x-u)*slope
                best = max(best,(value(x,z),x,z))
    return best


def chain_maxima(orders, edges, signs, h, q):
    phases = []
    for order in orders:
        adjacent = [maximum(edges(i,j),signs[i]-signs[j],h,q) for i,j in pairwise(order)]
        gap,a,b = max((sum(x[0] for x in adjacent[i:j]),i,j) for i,j in combinations(range(len(order)), 2))
        terms = [inequality(x[1],x[2],signs[i]-signs[j])
                 for (i,j),x in zip(pairwise(order),adjacent,strict=True)]
        phases.append((gap, adjacent, tuple(map(sum,zip(*terms[a:b],strict=True)))))
    return phases


def witness(orders, maxima, e):
    phases = {}
    for name,order,(d,adjacent,_) in zip(PHASES,orders,maxima,strict=True):
        step = (2*e-d)/(len(order)+1)
        require(step > 0, "strict continuous comparison slack")
        shifts = {order[0]:-e}
        for (i,j),(gap,_,_) in zip(pairwise(order),adjacent,strict=True):
            shifts[j] = max(-e,shifts[i]+gap+step)
        require(all(abs(o) <= e for o in shifts.values()), "translation allowance for all frames")
        phases[name] = {"order": order, "translations_mm": {str(i):u for i,u in shifts.items()},
                        "chain_demand_mm": d, "adjacent_maxima": [{"value_mm": v,"normalized_y": u} for v,u,_ in adjacent]}
    return phases


def upper(plan, orders, edges, signs, cap, e):
    margin = 2*e-Q(plan["strict_chain_margin_mm"])
    rows = {inequality(u,r-margin,signs[i]-signs[j]) for order in orders for i,j in pairwise(order) for u,r in edges(i,j)}
    for step in range(plan["maximum_refinement_steps"]+1):
        result = project(sorted(rows), cap)
        if result["status"] == "excluded":
            return {"status": "unresolved", "reason": "tightened shared-clock system has no point", "refinements": step}
        h,q = result["tilt_mm"],result["closest_bow_mm"]
        maxima = chain_maxima(orders, edges, signs, h, q)
        if all(d<2*e for d,_,_ in maxima):
            return {"status": "attained", "tilt_mm": h, "edge_bow_mm": q, "refinements": step,
                    "witnesses": witness(orders,maxima,e)}
        for d,_,(a,b,c) in maxima:
            if d >= 2*e:
                require((a,b,c-margin) not in rows, "strict violation generates a new necessary cut")
                rows.add((a,b,c-margin))
    return {"status": "unresolved", "reason": "refinement budget", "refinements": plan["maximum_refinement_steps"]}


def evaluate(plan, inputs, captured, cert, marker):
    frames, profiles, phases, schedule, pairs, clock, top = parent.setup(inputs,captured,cert,prior.read)
    tilt = inputs[0]
    anchor,lever = map(Q,(tilt["tilt_anchor_mm"],tilt["tilt_lever_arm_mm"]))
    curves = [prior.crop(p,anchor-lever,anchor+lever) for p in profiles]
    signs = [s for s,_,_ in frames]
    orders = [schedule[key] for key in PHASES]

    @lru_cache(maxsize=None)
    def edges(i,j):
        return polyline(curves[i],curves[j],anchor,lever)

    cap = Q(plan["edge_bow_bound_mm"])
    states = {}
    for label in plan["translation_benchmarks_mm"]:
        e = Q(label)
        require(0 <= e < top, "benchmark below the static-tilt threshold")
        lower = []
        for axes in product(*[(p,p[::-1]) for p in pairs]):
            rows = [inequality(u,r-2*e,signs[i]-signs[j]) for i,j in axes for u,r in edges(i,j)]
            lower.append({"pairs": axes, **project(rows,cap)})
        allowed = [abs(c["closest_bow_mm"]) for c in lower if c["status"] == "bounded"]
        low = min(allowed,default=None)
        point = upper(plan,orders,edges,signs,cap,e) if allowed else {"status": "excluded_within_bound"}
        if point["status"] == "attained":
            require(low <= abs(point["edge_bow_mm"]), "universal bound stays below the full-strip witness")
        states[label] = {"translation_budget_mm": e, "universal_lower_bound_mm": low, "pair_order_projections": lower,
                         "full_history_upper": point}
    return marker | {"frames": frames, "clock": list(clock), "decisive_pairs_in_time_order": pairs,
                     "source_rows_reopened": sum(len(v.positions) for v in profiles), "cases": states}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, frozen = bind()
    if args.action == "seal":
        require(not STUDY.parent.exists(), "fresh quadratic registration study")
        claim(FREEZE, frozen)
        print(digest(FREEZE))
        return
    require(load(FREEZE) == frozen and digest(FREEZE) == args.freeze_sha256, "pinned quadratic registration freeze")
    marker = {"study": frozen["study"], "freeze_sha256": args.freeze_sha256}
    first = STUDY.with_name("first-attempt.json")
    if args.action == "capture":
        STUDY.parent.mkdir()
        claim(first, marker)
        claim(STUDY, evaluate(*inputs, marker))
        print(digest(STUDY))
        return
    require(load(first) == marker and digest(STUDY) == args.study_sha256, "pinned quadratic registration study")
    if args.action == "replay":
        require(STUDY.read_bytes() == encoded(evaluate(*inputs, marker)), "byte-identical quadratic registration replay")
        print(args.study_sha256)
    else:
        from audit_autonomous_bow import verify
        sys.stdout.buffer.write(encoded(verify(*inputs,load(STUDY)) | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
