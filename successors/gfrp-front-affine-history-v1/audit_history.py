"""Check every residual and both supporting inequalities for each fit."""

from bisect import bisect_right
from decimal import Decimal
from fractions import Fraction as Q
import json

from fronts import require


def archive(benchmark,plan):
    receipt = json.loads((benchmark/"source/acquisition.json").read_bytes())
    records,curves = [],[]
    seen = 0
    for spec_index,specimen in enumerate(plan["specimens"]):
        files = [(int(r["path"].split("Cycle")[-1].removesuffix(".txt")),benchmark/r["path"])
                 for r in receipt["files"] if r["path"].startswith(f"source/{specimen}/")]
        files.sort()
        require(len(files) == 8,"audit all published frames for one repeat")
        origin = files[0][0]
        for cyc,path in files:
            u,v = [],[]
            for line in path.read_text(encoding="ascii").splitlines():
                z,y = line.split(",")
                u.append(Q(Decimal(y)))
                v.append(Q(Decimal(z)))
            require(all(a < b for a,b in zip(u,u[1:])),"audit increasing source coordinates")
            records.append([spec_index,cyc,cyc-origin])
            curves.append((u,v))
            seen += len(u)
    return records,curves,seen


def at(curve,x):
    knots,values = curve
    i = bisect_right(knots,x)-1
    require(0 <= i < len(knots),"audit query within observed interval")
    if knots[i] == x:
        return values[i]
    require(i+1 < len(knots),"audit interpolates observed endpoints")
    lo,hi = knots[i],knots[i+1]
    return ((hi-x)*values[i]+(x-lo)*values[i+1])/(hi-lo)


def verify_fit(grid,keys,saved,edge):
    require(set(saved["pairs"]) == set(keys),"audit same fit group")
    s,e = Q(saved["slope_mm_per_mm"]),Q(saved["halfwidth_mm"])
    require(s*edge == Q(saved["edge_tilt_mm"]),"tilt at the declared transverse distance")
    maximum = Q(0)
    checked = 0
    for name in keys:
        row = saved["pairs"][name]
        p = grid[name]
        unshifted = list(p.values())
        tilt_only = [value-u*s for u,value in p.items()]
        lower,upper = min(tilt_only),max(tilt_only)
        center = Q(row["offset_mm"])
        residual = max(abs(value-center) for value in tilt_only)
        require(upper-center == center-lower == residual == Q(row["halfwidth_mm"]) <= e,
                "achieving curve over every continuous knot interval")
        require(Q(row["translation_only_halfwidth_mm"]) == (max(unshifted)-min(unshifted))/2,
                "independently checked translation-only baseline")
        maximum = max(maximum,residual)
        checked += len(p)
    require(maximum == e,"same attained minimax error")
    slopes = []
    for witness in saved["dual"]:
        key = witness["pair"]
        require(key in keys,"support belongs to a paired curve under fit")
        hi,lo = Q(witness["upper_u_mm"]),Q(witness["lower_u_mm"])
        D = grid[key]
        m = (lo-hi)/2
        require(m*s+(D[hi]-D[lo])/2 == e,"active line lower-bounds the group width at every slope")
        slopes.append(m)
    require(len(slopes) == 2 and min(slopes) < 0 <= max(slopes),"opposite supporting slopes give a global lower bound")
    return checked


def audit(benchmark,plan,science,archived,old_shape,result,marker):
    require(all(result[k] == v for k,v in marker.items()),"audit same frozen study")
    frames,curves,source_rows = archive(benchmark,plan)
    require(frames == result["frames"] == archived,"same archive timeline")
    paired = {f"checkpoint_{i+1}":(i,i+8) for i in range(8)}
    indices = dict(paired)
    for name,i in zip(plan["specimens"],(0,8),strict=True):
        for j in range(7):
            indices[f"{name}_{j+1}_to_{j+2}"] = i+j,i+j+1
    indices["previously_calibrated_pair"] = tuple(plan["pairs"]["prior_optical_pair"])
    require(result["pairs"] == {k:[frames[i],frames[j]] for k,(i,j) in indices.items()},"audited pair identities")
    groups = {name:[f"checkpoint_{i+1}" for i in range(a,b)] for name,(a,b) in plan["phases"].items()}
    groups["all_matched"] = list(paired)
    require(set(result["windows"]) == set(plan["shape_windows_mm"]),"both lateral windows")
    reference = Q(plan["reference_mm"])
    baseline = Q(plan["tilt_report_baseline_mm"])
    total_fits = total_knots = total_checks = 0
    for name,(a,b) in plan["shape_windows_mm"].items():
        row = result["windows"][name]
        different = {}
        for key,(i,j) in indices.items():
            P,R = curves[i],curves[j]
            require(max(P[0][0],R[0][0]) <= a < b <= min(P[0][-1],R[0][-1]),"same complete lateral span")
            query = sorted({Q(a),Q(b)}|{x for pts in (P[0],R[0]) for x in pts if a < x < b})
            different[key] = {x-reference:at(R,x)-at(P,x) for x in query}
            require(row["knots_by_pair"][key] == len(query),"all merged source knots and boundary intersections")
            total_knots += len(query)
        require(set(row["individual"]) == set(indices) and set(row["shared"]) == set(groups),"same dated shape groups")
        for key in indices:
            total_checks += verify_fit(different,[key],row["individual"][key],baseline)
        for key,members in groups.items():
            total_checks += verify_fit(different,members,row["shared"][key],baseline)
        total_fits += len(indices)+len(groups)
    require(result["calibrated_grid_reference_mm"] == old_shape["scenarios"]["nominal"]["affine_distance_all_map_pairs_mm"],
            "same preceding optical comparison")
    return {"status":"PASS","source_rows":source_rows,"continuous_profile_pair_knots":total_knots,
            "verified_fits":total_fits,"dual_support_lines":2*total_fits,"knot_fit_checks":total_checks}
