"""Verify quadratic invariance, exact shift domains, and the full-strip bound."""

from collections import Counter
from fractions import Fraction as Q
from itertools import combinations

from audit_kernel import continuous_domain, search_limits, verify_witness
from audit_shared_optics import direct_kernel, independently_excluded
from run_optics import need, pair_key


def audit(plan, frame, old, witness, mark, saved):
    frames, cycles, strip, core, radius, width, error, _ = frame
    n = len(frames)
    pairs = list(combinations(range(n), 2))
    unit = plan["drift_cycle_unit"]
    allowed = {(i, j): (cycles[j]-cycles[i])*width+4*error for i, j in pairs}
    need(all(saved[k] == v for k, v in mark.items()) and saved["cycles"] == list(cycles),
         "same measured frames and conventions")
    selected = {}
    floor = Q(0), (), ()
    for i, j in pairs:
        rows = []
        for nodes in old["selected_mm"][pair_key(i, j)]:
            if len(nodes) == 3:
                continue
            xs = tuple(map(Q, nodes))
            need(len(xs) == 4 and core[0] <= xs[0] < xs[-1] <= core[1], "complete inherited four-point stencil")
            weights, twice_area, _ = direct_kernel(xs)
            multiplier = twice_area*Q(cycles[j]-cycles[i], 2*unit)
            need(multiplier > 0, "positive independently integrated drift capacity")
            contrast = sum(w*(frames[j].at(x)-frames[i].at(x)) for w, x in zip(weights, xs, strict=True))
            floor = max(floor, ((abs(contrast)-allowed[i, j])/multiplier, (i, j), xs))
            rows.append((xs, multiplier))
        selected[i, j] = rows
    need(sum(map(len, selected.values())) == saved["quadratic_invariant_supports"] == 159
         and floor[0] == Q(saved["zero_shift_necessary_drift_per_mm2_per_1000_cycles"]) and floor[0] > 0
         and floor[1] == tuple(saved["zero_shift_binding_pair"])
         and floor[2] == tuple(map(Q, saved["zero_shift_binding_support_mm"])), "exact zero-shift necessary drift")
    counts = Counter()

    def check(value):
        bounds = {}
        k = Q(value["stationary_cap_per_mm2"])
        d = Q(value["drift_per_mm2_per_1000_cycles"])
        need(k >= 0 and d >= 0, "nonnegative correction limits")
        for i, j in pairs:
            domain = [(-2*radius, 2*radius)]
            for xs, scale in selected[i, j]:
                intervals, pieces = continuous_domain((frames[i], frames[j]), xs, radius,
                                                       allowed[i, j]+d*scale, k, plan["tangent_steps_per_knot"])
                counts["domain_pieces_checked"] += pieces
                domain = [(max(a, c), min(b, f)) for a, b in domain for c, f in intervals
                          if max(a, c) <= min(b, f)]
                if not domain:
                    break
            stored = [tuple(map(Q, v)) for v in value["relative_domains_mm"][pair_key(i, j)]]
            need(stored == domain, "same literal continuous shift domain")
            bounds[i, j] = domain
        state = value["status"]
        if state == "excluded":
            excluded, nodes = independently_excluded(bounds, radius, n, 8*plan["maximum_shift_graph_nodes"])
            need(excluded and value["shifts_mm"] is None, "independent disjunctive exclusion")
            counts["exclusion_graph_nodes"] += nodes
        elif state == "passes_necessary_checks":
            verify_witness(value["shifts_mm"], bounds, radius, n)
        else:
            need(state == "unresolved" and value["graph_nodes"] == plan["maximum_shift_graph_nodes"]
                 and value["shifts_mm"] is None, "retained graph budget exhaustion")
        counts["endpoint_certificates_checked"] += 1

    def bracket(row, axis, other, fixed, top):
        lo, hi = row["lower"], row["upper"]
        for record in (lo, hi):
            need(Q(record[other]) == fixed, "same fixed axis")
        first, last = Q(lo[axis]), Q(hi[axis])
        initial = "passes_necessary_checks" if first == last == 0 else None
        if initial:
            need(not row["probes"] and lo == hi and lo["status"] == initial, "registered zero allowance pass")
            check(lo)
            return
        want = search_limits(row["probes"], Q(0), top, plan["bisections"])
        need(want == (first, last), "captured dyadic boundary")
        need(not row["probes"] or (lo["status"] == "excluded" and hi["status"] == "passes_necessary_checks"),
             "a bracket uses a certified exclusion and passing endpoint")
        check(lo)
        check(hi)

    cap, drift = "stationary_cap_per_mm2", "drift_per_mm2_per_1000_cycles"
    bracket(saved["stationary_with_free_quadratics"], cap, drift, Q(0), Q(plan["stationary_cap_ceiling_per_mm2"]))
    predecessor = Q(old["last_excluded_cap"]["cap_per_mm2"])
    for factor, row in zip(map(Q, plan["fixed_cap_factors_of_predecessor_exclusion"]), saved["certificates"], strict=True):
        need(Q(row["relative_stationary_cap"]) == factor, "registered shared cap")
        bracket(row, drift, cap, factor*predecessor, floor[0])

    attainable = saved["independent_image_witness"]
    rates = {pair_key(i, j): Q(q)*Q(2*unit, cycles[j]-cycles[i]) for i, j in pairs
             if (q := witness["pair_half_derivative_span_per_mm2"][pair_key(i, j)]) is not None}
    maximum = max(rates.values())
    need(len(rates) == len(pairs) and attainable[cap] == 0 and list(map(Q, attainable["strip_mm"])) == list(strip)
         and attainable["candidate"] == witness["shift_candidate"]
         and {k: Q(v) for k, v in attainable["pair_rates"].items()} == rates
         and Q(attainable["maximum_rate_per_mm2_per_1000_cycles"]) == maximum,
         "scale the verified full-strip pair derivative bounds to a common clock")
    zero = saved["certificates"][0]["lower"]
    need(zero["status"] != "excluded" or Q(zero[drift]) < maximum, "necessary and sufficient pure-drift bounds ordered")
    return {"status": "PASS", **counts, "full_strip_witness_pairs_checked": len(pairs),
            "zero_shift_necessary_drift_per_mm2_per_1000_cycles": floor[0],
            "achievable_drift_per_mm2_per_1000_cycles": maximum}
