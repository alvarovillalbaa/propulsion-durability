"""Check static tilt fits by interval exclusion over all clock orders."""

from bisect import bisect_left
from fractions import Fraction as Q
from functools import lru_cache
from itertools import combinations, pairwise, product

from audit_autonomous import clock_orders, order_at
from checks import interpolate, reread
from run_autonomous_tilt import PHASES, bound_minimum, envelope, phase_lists, prior, require, sum_envelopes


def audited_envelope(lines):
    curve = envelope(lines)
    require(set(curve.lines) <= set(lines), "each active upper line is a source comparison")
    slopes = [m for m,_ in curve.lines]
    require(all(a < b for a,b in pairwise(slopes)), "strict active slope order")
    require(all(a < b for a,b in pairwise(curve.knots))
            and all(a*x+b == c*x+d for ((a,b),(c,d)),x in zip(pairwise(curve.lines), curve.knots, strict=True)),
            "ordered, joined supporting pieces")
    for m,b in lines:
        i = bisect_left(slopes, m)
        require(i < len(slopes) and m >= slopes[0], "dominance at both infinite tails")
        h = curve.knots[i-1] if i else (curve.knots[0] if curve.knots else 0)
        require(curve.at(h) >= m*h+b, "dominance at each line's minimum vertical gap")
    return curve


def independent_geometry(plan, frames, profiles, phases):
    anchor, lever = map(Q, (plan["tilt_anchor_mm"], plan["tilt_lever_arm_mm"]))
    lo, hi = anchor-lever, anchor+lever
    tables = []
    pairs = ordinates = 0
    for a,b in phases:
        grid = sorted({lo,hi} | {t for i in a+b for t in profiles[i].positions if lo < t < hi})
        values = {i: interpolate(profiles[i], grid) for i in a+b}
        ordinates += sum(len(v) for v in values.values())
        table = {}
        for i,j in combinations(a+b, 2):
            factor = frames[i][0]-frames[j][0]
            residuals = [x-y for x,y in zip(values[i], values[j], strict=True)]
            slopes = [factor*(t-anchor)/lever for t in grid]
            if factor:
                # An exact tie would force both endpoint differences to agree
                # after the same tilt, and thus fix that tilt uniquely.
                h = (residuals[-1]-residuals[0])/(slopes[0]-slopes[-1])
                level = residuals[0]+slopes[0]*h
                require(any(y+m*h != level for y,m in zip(residuals, slopes, strict=True)), "no affine-coincident cross pair")
                pairs += 1
            table[i,j] = audited_envelope(list(zip(slopes, residuals, strict=True)))
            table[j,i] = audited_envelope([(-m,-b) for m,b in zip(slopes, residuals, strict=True)])
        tables.append(table)
    return tables, pairs, ordinates


def inequalities(order, table):
    edges = [table[i,j] for i,j in pairwise(order)]
    required = {}
    for i,j in combinations(range(len(order)), 2):
        group = edges[i:j]
        events = sorted({x for edge in group for x in edge.knots})
        samples = [Q(0)] if not events else [events[0]-1, *events]
        for x in samples:
            terms = [edge.support(x) for edge in group]
            m,b = map(sum, zip(*terms, strict=True))
            if m not in required or b > required[m]:
                required[m] = b
    return required


def possible_region(terms, radius):
    lo = hi = None
    for slope, intercept in terms.items():
        if not slope:
            if intercept >= 2*radius:
                return None
            continue
        edge = Q(2*radius-intercept, slope)
        if slope > 0:
            hi = edge if hi is None else min(hi,edge)
        else:
            lo = edge if lo is None else max(lo,edge)
    return (lo,hi) if lo is None or hi is None or lo < hi else None


def feasible_regions(regions, cap):
    if None in regions:
        return False
    lower = [a for a,_ in regions if a is not None]
    upper = [b for _,b in regions if b is not None]
    lo = max(lower) if lower else None
    hi = min(upper) if upper else None
    if lo is not None and hi is not None and lo >= hi:
        return False
    if cap is None:
        return True
    return (lo is None or lo < cap) and (hi is None or hi > -cap)


