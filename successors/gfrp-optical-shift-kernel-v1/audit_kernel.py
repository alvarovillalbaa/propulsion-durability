"""Verify exact shift domains and joint exclusion at the retained boundaries."""

from bisect import bisect_right
from collections import Counter
from fractions import Fraction as Q
from functools import cache
from itertools import combinations, pairwise

from audit_relative import superlevel
from audit_shared_optics import direct_kernel, domain, independently_excluded
from run_optics import need


@cache
def independent_envelope(h, steps):
    support = (Q(0),h,2*h,3*h)
    weights = (Q(-1,4),Q(3,4),Q(-3,4),Q(1,4))
    lines = []
    for i in range(3*steps+1):
        delta = i*h/steps
        left, right = (3*h-delta)/2, (3*h+delta)/2
        positive = [(max(0,x-left),max(0,x-right)) for x in support]
        area = sum(w*(u**3-v**3) for w,(u,v) in zip(weights,positive,strict=True))/3
        slope = sum(w*(u*u+v*v) for w,(u,v) in zip(weights,positive,strict=True))/2
        lines.append((slope,area-slope*delta))
    switches = [(y-x)/(a-b) for (a,x),(b,y) in pairwise(lines)]
    need(switches == sorted(set(switches)) and lines[0] == (3*h*h/8,0)
         and lines[-1] == (0,h**3/2), "literal kernel mass and peak")
    for d, (m,c) in zip(switches,lines,strict=False):
        need(m*d+c == min(k*d+b for k,b in lines), "active lower envelope of upper tangents")
    return switches, lines


def continuous_domain(frames, xs, radius, width, cap, steps):
    steps_between = [b-a for a,b in pairwise(xs)]
    if len(xs) != 4 or len(set(steps_between)) != 1:
        return domain(frames,xs,radius,width,cap)
    h = steps_between[0]
    weights, *_ = direct_kernel(xs)
    need(weights == [Q(-1,4),Q(3,4),Q(-3,4),Q(1,4)], "literal symmetric stencil")
    switches, lines = independent_envelope(h,steps)
    a,b = frames
    lim = 2*radius
    edges = {-lim, Q(0), lim}
    for x in xs:
        edges.update(y-x for y in b.positions if -lim < y-x < lim)
    edges.update(s*z for z in switches if z < lim for s in (-1,1))
    points = []
    for d in sorted(edges):
        residual = sum(w*(b.at(x+d)-a.at(x)) for w,x in zip(weights,xs,strict=True))
        m,c = lines[bisect_right(switches,abs(d))]
        allowance = width+cap*(m*abs(d)+c)
        points.append((d,allowance-residual,allowance+residual))
    bands = []
    for (a,u,v),(b,w,z) in pairwise(points):
        left = superlevel(u,w,Q(0))
        right = superlevel(v,z,Q(0))
        if left is None or right is None:
            continue
        lo,hi = max(left[0],right[0]),min(left[1],right[1])
        if lo > hi:
            continue
        x,y = a+(b-a)*lo,a+(b-a)*hi
        if bands and bands[-1][1] == x:
            bands[-1] = (bands[-1][0],y)
        else:
            bands.append((x,y))
    return bands,len(points)-1


def verify_witness(values, domains, radius, n):
    x = list(map(Q,values))
    need(len(x) == n and all(abs(v) <= radius for v in x)
         and all(any(a <= x[j]-x[i] <= b for a,b in bands) for (i,j),bands in domains.items()),
         "literal witness of necessary conditions")


def search_limits(history, low, high, limit):
    need(len(history) <= limit, "registered bisection budget")
    for i,(raw,status) in enumerate(history):
        value = Q(raw)
        need(value == (low+high)/2, "registered dyadic probe")
        if status == "excluded":
            low = value
        elif status == "passes_necessary_checks":
            high = value
        else:
            need(status == "unresolved" and i == len(history)-1, "retained inconclusive search")
    return low,high


