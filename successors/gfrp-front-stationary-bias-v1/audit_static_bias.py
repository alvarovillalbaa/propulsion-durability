"""Check stationary-bias duals and the continuous equal-clock witness."""

from collections import Counter
from fractions import Fraction as Q
from itertools import pairwise

from audit_history import archive, at
from run_static_bias import parent, require


def archive_table(old,frames,curves,ordinates):
    tables,nodes = {},{}
    for phase,(first,last) in old["phases"].items():
        series = [[(i,cycle) for i,(tag,cycle,_) in enumerate(frames) if tag == specimen][first:last] for specimen in (0,1)]
        times = [[(i,Q(cyc-src[0][1],src[-1][1]-src[0][1])) for i,cyc in src] for src in series]
        path = sorted({t for side in times for _,t in side})
        nodes[phase] = [(phase,t) for t in path]

        def observable(side,t):
            for i,tick in side:
                if t == tick:
                    return tuple(at(curves[i],z) for z in ordinates)
            for (i,a),(j,b) in pairwise(side):
                if a < t < b:
                    return tuple(((b-t)*at(curves[i],z)+(t-a)*at(curves[j],z))/(b-a) for z in ordinates)
            raise ValueError("audited clock outside the observed phase")

        for t in path:
            a,b = (observable(side,t) for side in times)
            tables[phase,t] = tuple(z-y for y,z in zip(a,b,strict=True))
    return nodes,tables


def check_fit(fit,expected,tables,positions,counts):
    frames = [(phase,Q(t)) for phase,t in fit["nodes"]]
    require(frames == expected,"exact registered endpoint or equal-fraction nodes")
    values = [tables[n] for n in frames]
    tagged = fit["point"]
    keys = {"error",*(f"{name}_{i}" for i in range(1,len(frames)) for name in ("ap","an","bp","bn"))}
    require(tagged.keys() == keys,"all nonnegative coordinate variables present")
    p = {tag:Q(v) for tag,v in tagged.items()}
    residual = Q(fit["residual_mm"])
    require(min(p.values()) >= 0 and p["error"] == residual, "same nonnegative claimed residual")
    offset = [Q(0)]+[p[f"ap_{i}"]-p[f"an_{i}"] for i in range(1,len(frames))]
    tilt = [Q(0)]+[p[f"bp_{i}"]-p[f"bn_{i}"] for i in range(1,len(frames))]
    observed = Q(0)
    for u,column in zip(positions,zip(*values,strict=True),strict=True):
        remaining = [v-a-b*u for v,a,b in zip(column,offset,tilt,strict=True)]
        stationary = (min(remaining)+max(remaining))/2
        local = max(abs(v-stationary) for v in remaining)
        require(local<=residual,"reconstructed stationary correction attains every registered knot")
        observed = max(observed,local)
    require(observed == Q(fit["attained_residual_mm"]) == residual,"same attained stationary discrepancy")

    intercept_mass,tilt_mass = [Q(0)]*len(frames),[Q(0)]*len(frames)
    rhs,total = Q(0),Q(0)
    seen = set()
    for tag,raw in fit["dual"]:
        i,j,k = map(int,tag.split(":"))
        w = Q(raw)
        require(tag not in seen and i != j and 0 <= i < len(frames) and 0 <= j < len(frames)
                and 0 <= k < len(positions) and w>0,"positive distinct valid support row")
        seen.add(tag)
        intercept_mass[i] -= w
        intercept_mass[j] += w
        tilt_mass[i] -= w*positions[k]
        tilt_mass[j] += w*positions[k]
        total += w
        rhs += w*(values[j][k]-values[i][k])
    require(all(v==0 for v in intercept_mass[1:]+tilt_mass[1:]) and 2*total<=1 and rhs==-residual,
            "exact stationary discrepancy dual bound")
    counts["supported_fits"] += 1
    counts["exact_support_rows"] += len(seen)
    counts["witness_knot_readouts"] += len(positions)*len(frames)
    return residual


def audit(plan,settings,old,science,frames,before,saved,marker):
    source = parent.run_retiming.prior.BENCHMARK
    registered,curves,seen = archive(source,science)
    require(all(saved[k]==v for k,v in marker.items()) and registered==frames==saved["frames"],"same study and archived frame roster")
    require(saved["windows"].keys()==old["shape_windows_mm"].keys(),"registered transverse strips")
    counts = Counter()
    summaries = {}
    for name,row in saved["windows"].items():
        a,b = map(Q,old["shape_windows_mm"][name])
        ordinates = sorted({a,b}|{z for positions,_ in curves for z in positions if a<z<b})
        require(row["transverse_union_knots"]==len(ordinates),"same complete union of spatial knots")
        origin,scale = Q(settings["tilt_origin_mm"]),Q(settings["tilt_report_baseline_mm"])
        u = [(y-origin)/scale for y in ordinates]
        phases,tables = archive_table(old,frames,curves,ordinates)
        require(set(row["scopes"])==set(plan["static_registration_scopes"]),"registered static bias scope")
        summaries[name] = {}
        for key,fit in row["scopes"].items():
            if key == "shared":
                pinned = [(phase,Q(t)) for phase,t in plan["shared_pinned_pair"]]
                require(all(t in (0,1) for _,t in pinned),"shared lower uses only mandatory phase endpoints")
                path = [node for phase in old["phases"] for node in phases[phase]]
            else:
                pinned,path = [(key,Q(0)),(key,Q(1))],phases[key]
                require(Q(fit["prior_affine_only_minimum_mm"]) == Q(before["windows"][name][key]["certified_upper_mm"]),
                        "same previously accepted affine-only comparator")
            low = check_fit(fit["pinned_lower_fit"],pinned,tables,u,counts)
            high = check_fit(fit["equal_phase_upper_fit"],path,tables,u,counts)
            status = "exact" if low==high else "enclosed"
            require(low<=high and [low,high]==list(map(Q,fit["optimal_residual_mm_bounds"])) and fit["status"]==status,
                    "proper lower and upper clock-uniform bounds")
            require(Q(fit["minimum_necessary_per_frame_axial_error_mm"])==low/2,"same half-residual necessary per-frame allowance")
            summaries[name][key] = {"status":status,"bounds_mm":[low,high]}
    return {"status":"PASS","source_rows":seen,"counts":dict(counts),"summary":summaries}