def controls():
    def line(m,b):
        return Q(m),Q(b)

    a = audited_envelope([line(-1,0), line(1,0), line(0,-1)])
    b = audited_envelope([line(-1,2), line(1,-2)])
    c = sum_envelopes(a,b)
    require(bound_minimum(c,None) == (0,2) and all(c.at(x) == a.at(x)+b.at(x) for x in map(Q,range(-4,5))),
            "nontrivial convex plateau and exact addition")
    require(bound_minimum(b,Q(1)) == (1,1) and bound_minimum(b,None) == (2,0), "tilt clipping and unconstrained optimum")
    require(not feasible_regions(((Q(1),None),),Q(1)) and feasible_regions(((None,Q(1)),),Q(0)), "strict limits with closed caps")
    require(possible_region({Q(0):Q(2)},Q(1)) is None and possible_region({Q(1):Q(0)},Q(1)) == (None,Q(2)),
            "strict halfspace radius controls")
    return 4


def verify(plan, old, source, prev, recorded):
    fixtures = controls()
    frames, profiles = prior.read_frames(old, source, reread)
    phases = phase_lists(old["phase_sizes"])
    tables, pairs, ordinates = independent_geometry(plan, frames, profiles, phases)
    require(recorded["frames"] == [list(v) for v in frames]
            and recorded["source_rows_reopened"] == sum(len(c.positions) for c in profiles)
            and recorded["cross_specimen_nonaffine_pairs"] == pairs, "same source census and tie exclusions")
    schedules = {}
    for model, interval in old["clock_multiplier_intervals"].items():
        for key in (*PHASES, "shared"):
            ids = (0,1) if key == "shared" else (PHASES.index(key),)
            raw = clock_orders(frames, tuple(phases[i] for i in ids), tuple(map(Q,interval)))
            schedules[model,key] = (ids, {tuple(tuple(g[0] for g in order) for order in orders)
                                          for orders in raw if all(len(g) == 1 for order in orders for g in order)})

    @lru_cache(maxsize=None)
    def chains(idx, order):
        return inequalities(order, tables[idx])

    @lru_cache(maxsize=None)
    def range_for(idx, order, radius):
        return possible_region(chains(idx,order), radius)

    checks = witnesses = 0
    for key, row in recorded["cases"].items():
        model, scope, limit = key.split("/")
        ids, orders = schedules[model,scope]
        require(len(orders) == row["eligible_clock_orders"], "complete distinct strict interleavings")
        h,r,e,k,d = (Q(row[x]) for x in ("edge_tilt_mm", "witness_radius_mm", "radius_infimum_mm", "clock_rate", "clock_offset_cycles"))
        cap = None if limit == "unbounded" else Q(limit)
        klo,khi = map(Q,old["clock_multiplier_intervals"][model])
        require((cap is None or abs(h) <= cap) and klo <= k <= khi and e >= 0
                and r == e+Q(plan["fixture_increment_mm"])*(not row["attained_at_infimum"]), "admissible tilt and clock")
        if e > 0 or not row["attained_at_infimum"]:
            for candidate in orders:
                regions = [range_for(idx, order, e) for idx,order in zip(ids, candidate, strict=True)]
                require(not feasible_regions(regions, cap), "no smaller allowance in the full clock and tilt set")
                checks += 1
        strict = []
        for idx in ids:
            w = row["witnesses"][PHASES[idx]]
            groups = order_at(frames, phases[idx], k, d)
            order = tuple(g[0] for g in groups)
            require(all(len(g) == 1 for g in groups) and list(order) == w["order"], "attaining clock realizes registered order")
            offsets = {int(i): Q(v) for i,v in w["offsets_mm"].items()}
            require(offsets.keys() == set(order) and all(abs(v) <= r for v in offsets.values()), "translation envelope")
            for i,j in combinations(order, 2):
                require(tables[idx][i,j].at(h)+offsets[i]-offsets[j] < 0, "strict actual witness across the strip")
            strict.append(max(m*h+b for m,b in chains(idx,order).items()))
            witnesses += 1
        peak = max(strict)
        require(e == max(Q(0), peak/2) and row["attained_at_infimum"] == (peak < 0), "exact boundary from attaining order")
        if cap == 0:
            earlier = prev["cases"][f"strip/translation/{model}/{scope}"]
            require(e == Q(earlier["radius_infimum_mm"]) and row["attained_at_infimum"] == earlier["attained_at_infimum"],
                    "same zero-tilt result as the predecessor")
    return {"status": "PASS", "controls": fixtures, "cases": len(recorded["cases"]), "literal_witnesses": witnesses,
            "strict_region_exclusions": checks, "independent_common_mesh_ordinates": ordinates,
            "cross_specimen_nonaffine_pairs": pairs}
