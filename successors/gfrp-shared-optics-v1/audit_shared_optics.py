"""Independently reconstruct kernel capacities, shift domains and joint exclusions."""

from collections import Counter
from fractions import Fraction as Q
from itertools import combinations, pairwise
from math import prod

from audit_common import audit_point
from audit_relative import superlevel
from run_bow import digest, need, read


def direct_kernel(xs):
    terms = [Q(1)/prod(x-y for y in xs if y != x) for x in xs]
    mass = sum(abs(w) for w in terms)/2
    terms = [w/mass for w in terms]
    for k in range(len(xs)-1):
        need(sum(w*x**k for x, w in zip(xs, terms, strict=True)) == 0, "vanishing lower moments")
    if len(xs) == 3:
        return terms, None, abs(sum(w*x*x for x, w in zip(xs, terms, strict=True)))/2
    area = variation = Q(0)
    for a, b in pairwise(xs):
        values = [(x, w) for x, w in zip(xs, terms, strict=True) if x >= b]
        c0 = sum(w*x*x for x, w in values)/2
        c1 = -sum(w*x for x, w in values)
        c2 = sum(w for _, w in values)/2

        def q(x):
            return c0+c1*x+c2*x*x

        mid = (a+b)/2
        area += (b-a)*(q(a)+4*q(mid)+q(b))/6
        controls = [q(a), q(b)]
        if c2 and a < (stationary := -c1/(2*c2)) < b:
            controls.insert(1, q(stationary))
        need(min(controls) >= 0, "positivity over the whole Peano support")
        variation += sum(abs(u-v) for u, v in pairwise(controls))
    return terms, 2*area, variation


def domain(frames, xs, radius, width, cap):
    a, b = frames
    weights, mass, variation = direct_kernel(xs)
    edges = {-2*radius, Q(0), 2*radius}
    for x in xs:
        edges.update(y-x for y in b.positions if -2*radius < y-x < 2*radius)
    if mass is not None and mass/variation < 2*radius:
        edges.update((-mass/variation, mass/variation))
    points = []
    for d in sorted(edges):
        capacity = abs(d)*variation
        if mass is not None:
            capacity = min(capacity, mass)
        z = sum(w*(b.at(x+d)-a.at(x)) for x, w in zip(xs, weights, strict=True))
        points.append((d, width+cap*capacity-z, width+cap*capacity+z))
    bands = []
    for (a0, v0, w0), (a1, v1, w1) in pairwise(points):
        p, q = superlevel(v0, v1, Q(0)), superlevel(w0, w1, Q(0))
        if p is None or q is None:
            continue
        left, right = max(p[0], q[0]), min(p[1], q[1])
        if left <= right:
            bands.append((a0+(a1-a0)*left, a0+(a1-a0)*right))
    joined = []
    for a0, a1 in bands:
        if joined and joined[-1][1] >= a0:
            joined[-1] = joined[-1][0], max(joined[-1][1], a1)
        else:
            joined.append((a0, a1))
    return joined, len(points)-1


def independently_excluded(ranges, radius, n, limit):
    """Prove disjunctive exclusion with independent all-pairs closure."""
    walked = 0

    def visit(bands):
        nonlocal walked
        if not all(bands.values()):
            return True
        walked += 1
        need(walked <= limit, "independent exclusion search budget")
        size = n+1
        matrix = [[0 if i == j else 4*radius for j in range(size)] for i in range(size)]
        for i in range(n):
            matrix[i][n] = matrix[n][i] = radius
        for (i, j), values in bands.items():
            matrix[i][j], matrix[j][i] = values[-1][1], -values[0][0]
        for k in range(size):
            for i in range(size):
                for j in range(size):
                    matrix[i][j] = min(matrix[i][j], matrix[i][k]+matrix[k][j])
        if any(matrix[k][k] < 0 for k in range(size)):
            return True
        x = matrix[n][:n]
        for key, values in bands.items():
            i, j = key
            if not any(a <= x[j]-x[i] <= b for a, b in values):
                return all(visit({**bands, key: [band]}) for band in values)
        return False

    return visit(ranges), walked


