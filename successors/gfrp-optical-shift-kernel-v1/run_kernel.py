"""Tighten continuous shared-distortion exclusions with translated kernels."""

import argparse
from bisect import bisect_right
from fractions import Fraction as Q
from functools import cache
from itertools import combinations, pairwise
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("gfrp-shared-optics-v1")
RECEIPT = OWNER / "docs/results/2026/12-02/gfrp-shared-optics-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("protocol.json", "README.md", "run_kernel.py", "audit_kernel.py", "tests/test_kernel.py")

sys.path.insert(0, str(PARENT))
import run_optics as optics
from run_optics import claim, digest, encode, need, pair_key, read


def bind():
    plan = read(HERE / "protocol.json")
    pin = plan["shared_optics_receipt_sha256"]
    need(digest(RECEIPT) == pin, "pinned shared-optics receipt")
    receipt = read(RECEIPT)
    span = receipt["post_capture_necessary_shift_span"]
    need(receipt["status"] == receipt["independent_audit"]["status"] == span["status"] == "PASS"
         and receipt["byte_identical_replay"]
         and all(digest(OWNER / p) == h for p,h in receipt["files_sha256"].items())
         and digest(OWNER / span["script"]) == span["script_sha256"], "verified shared-optics sources")
    old_freeze, old_result = PARENT / "freeze.json", PARENT / "results/study.json"
    _, frame, _, reference, method = optics.bind()
    need(digest(old_freeze) == receipt["freeze_sha256"] and read(old_freeze) == method
         and digest(old_result) == receipt["study_sha256"] == span["study_sha256"], "pinned shared-optics study")
    old = read(old_result)
    prior_span = span["models"]["comparison"]
    need(Q(prior_span["cap_per_mm2"]) == reference, "same reference cap")
    freeze = {"study": plan["study"], "shared_optics_receipt_sha256": pin,
              "files_sha256": {name: digest(HERE / name) for name in FILES}}
    return plan, frame, old, Q(prior_span["minimum_span_mm"]), reference, freeze


def uniform_spacing(xs):
    if len(xs) == 4 and len({b-a for a,b in pairwise(xs)}) == 1:
        return xs[1]-xs[0]
    return None


def norm(h, d):
    if d <= h:
        return 3*h*h*d/8-d**3/24
    return h**3/2-max(3*h-d, Q(0))**3/48


@cache
def tangents(h, steps):
    nodes = [h*i/steps for i in range(3*steps+1)]
    lines = []
    for d in nodes:
        slope = (3*h*h-d*d)/8 if d <= h else (3*h-d)**2/16
        lines.append((slope, norm(h,d)-slope*d))
    edges = tuple((b1-b0)/(m0-m1) for (m0,b0),(m1,b1) in pairwise(lines))
    need(list(edges) == sorted(set(edges)), "ordered tangent switches")
    return edges, lines


