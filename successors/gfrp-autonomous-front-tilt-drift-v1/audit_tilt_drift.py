"""Verify affine drift segments and the shared-clock spatial witnesses."""

from fractions import Fraction as Q
from itertools import combinations, pairwise

from run_tilt_drift import PHASES, bounds, primary, require, setup
from run_tilt_audit_correction import independent_geometry, inequalities, order_at, possible_region, reread


def coordinates(row):
    keys = ("translation_budget_mm", "lower_phase_edge_tilt_mm", "higher_phase_edge_tilt_mm", "drift_infimum_mm")
    return tuple(Q(row[key]) for key in keys)


def controls():
    a = primary.envelope([(Q(-1),Q(1)), (Q(1),Q(-3))])
    b = primary.envelope([(Q(-1),Q(-3)), (Q(1),Q(1))])
    left, minus_right = bounds(a,b)
    require(left.at(Q(0)) == minus_right.at(Q(0)) == 1, "zero budget has a positive distance")
    require(left.at(Q(1,2)) == minus_right.at(Q(1,2)) == 0, "boundary distance reaches zero")
    require(possible_region(dict(a.lines),Q(0)) == (1,3) and possible_region(dict(b.lines),Q(0)) == (-3,-1),
            "zero-budget pair halfspaces are open")
    return 3


def verify(plan, inputs, captured, cert, recorded):
    fixtures = controls()
    frames, profiles, phases, orders, pairs, clock, top = setup(inputs, captured, cert, reread)
    matrices, nonaffine, ordinate_checks = independent_geometry(inputs[0], frames, profiles, phases)
    require(recorded["frames"] == [list(v) for v in frames]
            and recorded["source_rows_reopened"] == sum(len(v.positions) for v in profiles)
            and recorded["cross_specimen_nonaffine_pairs"] == nonaffine, "same source census and tie exclusions")
    require(recorded["decisive_pairs_in_time_order"] == [list(v) for v in pairs]
            and list(map(Q,recorded["clock"])) == list(clock), "same clock and decisive pairs")
    for i,phase in enumerate(phases):
        order = order_at(frames, phase, *clock)
        require(all(len(g) == 1 for g in order) and tuple(g[0] for g in order) == orders[PHASES[i]], "strict shared clock")
        require(possible_region(dict(matrices[i][pairs[i][::-1]].lines),top) is None, "opposite order excluded throughout")
    lines = [matrix[pair].lines for matrix,pair in zip(matrices,pairs,strict=True)]
    chains = [inequalities(orders[k],m) for k,m in zip(PHASES,matrices,strict=True)]
    anchors = list(map(Q,recorded["strict_interior_tilts_mm"]))
    require(all(max(m*h+b for m,b in terms.items()) < 0 for terms,h in zip(chains,anchors,strict=True)),
            "strict simultaneous phase interiors")

    first = [(m,b) for m,b in lines[0] if m<0]
    second = [(m,b) for m,b in lines[1] if m>0]

    def boundary(e,h,j,delta):
        require(h == max((2*e-b)/m for m,b in first) and j == min((2*e-b)/m for m,b in second),
                "the decisive knots give these exact bounds")
        require(delta == h-j >= 0 and h < anchors[0] and anchors[1] < j, "separated phase tilt interiors")
        require(all(max(m*x+b for m,b in c.items()) <= 2*e for c,x in zip(chains,(h,j),strict=True)),
                "all complete chronological chains are feasible in closure")

    endpoints = [coordinates(row) for row in recorded["frontier_endpoints"]]
    require(endpoints[0][0] == 0 and endpoints[-1][0] == top and endpoints[-1][3] == 0, "complete frontier endpoints")
    for e,h,j,d in endpoints:
        boundary(e,h,j,d)
    for (a,h,j,d), (b,v,w,z) in pairwise(endpoints):
        require(a<b and d>z and any(m*h+c == 2*a and m*v+c == 2*b for m,c in first)
                and any(m*j+c == 2*a and m*w+c == 2*b for m,c in second), "one source line stays active on each segment")

    def readback(card):
        e = Q(card["translation_budget_mm"])
        h,j = map(Q,card["phase_edge_tilts_mm"])
        require(Q(card["actual_edge_tilt_drift_mm"]) == abs(h-j), "literal tilt difference")
        for i,k in enumerate(PHASES):
            w = card["witnesses"][k]
            offsets = {int(k): Q(v) for k,v in w["offsets_mm"].items()}
            require(w["order"] == list(orders[k]) and offsets.keys() == set(orders[k])
                    and all(abs(x) <= e for x in offsets.values()), "shared-clock translation witness")
            for a,b in combinations(orders[k], 2):
                require(matrices[i][a,b].at((h,j)[i])+offsets[a]-offsets[b] < 0, "literal strict advance across the strip")

    benchmarks = recorded["benchmarks"]
    require(benchmarks.keys() == {*plan["translation_benchmarks_mm"], "static_boundary"}, "registered benchmark census")
    increment = Q(plan["witness_increment_mm"])
    for name,row in benchmarks.items():
        e,h,j,d = coordinates(row)
        require(e == (top if name == "static_boundary" else Q(name)), "registered translation budget")
        boundary(e,h,j,d)
        readback(row)
        require(d < Q(row["actual_edge_tilt_drift_mm"]) <= d+increment, "strict near-infimum witness")
    final = recorded["zero_drift_above_frontier"]
    require(Q(final["translation_budget_mm"]) == top+increment and Q(final["actual_edge_tilt_drift_mm"]) == 0,
            "static tilt attainable just above the open boundary")
    readback(final)
    return {"status": "PASS", "controls": fixtures, "continuous_segments": len(endpoints)-1,
            "readback_phase_witnesses": 2*(len(benchmarks)+1), "independent_common_mesh_ordinates": ordinate_checks,
            "cross_specimen_nonaffine_pairs": nonaffine}