def checked_budget(plan, certificate, selected, frames, cycles, radius, allowed):
    if certificate is None:
        return 0, 0
    cap = Q(certificate["cap_per_mm2"])
    need(cap >= 0, "nonnegative shared-distortion cap")
    ranges = {}
    pieces = 0
    for key, xs in selected.items():
        i, j = map(int, key.split("/"))
        bands = [(-2*radius, 2*radius)]
        for nodes in xs:
            current, checked = domain((frames[i], frames[j]), nodes, radius, allowed[i, j], cap)
            pieces += checked
            # The small interval unions allow a separate direct intersection.
            bands = [(max(a, c), min(b, d)) for a, b in bands for c, d in current if max(a, c) <= min(b, d)]
            if not bands:
                break
        saved = [tuple(map(Q, pair)) for pair in certificate["relative_domains_mm"][key]]
        need(bands == saved, "same continuous pair shift domain")
        ranges[i, j] = bands
    n = len(cycles)
    visits = 0
    if certificate["status"] == "excluded":
        checked, visits = independently_excluded(ranges, radius, n, 8*plan["maximum_shift_graph_nodes"])
        need(checked and certificate["shifts_mm"] is None, "independent joint shift exclusion")
    elif certificate["status"] == "passes_necessary_checks":
        positions = list(map(Q, certificate["shifts_mm"]))
        need(len(positions) == n and all(abs(x) <= radius for x in positions)
             and all(any(a <= positions[j]-positions[i] <= b for a, b in bounds)
                     for (i, j), bounds in ranges.items()), "necessary-relaxation witness")
    else:
        need(certificate["status"] == "unresolved" and certificate["graph_nodes"] == plan["maximum_shift_graph_nodes"],
             "declared unresolved search")
    return pieces, visits


def audit(plan, frame, observed, reference, marker, path, read_roster):
    result = read(path)
    frames, cycles, strip, core, radius, width, error, _ = frame
    n = len(cycles)
    pairs = list(combinations(range(n), 2))
    allowed = {(i, j): (cycles[j]-cycles[i])*width+4*error for i, j in pairs}
    keys = {f"{i}/{j}" for i, j in pairs}
    full = read_roster(plan, core)
    selected = {k: [tuple(map(Q, xs)) for xs in v] for k, v in result["selected_mm"].items()}
    need(all(result[k] == v for k, v in marker.items()) and result["cycles"] == cycles
         and result["supports"] == len(full) and set(selected) == keys, "same source cohort and registered stencil universe")
    need(all(v == sorted(set(v)) and {len(xs) for xs in v} == {3, 4} and set(v) <= set(full)
             and len(v) <= 2*(plan["shift_selection_intervals"]+1) for v in selected.values()), "selected stencil roster")
    need(Q(result["comparison"]["cap_per_mm2"]) == reference
         and Q(result["zero_control"]["cap_per_mm2"]) == 0, "same reference and zero controls")
    pieces = searches = 0
    for key in ("comparison", "zero_control", "excluded_cap", "passing_relaxation_cap"):
        value = result[key]
        p, v = checked_budget(plan, value, selected, frames, cycles, radius, allowed)
        pieces += p
        searches += v
    lo, hi = Q(0), Q(plan["cap_search_ceiling_per_mm2"])
    history = result["bisections"]
    need(len(history) <= plan["cap_bisections"], "registered cap search budget")
    for i, (raw, status) in enumerate(history):
        middle = Q(raw)
        need(middle == (lo+hi)/2, "dyadic cap search")
        if status == "excluded":
            lo = middle
        elif status == "passes_necessary_checks":
            hi = middle
        else:
            need(status == "unresolved" and i == len(history)-1, "preserved inconclusive cap sample")
    if history:
        need(Q(result["excluded_cap"]["cap_per_mm2"]) == lo
             and result["excluded_cap"]["status"] == "excluded"
             and Q(result["passing_relaxation_cap"]["cap_per_mm2"]) == hi
             and result["passing_relaxation_cap"]["status"] == "passes_necessary_checks",
             "same final cap-search bracket")

    saved = next(s for s in observed["shift_candidates"] if s["name"] == observed["best_candidate"])
    shifts = list(map(Q, saved["shifts_mm"]))
    exact = {(i, j): result["archived_cancellation"][f"{i}/{j}"] for i, j in pairs if shifts[i] == shifts[j]}
    need(len(exact) == len(result["archived_cancellation"]), "all equal-shift controls")
    counts = Counter()
    for (i, j), proof in exact.items():
        need(tuple(map(Q, proof["shift_mm"])) == (shifts[i], shifts[j]), "same full-strip control shift")
        audit_point(proof, (frames[i], frames[j]), strip, radius, allowed[i, j], counts)
    return {"status": "PASS", "study_sha256": digest(path), "selected_supports": sum(map(len, selected.values())),
            "continuous_shift_pieces_checked": pieces, "independent_exclusion_graph_nodes": searches,
            "equal_shift_controls": len(exact), **counts}