def audit(plan, frame, previous, prior_span, reference, marker, result):
    frames, cycles, _, core, radius, width, error, _ = frame
    n = len(frames)
    pairs = list(combinations(range(n),2))
    selections = {tuple(map(int,key.split("/"))):[tuple(map(Q,xs)) for xs in value]
                  for key,value in result["selected_mm"].items()}
    need(list(result["cycles"]) == list(cycles) and all(result[k] == v for k,v in marker.items())
         and set(selections) == set(pairs) and Q(result["prior_reference_span_mm"]) == prior_span,
         "same measured frames and predecessor span")
    spacing = Q(plan["uniform_support_grid_mm"])
    nodes = range(int((core[1]-core[0])/spacing)+1)
    universe = {tuple(core[0]+(a+i*gap)*spacing for i in range(4))
                for a,b in combinations(nodes,2) if (gap := b-a) and a+3*gap < len(nodes)}
    need(result["candidate_uniform_supports"] == len(universe), "registered stencil universe")
    for (i,j),supports in selections.items():
        old = {tuple(map(Q,x)) for x in previous["selected_mm"][f"{i}/{j}"]}
        need(supports == sorted(set(supports)) and old <= set(supports)
             and set(supports)-old <= universe
             and len(set(supports)-old) <= plan["shift_selection_intervals"]+1, "nested support selection")

    counts = Counter()
    allowed = {(i,j):(cycles[j]-cycles[i])*width+4*error for i,j in pairs}

    @cache
    def domains_at(cap):
        result = {}
        for i,j in pairs:
            bands = [(-2*radius,2*radius)]
            for xs in selections[i,j]:
                more, pieces = continuous_domain((frames[i],frames[j]),xs,radius,allowed[i,j],cap,
                                                 plan["tangent_steps_per_knot"])
                counts["domain_pieces_checked"] += pieces
                bands = [(max(a,c),min(b,d)) for a,b in bands for c,d in more if max(a,c) <= min(b,d)]
                if not bands:
                    break
            result[i,j] = bands
        return result

    def exclude(domains, trial_radius):
        valid, seen = independently_excluded(domains,trial_radius,n,8*plan["maximum_shift_graph_nodes"])
        need(valid,"independent shift exclusion")
        counts["exclusion_graph_nodes"] += seen

    for name in ("last_excluded_cap","upper_search_cap","reference"):
        row = result[name]
        cap = Q(row["cap_per_mm2"])
        domains = domains_at(cap)
        saved = {k:[tuple(map(Q,v)) for v in row["relative_domains_mm"][f"{k[0]}/{k[1]}"]] for k in pairs}
        need(domains == saved,"same continuous relative-shift domains")
        state = row["status"]
        if state == "excluded":
            need(row["shifts_mm"] is None,"excluded case carries no witness")
            exclude(domains,radius)
        elif state == "passes_necessary_checks":
            verify_witness(row["shifts_mm"],domains,radius,n)
        else:
            need(state == "unresolved" and row["graph_nodes"] == plan["maximum_shift_graph_nodes"],
                 "recorded unresolved graph search")
    cap_low,cap_high = search_limits(result["cap_bisections"],Q(previous["excluded_cap"]["cap_per_mm2"]),
                                     Q(plan["cap_ceiling_per_mm2"]),plan["cap_bisections"])
    last,top = result["last_excluded_cap"],result["upper_search_cap"]
    if top["status"] == "excluded":
        need(not result["cap_bisections"],"excluded ceiling stops the search")
        cap_low = cap_high
    need(Q(last["cap_per_mm2"]) == cap_low and last["status"] == "excluded"
         and Q(top["cap_per_mm2"]) == cap_high and Q(result["reference"]["cap_per_mm2"]) == reference,
         "verified cap endpoints")
    span = result["reference_span"]
    need((span is not None) == (result["reference"]["status"] == "passes_necessary_checks"),
         "registered span calculation")
    if span is not None:
        lo,hi = search_limits(span["bisections_radius"],Q(0),radius,plan["span_bisections"])
        need((2*lo,2*hi) == tuple(map(Q,(span["excluded_span_mm"],span["passing_span_mm"])))
             and 2*hi >= prior_span, "verified span endpoints")
        domains = domains_at(reference)
        exclude(domains,lo)
        verify_witness(span["shifts_mm"],domains,hi,n)
    return {"status":"PASS","pair_supports":sum(map(len,selections.values())),
            "cap_endpoints_per_mm2":[cap_low,cap_high],"reference_span":span,**counts}
