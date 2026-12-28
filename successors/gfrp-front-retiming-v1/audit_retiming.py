"""Check every retiming optimum from the archived rows and exact LP duals."""

from fractions import Fraction as Q
from itertools import pairwise

from audit_history import archive, at
from fronts import require


def reconstructed_grid(curves,pair,src,window,origin,scale):
    a,b = window
    S,A,B = [curves[i] for i in (src,*pair)]
    require(max(C[0][0] for C in (S,A,B)) <= a < b <= min(C[0][-1] for C in (S,A,B)),"audit observed transverse window")
    domain = [Q(a),*sorted({u for p,_ in (S,A,B) for u in p if a < u < b}),Q(b)]
    return [((x-origin)/scale,at(A,x)-at(S,x),at(B,x)-at(A,x)) for x in domain]


def row_vector(tag,grid,start,cap):
    if tag == "last_weight":
        return (Q(1),0,0,0,0,0),Q(1)
    if tag == "first_weight":
        require(start > 0,"audit selected strictly positive time floor")
        return (Q(-1),0,0,0,0,0),-start
    if tag == "error_cap":
        require(cap is not None,"audit declared tolerance row")
        return (0,0,0,0,0,Q(1)),cap
    sign,index = map(int,tag.split(":"))
    require(sign in (-1,1) and 0 <= index < len(grid),"real merged-knot constraint")
    u,d,g = grid[index]
    return (sign*g,-sign*u,sign*u,-sign,sign,Q(-1)),-sign*d


def verify_fit(grid,fit,start=Q(0),cap=None):
    named = ("weight","tilt_positive","tilt_negative","offset_positive","offset_negative","error")
    require(set(fit["point"]) == set(named),"audit same primal variables")
    point = tuple(Q(fit["point"][key]) for key in named)
    w,sp,sn,op,on,error = point
    require(min(point) >= 0 and start <= w <= 1 and (cap is None or error <= cap),"audit interval and error cap")
    differences = [over+w*growth-(sp-sn)*u-(op-on) for u,over,growth in grid]
    actual = max(map(abs,differences))
    require(actual == Q(fit["actual_residual_mm"]) <= error,"all source and interpolated curve knots satisfy the upper bound")
    objective = (0,0,0,0,0,-1) if cap is None else (-1,0,0,0,0,0)
    ids = set()
    combination = [Q(0)]*6
    rhs = Q(0)
    for tag,raw in fit["dual"]:
        weight = Q(raw)
        require(tag not in ids and weight > 0,"nonnegative sparse dual weights")
        ids.add(tag)
        row,bound = row_vector(tag,grid,start,cap)
        require(sum(c*x for c,x in zip(row,point,strict=True)) == bound,"every weighted inequality is tight")
        for i,c in enumerate(row):
            combination[i] += weight*c
        rhs += weight*bound
    require(all(v >= g for v,g in zip(combination,objective,strict=True))
            and rhs == sum(x*g for x,g in zip(point,objective,strict=True)),"exact dual gives matching universal lower bound")
    return w,error