def roster(core, spacing):
    a,b = core
    return [tuple(a+(i+k*j)*spacing for k in range(4))
            for j in range(1, int((b-a)//(3*spacing))+1)
            for i in range(int((b-a)//spacing)-3*j+1)]


def choose(pair, supports, allowed, radius, count):
    nodes = sorted({x for xs in supports for x in xs})
    a,b = pair
    left = [a.at(x) for x in nodes]
    picked = set()
    for i in range(count+1):
        d = -2*radius+4*radius*i/count
        values = {x:b.at(x+d)-y for x,y in zip(nodes,left,strict=True)}
        strongest = Q(0), ()
        for xs in supports:
            p,q,r,s = (values[x] for x in xs)
            gap = abs((-p+3*q-3*r+s)/4)-allowed
            h = xs[1]-xs[0]
            scale = norm(h,abs(d)) if d else 3*h*h/8
            strongest = max(strongest, (gap/scale,xs))
        if strongest[0] > 0:
            picked.add(strongest[1])
    return picked


def trace(plan, frames, xs, radius):
    terms = tuple(zip(xs,optics.divided_weights(xs),strict=True))
    h = uniform_spacing(xs)
    if h is None:
        return optics.trace(frames,(terms,*optics.scales(terms)),radius)
    edges, lines = tangents(h,plan["tangent_steps_per_knot"])
    a,b = frames
    stops = {-2*radius,Q(0),2*radius}
    stops.update(sign*edge for edge in edges if edge < 2*radius for sign in (-1,1))
    for x in xs:
        i = bisect_right(b.positions,x-2*radius)
        j = bisect_right(b.positions,x+2*radius)
        stops.update(y-x for y in b.positions[i:j])
    origin = sum(w*a.at(x) for x,w in terms)
    result = []
    for d in sorted(stops):
        slope, intercept = lines[bisect_right(edges,abs(d))]
        contrast = sum(w*b.at(x+d) for x,w in terms)-origin
        result.append((d,contrast,slope*abs(d)+intercept))
    return result


def bisect_boundary(lower, upper, count, evaluate):
    history = []
    for _ in range(count):
        mid = (lower+upper)/2
        status = evaluate(mid)
        history.append([mid,status])
        if status == "excluded":
            lower = mid
        elif status == "passes_necessary_checks":
            upper = mid
        else:
            break
    return lower, upper, history


def evaluate(plan, frame, previous, prior_span, reference, marker):
    frames, cycles, _, core, radius, width, error, _ = frame
    n = len(frames)
    supports = roster(core,Q(plan["uniform_support_grid_mm"]))
    allowed = {(i,j):(cycles[j]-cycles[i])*width+4*error for i,j in combinations(range(n),2)}
    selected, traces = {}, {}
    for i,j in allowed:
        key = pair_key(i,j)
        inherited = {tuple(map(Q,xs)) for xs in previous["selected_mm"][key]}
        pair = frames[i],frames[j]
        extra = choose(pair,supports,allowed[i,j],radius,plan["shift_selection_intervals"])
        selected[key] = sorted(inherited|extra)
        traces[i,j] = [trace(plan,pair,xs,radius) for xs in selected[key]]
        print(f"Prepared kernel bounds for {cycles[i]}–{cycles[j]}",file=sys.stderr,flush=True)

    @cache
    def at(cap):
        return optics.certificate(plan,traces,allowed,radius,n,cap)

    first, last = Q(previous["excluded_cap"]["cap_per_mm2"]), Q(plan["cap_ceiling_per_mm2"])
    need(at(first)["status"] == "excluded", "old exclusion retained")
    cap_history = []
    if at(last)["status"] == "passes_necessary_checks":
        first,last,cap_history = bisect_boundary(first,last,plan["cap_bisections"],lambda k: at(k)["status"])
    elif at(last)["status"] == "excluded":
        first = last
    comp = at(reference)
    span = None
    if comp["status"] == "passes_necessary_checks":
        domains = {tuple(map(int,k.split("/"))):v for k,v in comp["relative_domains_mm"].items()}

        def check(r):
            return optics.find_shifts(domains,r,n,plan["maximum_shift_graph_nodes"])

        need(check(Q(0))[0] == "excluded", "no solution at zero span")
        lo,hi,history = bisect_boundary(Q(0),radius,plan["span_bisections"],lambda r: check(r)[0])
        span = {"excluded_span_mm": 2*lo, "passing_span_mm": 2*hi,
                "shifts_mm": check(hi)[1], "bisections_radius": history}
    return {**marker, "cycles": cycles, "candidate_uniform_supports": len(supports),
            "selected_mm": selected, "prior_reference_span_mm": prior_span, "reference": comp,
            "last_excluded_cap": at(first), "upper_search_cap": at(last), "cap_bisections": cap_history,
            "reference_span": span}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan,frame,old,prior_span,reference,freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh optical kernel study")
        claim(FREEZE,freeze)
        print(digest(FREEZE))
        return
    need(digest(FREEZE) == args.freeze_sha256 and read(FREEZE) == freeze, "pinned optical kernel method")
    marker = {"study":freeze["study"],"freeze_sha256":args.freeze_sha256}
    first,study = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first,marker)
    else:
        need(read(first) == marker and digest(study) == args.study_sha256, "pinned optical kernel first outcome")
    if args.action == "audit":
        from audit_kernel import audit
        checked = audit(plan,frame,old,prior_span,reference,marker,read(study))
        sys.stdout.buffer.write(encode(checked | {"study_sha256":args.study_sha256}))
        return
    result = evaluate(plan,frame,old,prior_span,reference,marker)
    if args.action == "capture":
        claim(study,result)
    else:
        need(study.read_bytes() == encode(result), "byte-identical optical kernel result")
    print(digest(study))


if __name__ == "__main__":
    main()
