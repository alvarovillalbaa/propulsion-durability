"""Certify continuous exclusions under one stationary DEM_02 distortion."""

import argparse
from bisect import bisect_left, bisect_right
from fractions import Fraction as Q
from itertools import combinations, pairwise
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
JOINT = HERE.with_name("gfrp-joint-smooth-registration-v1")
RECEIPT = OWNER / "docs/results/2026/12-02/gfrp-joint-smooth-registration-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("protocol.json", "README.md", "run_optics.py", "audit_shared_optics.py", "tests/test_shared.py")

sys.path.insert(0, str(JOINT))
import run_joint as parent
from run_joint import claim, digest, encode, need, pair_key, read, solve_offsets
from run_bow import divided_weights, exact_probe


def bind():
    plan = read(HERE / "protocol.json")
    pin = plan["joint_receipt_sha256"]
    need(digest(RECEIPT) == pin, "pinned joint registration receipt")
    receipt = read(RECEIPT)
    need(receipt["status"] == receipt["independent_audit"]["status"] == "PASS" and receipt["byte_identical_replay"]
         and all(digest(OWNER / p) == h for p, h in receipt["files_sha256"].items()), "verified joint source")
    refined = receipt["post_capture_witness_refinement"]
    need(refined["status"] == "PASS" and digest(OWNER / refined["script"]) == refined["script_sha256"],
         "verified independent-distortion cap")
    study = JOINT / "results/study.json"
    need(digest(study) == receipt["study_sha256"] == refined["study_sha256"]
         and digest(JOINT / "freeze.json") == receipt["freeze_sha256"], "pinned joint outcome")
    _, _, plan_old, context, _, triple, method = parent.bind()
    need(read(JOINT / "freeze.json") == method, "same joint method")
    frames = parent.source_inputs(plan_old, context, triple)
    freeze = {"study": plan["study"], "joint_receipt_sha256": pin,
              "files_sha256": {p: digest(HERE / p) for p in FILES}}
    return plan, frames, read(study), Q(refined["per_image_cap_per_mm2"]), freeze


def kernel(terms, x):
    return sum(w*max(Q(0), y-x)**2 for y, w in terms)/2


def scales(terms):
    if len(terms) == 3:
        return None, abs(sum(w*x*x for x, w in terms))/2
    xs = [x for x, _ in terms]
    points = set(xs)
    for a, b in pairwise(xs):
        u, v = (-sum(w*max(Q(0), y-x) for y, w in terms) for x in (a, b))
        if u*v < 0:
            points.add(a+(b-a)*u/(u-v))
    values = [kernel(terms, x) for x in sorted(points)]
    need(min(values) == 0, "nonnegative fourth-point Peano kernel")
    return sum(w*x**3 for x, w in terms)/3, sum(abs(b-a) for a, b in pairwise(values))


