"""Verify the smaller-radius exclusion and the raw-coordinate realization."""

from fractions import Fraction as Q
from itertools import product

from audit_shape import audit as audit_shape
from gray_png import need


def forward(matrix,point):
    x,y = point
    den = 1+matrix[6]*x+matrix[7]*y
    need(den > 0,"audit positive projective denominator")
    return tuple((matrix[i]*x+matrix[i+1]*y+matrix[i+2])/den for i in (0,3))


def all_supports(xs,grid):
    result = {}
    need(all(a < b for a,b in zip(xs,xs[1:])),"ordered transverse knots")
    for u in grid:
        on_knot = [i for i,x in enumerate(xs) if x == u]
        if on_knot:
            result[u] = on_knot
        else:
            left, = [i for i,(l,r) in enumerate(zip(xs,xs[1:])) if l < u < r]
            result[u] = [left,left+1]
    return result


def polyline(xs,ys,supports,grid):
    out = {}
    for u in grid:
        knots = supports[u]
        if len(knots) == 1:
            out[u] = ys[knots[0]]
        else:
            i,j = knots
            width = xs[j]-xs[i]
            out[u] = ((xs[j]-u)*ys[i]+(u-xs[i])*ys[j])/width
    return out


def audit(plan,inputs,previous,lower_inputs,result,marker):
    need(all(result[k] == v for k,v in marker.items()),"same frozen witness identity")
    _,source,front,fid_plan,fid,width = inputs
    lower = audit_shape(*lower_inputs,result["lower_probe"],marker)
    scenario = lower["scenarios"]["independent_offsets"]
    need(Q(result["tested_lower_radius_px"]) == Q(plan["tested_lower_radius_px"]),"same independent-radius exclusion probe")
    output = result["witness"]
    selected = dict(zip(("03","04"),output["map_pair"].split("/"),strict=True))
    grid = previous["grid_mm"]
    first,last = source["transverse_sample_mm"]
    center = source["anchor_mm"]-first
    scale = fid_plan["input_normalization_px"]
    witness = {}
    eligible = {}
    radii = []
    points = 0
    for label in ("03","04"):
        ox,oy = fid_plan["frames"][label+"-late"]["crop_xyxy"][:2]
        old = front["frames"][label]["sampled_rows"]
        pitch = sum(map(Q,width["specimens"][label]["full_pitch_range_mm"]))/2
        raw = [((Q(old[str(i)]["raw_estimate_xy"][0])-ox)/scale,(Q(old[str(i)]["raw_estimate_xy"][1])-oy)/scale)
               for i in range(first,last+1)]
        eligible[label] = []
        for thresh,group in fid["cases"][label]["cases"].items():
            for fold,c in group.items():
                key = f"{thresh}-{fold}"
                M = tuple(map(Q,c["projective"]["maps"][1]))
                original = [forward(M,node) for node in raw]
                cx,cy = original[center]
                xs = [(x-cx)*pitch for x,y in original]
                support = all_supports(xs,grid)
                used = [i for knot in support.values() for i in knot]
                if len(used) == len(set(used)):
                    eligible[label].append(key)
                if key != selected[label]:
                    continue
                moved = [tuple(map(Q,r)) for r in output["raw_offsets_px"][label]]
                corrected = []
                for i,((x,y),(dx,dy)) in enumerate(zip(raw,moved,strict=True)):
                    U,V = forward(M,(x+dx/scale,y+dy/scale))
                    need(U == original[i][0] and (i in used or dx == dy == 0),"raw witness preserves exact transverse coordinate")
                    corrected.append((V-cy)*pitch)
                    radii.extend((abs(dx),abs(dy)))
                    points += 1
                witness[label] = polyline(xs,corrected,support,grid)
    valid_pairs = {a+"/"+b for a,b in product(eligible["03"],eligible["04"])}
    tested = result["construction_upper_radii_px"]
    need(set(tested) == valid_pairs and output["map_pair"] in tested,"complete disjoint-support inventory")
    D = Q(output["unanchored_intercept_mm"])
    k = Q(output["tilt_mm_per_mm"])
    need(all(witness["04"][u]-witness["03"][u] == D+k*u for u in grid),"all twenty-one exact affine equalities")
    need(max(radii) == Q(output["radius_px"]) == Q(tested[output["map_pair"]]) == min(map(Q,tested.values())),
         "same raw-pixel witness radius")
    supported = scenario["positive_affine_lower_pairs"] == scenario["map_pairs"] == 36
    success = supported and max(radii) <= Q(source["raw_sensitivity_radius_px"])
    need(result["status"] == ("radius_bracketed" if success else "unresolved"),"same scientific outcome")
    return {"status":"PASS","lower_probe":scenario,"witness_knots":points,"witness_probes":len(grid),
            "eligible_pairs":len(valid_pairs),"radius_bracketed":success}
