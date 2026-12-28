"""Reopen the profiles and audit weak directions and heterogeneous chains."""

from fractions import Fraction as Q
from functools import lru_cache
from itertools import combinations,pairwise,product

from audit_autonomous import order_at
from audit_autonomous_bow import check_projection,extrema,mesh
from checks import reread
from run_bow_threshold import PHASES,bow,require


def audit_lattice(plan,profile,record):
    p = (profile.positions[-1]-profile.positions[0])/(len(profile.positions)-1)
    require(p == Q(record["pitch_mm"]) and len(profile.positions) == record["source_rows"],"exact independent pitch")
    residual_y = max(abs(y-(profile.positions[0]+i*p)) for i,y in enumerate(profile.positions))
    origin = profile.extension[0]
    errors = []
    for x in profile.extension:
        k = ((x-origin)/p).__floor__()
        errors.append(min(abs(x-origin-k*p),abs(x-origin-(k+1)*p)))
    axial = max(errors)/p
    require(residual_y/p == Q(record["transverse_max_fractional_residual"])
            and axial == Q(record["axial_max_fractional_residual"])
            and residual_y/p <= Q(plan["transverse_lattice_max_residual_in_pitch"])
            and axial <= Q(plan["axial_lattice_max_residual_in_pitch"]),"independent lattice residuals")
    return p


def solve_row_group(side, terms, raw, available, pitch, cap):
    require([t["row"] for t in terms] == raw,"same earlier projection rows")
    weighted = Q(0),Q(0),Q(0),Q(0)
    caps = {(0,1,-cap),(0,-1,-cap)}
    for term in terms:
        a,b,c = coords = tuple(map(Q,term["row"]))
        if term["pair"] is None:
            require(coords in caps,"fixed bow domain")
            allowance = Q(0)
        else:
            pair = tuple(term["pair"])
            require(pair in available and coords in available[pair],"reconstructed coordinate inequality")
            allowance = pitch[pair[0]]+pitch[pair[1]]
        require(allowance == Q(term["pitch_sum_mm"]),"pair-specific budget")
        divisor = abs(a) if a else Q(1)
        weighted = tuple(x+y/divisor for x,y in zip(weighted,(a,b,c,allowance),strict=True))
    a,b,c,allowance = weighted
    require(a == 0 and b*(1 if side == "upper" else -1) > 0,"valid eliminated constraint")
    return -c/b,allowance/b


