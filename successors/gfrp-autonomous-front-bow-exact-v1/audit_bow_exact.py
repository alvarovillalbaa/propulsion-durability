"""Reconstruct the physical-coordinate inequalities and verify both certificates."""

from fractions import Fraction as Q
from functools import lru_cache
from itertools import accumulate, pairwise, product

from run_bow_exact import PHASES, bow, require
from audit_autonomous import order_at
from audit_autonomous_bow import check_projection, eliminate, extrema, mesh
from checks import reread


def verify(plan, inputs, captured, cert, parent, record):
    frames, profiles, phases, _, decisive, clock, _ = bow.parent.setup(inputs,captured,cert,reread)
    require(record["frames"] == [list(f) for f in frames] and tuple(map(Q,record["clock"])) == clock
            and record["decisive_orders"] == [list(p) for p in decisive], "registered frames and clock")
    center, span = map(Q,(inputs[0]["tilt_anchor_mm"],inputs[0]["tilt_lever_arm_mm"]))
    cap = Q(plan["edge_bow_bound_mm"])
    limits = {(Q(0),Q(1),-cap),(Q(0),-Q(1),-cap)}

    @lru_cache(maxsize=None)
    def points(i,j):
        return mesh(profiles[i],profiles[j],center,span)

    @lru_cache(maxsize=None)
    def rows(i,j):
        d = frames[i][0]-frames[j][0]
        return {(d*u,d*u*u,r) for u,r in points(i,j)}

    source = set().union(*(rows(*p) for p in decisive))
    orders = {}
    for phase,population in zip(PHASES,phases,strict=True):
        groups = order_at(frames,population,*clock)
        require(all(len(g) == 1 for g in groups), "distinct shared-clock times")
        orders[phase] = [g[0] for g in groups]
    endpoints = record["interval"]["endpoints"]
    closed, active = [], []
    checked = 0
    for label, endpoint in zip(plan["translation_interval_endpoints_mm"],endpoints,strict=True):
        e = Q(label)
        require(Q(endpoint["translation_mm"]) == e, "registered positive benchmark")
        parent_card = parent["cases"][label]
        allowed, = (c for c in parent_card["pair_order_projections"] if c["status"] == "bounded")
        require(allowed["pairs"] == [list(p) for p in decisive], "certified mandatory directions")
        q,h = Q(endpoint["edge_bow_mm"]),Q(endpoint["tilt_mm"])
        require(q < 0 and abs(q) == Q(parent_card["universal_lower_bound_mm"]), "verified bracket endpoint")
        raw = [tuple(map(Q,r)) for r in endpoint["affine_source_rows"]]
        strict_rows = [(a,b,c-2*e) for a,b,c in raw]
        slope,intercept = eliminate(strict_rows,{(a,b,c-2*e) for a,b,c in source})
        require(len(raw) == 2 and slope > 0 and slope*q+intercept == 0
                and all(a*h+b*q+c == 2*e for a,b,c in raw), "strict elimination at the boundary")
        active.append(raw)
        demands = []
        require(set(endpoint["chain_demand_mm"]) == set(orders), "all load phases")
        for phase,order in orders.items():
            saved_witness = parent_card["full_history_upper"]
            require(saved_witness["status"] == "attained" and saved_witness["witnesses"][phase]["order"] == order,
                    "strict reference witness for this order")
            maxima = []
            for i,j in pairwise(order):
                d = frames[i][0]-frames[j][0]
                maxima.append(extrema(points(i,j),d*h,d*q)[0])
                checked += 1
            prefix = list(accumulate(maxima,initial=Q(0)))
            demand = max(y-x for i,x in enumerate(prefix) for y in prefix[i+1:])
            require(demand == Q(endpoint["chain_demand_mm"][phase]), "exact reconstructed boundary chain demand")
            demands.append(demand)
        closed.append(max(demands) <= 2*e)
    require(Q(endpoints[0]["translation_mm"]) < Q(endpoints[1]["translation_mm"]), "ordered range")
    status = "exact_open_infimum" if all(closed) and active[0] == active[1] else "brackets_retained"
    require(status == record["interval"]["status"], "continuous frontier certification")

    zero = record["zero_translation"]
    allowed, = (c for c in parent["cases"]["0"]["pair_order_projections"] if c["status"] == "bounded")
    require(allowed["pairs"] == [list(p) for p in decisive], "mandatory directions at zero")
    all_pairs = [(k,i,j) for k,p in zip(PHASES,phases,strict=True) for i,j in product(*p)]
    for _,i,j in all_pairs:
        (a,left), *middle, (b,right) = points(i,j)
        require(any((r-left)*(b-a) != (right-left)*(u-a) for u,r in middle),
                "nonaffine raw profile difference excludes tied times")
    forced = set(decisive)
    optional = [(k,i,j) for k,i,j in all_pairs if (i,j) not in forced and (j,i) not in forced]
    discarded = 0
    for (phase,i,j), result in zip(optional,zero["assessments"],strict=True):
        require(result["phase"] == phase and result["pair"] == [i,j], "complete extra-pair census")
        for (a,b),card in zip(((i,j),(j,i)),result["directions"],strict=True):
            require(card["tested_order"] == [a,b], "verified pair direction")
            if check_projection(card,source | rows(a,b) | limits,cap) is None:
                forced.add((b,a))
                discarded += 1
    require([list(p) for p in sorted(forced)] == zero["forced_orders"], "all forced directions carried to joint projection")
    joint = set().union(*(rows(*p) for p in forced))
    remains = check_projection(zero["joint_projection"],joint | limits,cap)
    require(zero["status"] == ("excluded" if remains is None else "unresolved"), "audited zero-translation outcome")
    return {"status": "PASS", "boundary_continuous_comparisons": checked,
            "zero_direction_certificates": 2*len(optional), "zero_direction_exclusions": discarded,
            "zero_tie_exclusions": len(all_pairs), "independent_source_rows": sum(len(p.positions) for p in profiles)}