def roster(plan, core):
    a, b = core
    n = plan["coarse_intervals"]
    coarse = [a+(b-a)*i/n for i in range(n+1)]
    all_support = {}
    for size in (3, 4):
        shapes = set(combinations(coarse, size))
        for d in map(Q, plan["local_steps_mm"]):
            shapes.update(tuple(a+(i+j)*d for j in range(size)) for i in range(int((b-a)//d)+2-size))
        for xs in sorted(shapes):
            terms = tuple(zip(xs, divided_weights(xs), strict=True))
            mass, variation = scales(terms)
            need(variation > 0 and (mass is None or mass > 0), "positive contrast coefficient")
            all_support[xs] = terms, mass, variation
    return all_support


def displacement(mass, variation, shift):
    val = variation*abs(shift)
    return val if mass is None else min(mass, val)


def select(frames, supports, allowed, radius, count):
    a, b = frames
    early = {x: a.at(x) for xs in supports for x in xs}
    chosen = set()
    for i in range(count+1):
        d = -2*radius+4*radius*i/count
        delta = {x: b.at(x+d)-v for x, v in early.items()}
        ranked = {3: None, 4: None}
        for xs, (terms, mass, tv) in supports.items():
            net = abs(sum(w*delta[x] for x, w in terms))-allowed
            denom = displacement(mass, tv, d) if d else tv
            value = (net/denom, xs)
            order = len(xs)
            if ranked[order] is None or value > ranked[order]:
                ranked[order] = value
        chosen.update(record[1] for record in ranked.values())
    return sorted(chosen)


def trace(frames, item, radius):
    terms, mass, tv = item
    a, b = frames
    shifts = {-2*radius, Q(0), 2*radius}
    if mass is not None and mass/tv < 2*radius:
        shifts.update((-mass/tv, mass/tv))
    for x, _ in terms:
        i = bisect_right(b.positions, x-2*radius)
        j = bisect_left(b.positions, x+2*radius)
        shifts.update(y-x for y in b.positions[i:j])
    base = sum(w*a.at(x) for x, w in terms)
    return [(d, sum(w*b.at(x+d) for x, w in terms)-base, displacement(mass, tv, d))
            for d in sorted(shifts)]


def allowed_segments(samples, cap, width):
    keep = []
    for (a, c, u), (b, d, v) in pairwise(samples):
        lo, hi = Q(0), Q(1)
        for sign in (-1, 1):
            e, f = sign*c-width-cap*u, sign*d-width-cap*v
            if e > 0 and f > 0:
                hi = Q(-1)
                break
            if e > 0:
                lo = max(lo, e/(e-f))
            elif f > 0:
                hi = min(hi, -e/(f-e))
        if lo > hi:
            continue
        cand = a+(b-a)*lo, a+(b-a)*hi
        if keep and keep[-1][1] == cand[0]:
            keep[-1] = keep[-1][0], cand[1]
        else:
            keep.append(cand)
    return keep


def intersection(a, b):
    result = []
    i = j = 0
    while i < len(a) and j < len(b):
        lo, hi = max(a[i][0], b[j][0]), min(a[i][1], b[j][1])
        if lo <= hi:
            result.append((lo, hi))
        if a[i][1] < b[j][1]:
            i += 1
        else:
            j += 1
    return result


def find_shifts(domains, radius, n, limit):
    visits = 0

    def search(spans):
        nonlocal visits
        if not all(spans.values()):
            return "excluded", None
        if visits >= limit:
            return "unresolved", None
        visits += 1
        edges = [(i, n, radius) for i in range(n)] + [(n, i, radius) for i in range(n)]
        for (i, j), intervals in spans.items():
            edges.extend(((i, j, intervals[-1][1]), (j, i, -intervals[0][0])))
        result = solve_offsets(n+1, edges)
        if "offsets_mm" not in result:
            return "excluded", None
        x = result["offsets_mm"]
        shifts = [v-x[-1] for v in x[:-1]]
        for (i, j), intervals in spans.items():
            if any(a <= shifts[j]-shifts[i] <= b for a, b in intervals):
                continue
            pending = False
            for band in intervals:
                state, witness = search({**spans, (i, j): [band]})
                if state == "passes_necessary_checks":
                    return state, witness
                pending |= state == "unresolved"
            return ("unresolved" if pending else "excluded"), None
        return "passes_necessary_checks", shifts

    status, witness = search(domains)
    return status, witness, visits


def certificate(plan, traces, allowed, radius, n, cap):
    domains = {}
    for pair, series in traces.items():
        spans = [(-2*radius, 2*radius)]
        for record in series:
            spans = intersection(spans, allowed_segments(record, cap, allowed[pair]))
            if not spans:
                break
        domains[pair] = spans
    answer, witness, visits = find_shifts(domains, radius, n, plan["maximum_shift_graph_nodes"])
    return {"cap_per_mm2": cap, "status": answer, "shifts_mm": witness, "graph_nodes": visits,
            "relative_domains_mm": {pair_key(*k): v for k, v in domains.items()}}


def cancellation(frames, pairs, observed, strip, allowed):
    best = next(row for row in observed["shift_candidates"] if row["name"] == observed["best_candidate"])
    shifts = list(map(Q, best["shifts_mm"]))
    return {pair_key(i, j): exact_probe((frames[i], frames[j]), strip, (shifts[i], shifts[j]), allowed[i, j])
            for i, j in pairs if shifts[i] == shifts[j]}


def evaluate(plan, frame, observed, reference, marker):
    frames, cycles, strip, core, radius, width, error, _ = frame
    n = len(frames)
    pairs = list(combinations(range(n), 2))
    allowed = {(i, j): (cycles[j]-cycles[i])*width+4*error for i, j in pairs}
    supports = roster(plan, core)
    selected, traces = {}, {}
    for i, j in pairs:
        pair = frames[i], frames[j]
        active = select(pair, supports, allowed[i, j], radius, plan["shift_selection_intervals"])
        selected[pair_key(i, j)] = active
        traces[i, j] = [trace(pair, supports[key], radius) for key in active]
        print(f"Built shared-optics support for {cycles[i]}–{cycles[j]}", file=sys.stderr, flush=True)

    def check(cap):
        return certificate(plan, traces, allowed, radius, n, cap)

    comp = check(reference)
    bottom = check(Q(0))
    zero = bottom
    top = check(Q(plan["cap_search_ceiling_per_mm2"]))
    history = []
    if bottom["status"] == "excluded" and top["status"] == "passes_necessary_checks":
        for _ in range(plan["cap_bisections"]):
            mid = check((bottom["cap_per_mm2"]+top["cap_per_mm2"])/2)
            history.append([mid["cap_per_mm2"], mid["status"]])
            if mid["status"] == "excluded":
                bottom = mid
            elif mid["status"] == "passes_necessary_checks":
                top = mid
            else:
                break
    elif top["status"] == "excluded":
        bottom = top
    return {**marker, "cycles": cycles, "supports": len(supports), "selected_mm": selected, "comparison": comp,
            "zero_control": zero, "excluded_cap": bottom if bottom["status"] == "excluded" else None,
            "passing_relaxation_cap": top if top["status"] == "passes_necessary_checks" else None,
            "bisections": history, "archived_cancellation": cancellation(frames, pairs, observed, strip, allowed)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan, frame, observed, reference, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh shared optics study")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    need(digest(FREEZE) == args.freeze_sha256 and read(FREEZE) == freeze, "pinned shared optics method")
    marker = {"study": freeze["study"], "freeze_sha256": args.freeze_sha256}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
    else:
        need(read(first) == marker and digest(result) == args.study_sha256, "pinned shared optics capture")
    if args.action == "audit":
        from audit_shared_optics import audit
        print(encode(audit(plan, frame, observed, reference, marker, result, roster)).decode(), end="")
        return
    value = evaluate(plan, frame, observed, reference, marker)
    if args.action == "capture":
        claim(result, value)
    else:
        need(result.read_bytes() == encode(value), "byte-identical shared optics replay")
    print(digest(result))


if __name__ == "__main__":
    main()