def audit(benchmark,plan,old,science,frames,baseline,result,marker):
    require(all(result[k] == v for k,v in marker.items()),"same frozen retiming identity")
    identities,curves,source_rows = archive(benchmark,old)
    require(identities == frames == result["frames"],"complete archive timeline")
    require(set(result["windows"]) == set(old["shape_windows_mm"]),"same two transverse windows")
    origin,scale = Q(plan["tilt_origin_mm"]),Q(plan["tilt_report_baseline_mm"])
    gap = Q(plan["ordered_time_minimum_gap_cycles"])
    indices = {name:[i for i,f in enumerate(frames) if f[0] == k] for k,name in enumerate(old["specimens"])}
    summary = {}
    segment_checks = knot_checks = ordered_checks = 0
    for window,limits in old["shape_windows_mm"].items():
        row = result["windows"][window]
        require(set(row) == {s+"_to_"+t for s,t in plan["directions"]},"both interpolation directions")
        summary[window] = {}
        for src,tar in plan["directions"]:
            direction = src+"_to_"+tar
            require(set(row[direction]) == set(old["phases"]),"no interpolations cross the load switch")
            summary[window][direction] = {}
            for phase,(first,last) in old["phases"].items():
                source,target = indices[src][first:last],indices[tar][first:last]
                expected_intervals = list(pairwise(target))
                saved = row[direction][phase]
                require(saved["source_frames"] == source,"all ordered source frames")
                ordinal = max(Q(baseline["windows"][window]["individual"][f"checkpoint_{i+1}"]["halfwidth_mm"])
                              for i in range(first,last))
                require(Q(saved["ordinal_bound_mm"]) == ordinal,"same ordinal baseline")
                by_source = []
                for src_id,entry in zip(source,saved["segment_fits"],strict=True):
                    by_interval = {}
                    for pair,raw in zip(expected_intervals,entry,strict=True):
                        require(tuple(raw["target_interval"]) == pair,"only the recorded chronological segments")
                        grid = reconstructed_grid(curves,pair,src_id,limits,origin,scale)
                        require(raw["knots"] == len(grid),"same merged transverse knots")
                        fit = raw["fit"]
                        if fit["status"] != "certified":
                            require(fit["status"] in {"unresolved_basis","update_budget_unresolved"} and saved["status"] == "unresolved",
                                    "failed segment preserved")
                            continue
                        w,minimum = verify_fit(grid,fit)
                        a,b = [frames[i][1] for i in pair]
                        by_interval[pair] = (minimum,a+(b-a)*w,grid)
                        segment_checks += 1
                        knot_checks += len(grid)
                    by_source.append(by_interval)
                if any(set(group) != set(expected_intervals) for group in by_source):
                    summary[window][direction][phase] = {"status":"unresolved"}
                    continue
                best = [min((e,t) for e,t,_ in group.values()) for group in by_source]
                lower = max(e for e,_ in best)
                require(lower == Q(saved["standalone_lower_mm"]) <= ordinal
                        and [t for _,t in best] == list(map(Q,saved["independent_targets_cycles"])),"same continuous timing lower bound")
                order = saved["ordered"]
                if order["status"] != "attained":
                    require(saved["status"] == "unresolved","unattained lower bound retained")
                    summary[window][direction][phase] = {"status":"unresolved","lower_mm":lower}
                    continue
                clock = []
                for group,placement in zip(by_source,order["matches"],strict=True):
                    key = tuple(placement["target_interval"])
                    e,t,grid = group[key]
                    if order["mode"] == "independent_optima":
                        at_time,err = t,e
                    else:
                        require(order["mode"] == "earliest_feasible","same ordered witness mode")
                        a,b = [frames[i][1] for i in key]
                        first = max(Q(0),(clock[-1]+gap-a)/(b-a)) if clock else Q(0)
                        require(Q(placement["cap_mm"]) == lower and Q(placement["lower_weight"]) == first,"same ordered constraints")
                        w,err = verify_fit(grid,placement["fit"],first,lower)
                        at_time = a+(b-a)*w
                        knot_checks += len(grid)
                    require(at_time == Q(placement["target_cycle"]) and err <= lower and (not clock or at_time-clock[-1] >= gap),
                            "one-cycle-separated continuous time witness")
                    clock.append(at_time)
                    ordered_checks += 1
                require(saved["status"] == "exact_ordered","bounded witness attains the standalone lower bound")
                summary[window][direction][phase] = {"status":"exact_ordered","minimum_halfwidth_mm":lower,
                                                     "ordered_mode":order["mode"]}
    return {"status":"PASS","source_rows":source_rows,"certified_interval_optima":segment_checks,
            "knot_checks":knot_checks,"ordered_matches_checked":ordered_checks,"summary":summary}
