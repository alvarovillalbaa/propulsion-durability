"""Verify the lifted exclusions, full-strip boundary and strict witness."""

from fractions import Fraction as Q
from functools import lru_cache
from itertools import accumulate, pairwise

from run_bow_threshold import PHASES, bow, require
from audit_autonomous import order_at
from audit_autonomous_bow import extrema, mesh
from checks import reread


def verify_bound(selected, source, caps, affine, sign):
    rows = [tuple(map(Q,row)) for row in selected]
    require(len(rows) in (1,2) and all(row in source or row in caps for row in rows), "bound rows occur in source")
    weights = [abs(a)**-1 if a != 0 else Q(1) for a,_,_ in rows]
    tilt, bow_slope, residual = [sum(w*x for w,x in zip(weights,col,strict=True))
                                 for col in zip(*rows,strict=True)]
    source_weight = sum(w for w,row in zip(weights,rows,strict=True) if row not in caps)
    m,b = map(Q,affine)
    require(tilt == 0 and sign*bow_slope > 0 and m*bow_slope == 2*source_weight
            and b*bow_slope == -residual, "positive combination gives the recorded affine bound")
    return source_weight > 0


def verify(plan, inputs, captured, cert, brackets, former, record):
    frames, profiles, phases, _, decisive, clock, _ = bow.parent.setup(inputs,captured,cert,reread)
    cap, ceiling = map(Q,(plan["edge_bow_bound_mm"],plan["upper_translation_mm"]))
    require(record["frames"] == [list(f) for f in frames] and tuple(map(Q,record["clock"])) == clock
            and record["decisive_orders"] == [list(p) for p in decisive], "registered frames and shared clock")
    require(former["interval"]["status"] == "exact_open_infimum" and former["zero_translation"]["status"] == "excluded",
            "retained predecessor outcomes")
    ceiling_case = brackets["cases"][plan["upper_translation_mm"]]
    survives, = (c for c in ceiling_case["pair_order_projections"] if c["status"] == "bounded")
    require(survives["pairs"] == [list(p) for p in decisive], "two other orientations forced throughout the range")
    center, span = map(Q,(inputs[0]["tilt_anchor_mm"],inputs[0]["tilt_lever_arm_mm"]))
    caps = {(0,1,-cap),(0,-1,-cap)}

    @lru_cache(maxsize=None)
    def knots(i,j):
        return mesh(profiles[i],profiles[j],center,span)

    def rows(i,j):
        d = frames[i][0]-frames[j][0]
        return {(d*u,d*u*u,r) for u,r in knots(i,j)}

    special = tuple(plan["higher_load_pair"])
    for i,j in (*decisive,special):
        (a,left), *middle, (b,right) = knots(i,j)
        require(any((r-left)*(b-a) != (right-left)*(u-a) for u,r in middle), "nonaffine raw pair excludes a tie")
    base = set().union(*(rows(*p) for p in decisive))
    retained, = (x for x in former["zero_translation"]["assessments"] if x["pair"] == list(special))
    thresholds = []
    for pair,card,proof in zip((special,special[::-1]),retained["directions"],record["pair_order_bounds"],strict=True):
        require(card["tested_order"] == proof["order"] == list(pair) and card["status"] == "excluded",
                "both sides of the third pair considered")
        source = base | rows(*pair)
        strict_low = verify_bound(card["lower_rows"],source,caps,proof["lower_affine_mm"],-1)
        strict_high = verify_bound(card["upper_rows"],source,caps,proof["upper_affine_mm"],1)
        e, q = Q(proof["translation_threshold_mm"]), Q(proof["crossing_bow_mm"])
        m,b = map(Q,proof["lower_affine_mm"])
        n,d = map(Q,proof["upper_affine_mm"])
        require((strict_low or strict_high) and b>d and e>0 and m*e+b == n*e+d == q,
                "strict crossing rules out this branch up to and including intersection")
        thresholds.append((e,q,card))
    e,q,card = min(thresholds,key=lambda t:t[0])
    require(0 < e < ceiling and Q(record["translation_lower_mm"]) == e, "universal lower translation threshold")
    boundary = record["boundary"]
    h = Q(boundary["tilt_mm"])
    require(Q(boundary["edge_bow_mm"]) == q and abs(q) <= cap, "registered crossing bow")
    for key in ("lower_rows","upper_rows"):
        for row in card[key]:
            a,b,c = map(Q,row)
            require(a*h+b*q+c == (0 if (a,b,c) in caps else 2*e), "tilt binds every crossing row")

    evaluated = 0
    witness = record["strict_witness"]
    wh,wq,we = (Q(witness[k]) for k in ("tilt_mm","edge_bow_mm","translation_mm"))
    require(abs(wq) <= cap and e < we <= ceiling, "strict witness in the registered range")
    demands = []
    require(set(witness["phases"]) == set(boundary["phase_chain_demands_mm"]) == set(PHASES),"complete phases")
    for phase,population in zip(PHASES,phases,strict=True):
        groups = order_at(frames,population,*clock)
        require(all(len(g) == 1 for g in groups), "distinct registered shared-clock times")
        order = [g[0] for g in groups]
        saved = witness["phases"][phase]
        offsets = {int(i):Q(v) for i,v in saved["translations_mm"].items()}
        require(order == saved["order"] and offsets.keys() == set(order) and all(abs(v) <= we for v in offsets.values()),
                "strict witness translations")
        candidate, checked = [], []
        for (i,j),comparison in zip(pairwise(order),saved["adjacent_maxima"],strict=True):
            s = frames[i][0]-frames[j][0]
            grid = knots(i,j)
            candidate.append(extrema(grid,s*h,s*q)[0])
            value,u = extrema(grid,s*wh,s*wq)
            require(value == Q(comparison["value_mm"]) and u == Q(comparison["normalized_y"])
                    and value+offsets[i]-offsets[j]<0, "continuous strict comparison reconstructed")
            checked.append(value)
            evaluated += 2
        demands.append(demand(candidate))
        require(demands[-1] == Q(boundary["phase_chain_demands_mm"][phase])
                and demand(checked) == Q(saved["chain_demand_mm"]), "reconstructed chain demands")
    upper = min(ceiling,max(e,max(demands)/2))
    closed = max(demands) <= 2*e
    require(Q(record["translation_upper_infimum_bound_mm"]) == upper
            and record["threshold_status"] == ("exact_open" if closed else "bracketed"), "exact threshold or retained bracket")
    extension = closed and q < 0 and card["upper_rows"] == former["interval"]["endpoints"][0]["affine_source_rows"]
    require(record["affine_extension_status"] == ("exact_between_threshold_and_ceiling" if extension else "unresolved"),
            "same active frontier throughout the extension")
    return {"status": "PASS", "independent_source_rows": sum(len(p.positions) for p in profiles),
            "lifted_directional_bounds": 4, "continuous_comparisons": evaluated}


def demand(values):
    totals = list(accumulate(values,initial=Q(0)))
    return max(b-a for i,a in enumerate(totals) for b in totals[i+1:])
