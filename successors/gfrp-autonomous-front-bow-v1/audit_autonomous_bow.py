"""Verify projections and witnesses directly from independently decoded profiles."""

from fractions import Fraction as Q
from functools import lru_cache
from itertools import accumulate, pairwise, product

from run_autonomous_bow import PHASES, parent, require
from audit_autonomous import order_at
from checks import interpolate, reread


def mesh(left, right, center, span):
    a, b = center-span, center+span
    ordinates = sorted({a,b} | {y for curve in (left,right) for y in curve.positions if a<y<b})
    return tuple(((y-center)/span, l-r) for y,l,r in
                 zip(ordinates,interpolate(left,ordinates),interpolate(right,ordinates),strict=True))


def eliminate(selected, source):
    rows = [tuple(map(Q,row)) for row in selected]
    require(len(rows) in (1,2) and all(row in source for row in rows), "projection uses source rows")
    weights = [1/abs(a) if a else Q(1) for a,_,_ in rows]
    a,b,c = (sum(w*x for w,x in zip(weights,col,strict=True)) for col in zip(*rows,strict=True))
    require(a == 0, "positive combination eliminates tilt")
    return b,c


def check_projection(card, source, cap):
    status = card["status"]
    if "constant_contradiction" in card:
        b,c = eliminate(card["constant_contradiction"],source)
        require(status == "excluded" and b == 0 and c > 0, "impossible constant inequality")
        return None
    low, high = map(Q,card["bow_endpoints_mm"])
    b,c = eliminate(card["lower_rows"],source)
    require(b < 0 and -c/b == low, "certified lower projection endpoint")
    b,c = eliminate(card["upper_rows"],source)
    require(b > 0 and -c/b == high, "certified upper projection endpoint")
    if status == "excluded":
        require(low > high, "incompatible projection endpoints")
        return None
    q, h = Q(card["closest_bow_mm"]), Q(card["tilt_mm"])
    require(status == "bounded" and low <= high and q == min(max(Q(0),low),high)
            and abs(q) <= cap, "closest point in the necessary interval")
    require(all(a*h+b*q+c <= 0 for a,b,c in source), "necessary interval endpoint is feasible at the knots")
    return abs(q)


def extrema(points, slope, curvature):
    values = [(u,r+slope*u+curvature*u*u) for u,r in points]
    candidates = [(v,u) for u,v in values]
    if curvature < 0:
        for (u,left),(v,right) in pairwise(values):
            chord = (right-left)/(v-u)
            x = (u+v)/2-chord/(2*curvature)
            if u < x < v:
                candidates.append((left+chord*(x-u)+curvature*(x-u)*(x-v),x))
    return max(candidates)


def verify(plan, inputs, captured, cert, record):
    frames, profiles, phases, _, pairs, clock, top = parent.setup(inputs,captured,cert,reread)
    model = inputs[0]
    center, span = map(Q,(model["tilt_anchor_mm"],model["tilt_lever_arm_mm"]))
    cap = Q(plan["edge_bow_bound_mm"])
    require(record["frames"] == [list(f) for f in frames] and tuple(map(Q,record["clock"])) == clock
            and record["decisive_pairs_in_time_order"] == [list(p) for p in pairs]
            and record["source_rows_reopened"] == sum(len(c.positions) for c in profiles), "registered history")

    @lru_cache(maxsize=None)
    def points(i,j):
        return mesh(profiles[i],profiles[j],center,span)

    for i,j in pairs:
        (a,left), *middle, (b,right) = points(i,j)
        require(any((r-left)*(b-a) != (right-left)*(u-a) for u,r in middle),
                "nonaffine piecewise-linear pair excludes tied time at any bow")

    orders = {}
    for phase,indices in zip(PHASES,phases,strict=True):
        groups = order_at(frames,indices,*clock)
        require(all(len(g) == 1 for g in groups), "distinct shared-clock frame times")
        orders[phase] = [g[0] for g in groups]
    require(set(record["cases"]) == set(plan["translation_benchmarks_mm"]), "registered case census")
    checked_projections = checked_comparisons = checked_interiors = 0
    for label, item in record["cases"].items():
        e = Q(label)
        require(Q(item["translation_budget_mm"]) == e and 0 <= e < top, "registered budget")
        projected = []
        for axes,card in zip(product(*[(p,p[::-1]) for p in pairs]),item["pair_order_projections"],strict=True):
            require(card["pairs"] == [list(p) for p in axes], "complete pair orientation census")
            source = {(Q(0),Q(1),-cap),(Q(0),Q(-1),-cap)}
            for i,j in axes:
                d = frames[i][0]-frames[j][0]
                source.update((d*u,d*u*u,r-2*e) for u,r in points(i,j))
            projected.append(check_projection(card,source,cap))
            checked_projections += 1
        candidate = item["full_history_upper"]
        allowed = [bound for bound in projected if bound is not None]
        if not allowed:
            require(item["universal_lower_bound_mm"] is None and candidate["status"] == "excluded_within_bound",
                    "all pair orientations exclude the registered domain")
            continue
        low = min(allowed)
        require(Q(item["universal_lower_bound_mm"]) == low, "lowest bound across orientations")
        if candidate["status"] == "unresolved":
            require(0 <= candidate["refinements"] <= plan["maximum_refinement_steps"], "registered search limit")
            continue
        require(candidate["status"] == "attained" and set(candidate["witnesses"]) == set(orders),
                "complete full-history witness")
        h,q = Q(candidate["tilt_mm"]),Q(candidate["edge_bow_mm"])
        require(low <= abs(q) <= cap and 0 <= candidate["refinements"] <= plan["maximum_refinement_steps"],
                "bounded witness with registered refinements")
        for phase, order in orders.items():
            saved = candidate["witnesses"][phase]
            require(saved["order"] == order, "reconstructed shared-clock order")
            offsets = {int(i):Q(x) for i,x in saved["translations_mm"].items()}
            require(set(offsets) == set(order) and all(abs(x) <= e for x in offsets.values()),
                    "valid translations on every frame")
            maxima = []
            for (i,j),entry in zip(pairwise(order),saved["adjacent_maxima"],strict=True):
                d = frames[i][0]-frames[j][0]
                grid = points(i,j)
                gap,u = extrema(grid,d*h,d*q)
                require(gap == Q(entry["value_mm"]) and u == Q(entry["normalized_y"])
                        and gap+offsets[i]-offsets[j] < 0, "strict reconstructed continuous order")
                maxima.append(gap)
                checked_comparisons += 1
                checked_interiors += u not in {x for x,_ in grid}
            prefix = list(accumulate(maxima,initial=Q(0)))
            demand = max(y-x for i,x in enumerate(prefix) for y in prefix[i+1:])
            require(demand == Q(saved["chain_demand_mm"]) and demand < 2*e, "exact strict chain demand")
    return {"status": "PASS", "independent_source_rows": record["source_rows_reopened"],
            "checked_pair_projections": checked_projections, "checked_continuous_comparisons": checked_comparisons,
            "interior_maxima": checked_interiors, "independent_meshes": points.cache_info().currsize}