def audit(plan,inputs,captured,cert,brackets,exact,result,marker):
    frames,profiles,phases,_,decisive,clock,_ = bow.parent.setup(inputs,captured,cert,reread)
    require(all(result[k] == v for k,v in marker.items())
            and result["frames"] == [list(v) for v in frames]
            and [list(v) for v in decisive] == result["decisive_orders"]
            and tuple(map(Q,result["clock"])) == clock,"frozen frames and clock")
    pitch = [audit_lattice(plan,p,row) for p,row in zip(profiles,result["pitch_rows"],strict=True)]
    center,lever = map(Q,(inputs[0]["tilt_anchor_mm"],inputs[0]["tilt_lever_arm_mm"]))
    cap,uniform = map(Q,(plan["edge_bow_bound_mm"],plan["uniform_reference_mm"]))
    guard = uniform/max(pitch)
    require(Q(result["ordering_guard_fraction"]) == guard,"ordering guard enforces uniform limits")
    cap_rows = {(0,1,-cap),(0,-1,-cap)}

    @lru_cache(maxsize=None)
    def points(i,j):
        return mesh(profiles[i],profiles[j],center,lever)

    @lru_cache(maxsize=None)
    def rows(i,j):
        d = frames[i][0]-frames[j][0]
        return {(d*u,d*u*u,x) for u,x in points(i,j)}

    reference = brackets["cases"][plan["uniform_reference_mm"]]["pair_order_projections"]
    rejected = 0
    for pairs,card in zip(product(*((p,p[::-1]) for p in decisive)),reference,strict=True):
        require(card["pairs"] == [list(p) for p in pairs],"complete weak ordering census")
        source = {(a,b,c-2*uniform) for pair in pairs for a,b,c in rows(*pair)} | cap_rows
        admitted = check_projection(card,source,cap)
        require((admitted is not None) == (list(pairs) == decisive),"only one weak ordering survives")
        rejected += admitted is None

    original, = (x for x in exact["zero_translation"]["assessments"] if x["pair"] == plan["higher_load_pair"])
    roots = []
    for card,record in zip(original["directions"],result["lifted_directions"],strict=True):
        require(card["tested_order"] == record["tested_order"] and card["status"] == "excluded","same branch")
        available = {p:rows(*p) for p in (*decisive,tuple(card["tested_order"]))}
        affines = {}
        for key in ("lower","upper"):
            part = record["bounds"][key]
            intercept,slope = solve_row_group(key,part["chosen_terms"],card[key+"_rows"],available,pitch,cap)
            require((intercept,slope) == (Q(part["intercept"]),Q(part["slope"])),"independently lifted affine bound")
            affines[key] = intercept,slope
        b,m = affines["lower"]
        c,n = affines["upper"]
        r = (b-c)/(n-m)
        require(m <= 0 <= n and n > m and r == Q(record["fraction_threshold"]),"crossed bound intersection")
        roots.append((r,c+n*r,record))
    (r,q,winner),(opposite,_,_) = sorted(roots,key=lambda entry:entry[0])
    require(r == Q(result["lower_pitch_fraction"]) < guard < opposite,"mandatory direction and strict no-tie bound")
    h = Q(result["static_tilt_mm"])
    require(Q(result["static_edge_bow_mm"]) == q and abs(q) <= cap,"same boundary bow")
    for side in winner["bounds"].values():
        require(any(term["pair"] is not None for term in side["chosen_terms"]),"strict source inequality in retained order")
        for term in side["chosen_terms"]:
            a,b,c = map(Q,term["row"])
            require(a*h+b*q+c == r*Q(term["pitch_sum_mm"]),"binding rows at boundary")
    require(tuple(map(Q,result["boundary_minmax_mm"])) == (r*min(pitch),r*max(pitch)),"frame-width range")

    ref = Q(plan["reference_reading_fraction"])
    limits = []
    adjacent_checked = chain_checked = 0
    for phase,population in zip(PHASES,phases,strict=True):
        groups = order_at(frames,population,*clock)
        require(all(len(group) == 1 for group in groups),"strict shared-clock order")
        seq = [group[0] for group in groups]
        maxima = []
        for i,j in pairwise(seq):
            d = frames[i][0]-frames[j][0]
            maxima.append(extrema(points(i,j),d*h,d*q)[0])
            adjacent_checked += 1
        record = result["phases"][phase]
        require(maxima == list(map(Q,record["adjacent_demands_mm"])),"continuous extrema over source strip")
        all_chains = [(sum(maxima[i:j])/(pitch[seq[i]]+pitch[seq[j]]),i,j)
                      for i,j in combinations(range(len(seq)),2)]
        chain_checked += len(all_chains)
        bound,i,j = max(all_chains)
        require(bound == Q(record["exact_required_fraction"])
                and [seq[i],seq[j]] == record["binding_interval"],"all endpoint-budget chains checked")
        limits.append(bound)
        if ref > bound:
            errors = {int(k):Q(v) for k,v in record["constant_reading_errors_mm"].items()}
            require(Q(record["witness_pitch_fraction"]) == ref and set(errors) == set(seq)
                    and all(abs(errors[k]) <= ref*pitch[k] for k in seq)
                    and all(errors[j]-errors[i] > m for (i,j),m in zip(pairwise(seq),maxima,strict=True)),
                    "strict half-pitch witness for all locations")
    worst = max(limits)
    require(Q(result["upper_infimum_bound_pitch_fraction"]) == max(r,worst)
            and result["status"] == ("exact_open_infimum" if worst <= r else "bracketed"),"sharpness of threshold")
    return {"status": "PASS","weak_order_alternatives_excluded": rejected,
            "independent_source_rows": sum(len(p.positions) for p in profiles),
            "continuous_comparisons": adjacent_checked,"endpoint_budget_chains": chain_checked,
            "threshold_status": result["status"]}
