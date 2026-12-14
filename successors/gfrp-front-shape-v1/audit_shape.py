"""Rebuild the shape comparison using projective derivatives and slice geometry."""

from fractions import Fraction as Q
from itertools import combinations, product

from gray_png import need


def components(H,point,axis):
    x,y = point
    a,b,c = H[3*axis:3*axis+3]
    g,h = H[6:]
    return a*x+b*y+c,1+g*x+h*y,a,b,g,h


def corner_bounds(H,point,axis,r):
    values = []
    for dx,dy in product((-r,r),repeat=2):
        n,d,*_ = components(H,(point[0]+dx,point[1]+dy),axis)
        need(d > 0,"audit positive checker denominator")
        values.append(n/d)
    return min(values),max(values)


def gradient(H,point,axis,r):
    n,d,a,b,g,h = components(H,point,axis)
    radius = r*(abs(g)+abs(h))
    need(d > radius,"audit positive denominator over shared translation")
    denominators = (d-radius)**2,(d+radius)**2
    cross = r*abs(a*h-g*b)
    bounds = []
    for linear,den_slope in ((a,g),(b,h)):
        deriv = linear*d-den_slope*n
        values = [v/q for v,q in product((deriv-cross,deriv+cross),denominators)]
        bounds.append((min(values),max(values)))
    return n/d,bounds


def rebuilt_vertices(H,points,origin,r,name):
    out = []
    for j,p in enumerate(points):
        if j == origin:
            out.append([(Q(0),Q(0))]*2)
            continue
        a = points[origin]
        coordinates = []
        for axis in (0,1):
            if name == "shared_offset":
                left,j1 = gradient(H,p,axis,r)
                right,j2 = gradient(H,a,axis,r)
                error = r*sum(max(abs(lo-anchor_hi),abs(hi-anchor_lo))
                              for (lo,hi),(anchor_lo,anchor_hi) in zip(j1,j2,strict=True))
                coordinates.append((left-right-error,left-right+error))
            else:
                radius = r if name == "independent_offsets" else Q(0)
                lo,hi = corner_bounds(H,p,axis,radius)
                low_anchor,high_anchor = corner_bounds(H,a,axis,radius)
                coordinates.append((lo-high_anchor,hi-low_anchor))
        out.append(coordinates)
    return out


def rectangle_slice(left,right,target):
    vertices = [*product(*left),*product(*right)]
    values = [y for x,y in vertices if target[0] <= x <= target[1]]
    for (a,y),(b,z) in combinations(vertices,2):
        if a == b:
            continue
        for x in target:
            if min(a,b) <= x <= max(a,b):
                values.append(((b-x)*y+(x-a)*z)/(b-a))
    return values


def rebuilt_profile(vertices,grid,pitch):
    gap = min(nxt[0][0]-old[0][1] for old,nxt in zip(vertices,vertices[1:]))
    need(gap > 0,"audit transverse orientation and separated boxes")
    values = {}
    for probe in grid:
        x = tuple(sorted(probe/p for p in pitch))
        need(vertices[0][0][1] <= x[0] <= x[1] <= vertices[-1][0][0],"audit common support")
        if probe == 0:
            values[probe] = Q(0),Q(0)
            continue
        section = []
        for left,right in zip(vertices,vertices[1:]):
            if left[0][0] <= x[1] and right[0][1] >= x[0]:
                section.extend(rectangle_slice(left,right,x))
        possible = [a*b for a,b in product((min(section),max(section)),pitch)]
        values[probe] = min(possible),max(possible)
    return values,gap*pitch[0]


def subtract(B,A):
    return {i:(B[i][0]-A[i][1],B[i][1]-A[i][0]) for i in A}


def contrast(v,witness):
    i,j,k = witness
    a,b,c = v[i],v[j],v[k]
    s = k-i
    low = ((k-j)*a[0]+(j-i)*c[0]-s*b[1])/s
    high = ((k-j)*a[1]+(j-i)*c[1]-s*b[0])/s
    return max(Q(0),low,-high)/2,max(-low,high)/2


def feasible_tilt(v,e):
    possible = [((v[j][0]-v[i][1]-2*e)/(j-i),(v[j][1]-v[i][0]+2*e)/(j-i)) for i,j in combinations(v,2)]
    return max(x[0] for x in possible) <= min(x[1] for x in possible)


def audit(plan,source,front,fid_plan,fid,width,result,marker):
    need(all(result[k] == v for k,v in marker.items()),"same frozen shape identity")
    grid_plan = plan["normalized_transverse_grid_mm"]
    grid = list(range(grid_plan["first"],grid_plan["last"]+1,grid_plan["step"]))
    need(grid == result["grid_mm"] and set(result["scenarios"]) == set(plan["perturbations"]),"same grid and scenario roster")
    whole_triples = list(combinations(grid,3))
    q = Q(source["raw_sensitivity_radius_px"],fid_plan["input_normalization_px"])
    first,last = source["transverse_sample_mm"]
    anchor = source["anchor_mm"]-first
    d = plan["ordinate_rounding_denominator_per_mm"]
    all_checks = {}
    for variant,rows in result["scenarios"].items():
        audited,reported = {},{}
        for label in ("03","04"):
            raw = front["frames"][label]["sampled_rows"]
            px,py = fid_plan["frames"][label+"-late"]["crop_xyxy"][:2]
            norm = fid_plan["input_normalization_px"]
            locations = [((Q(raw[str(i)]["raw_estimate_xy"][0])-px)/norm,(Q(raw[str(i)]["raw_estimate_xy"][1])-py)/norm)
                         for i in range(first,last+1)]
            pitch = tuple(map(Q,width["specimens"][label]["full_pitch_range_mm"]))
            if variant == "nominal":
                pitch = (sum(pitch)/2,)*2
            independent = {}
            logged = {}
            for threshold,group in fid["cases"][label]["cases"].items():
                for fold,item in group.items():
                    key = f"{threshold}-{fold}"
                    matrix = tuple(map(Q,item["projective"]["maps"][1]))
                    projected = rebuilt_vertices(matrix,locations,anchor,q,variant)
                    by_grid,gap = rebuilt_profile(projected,grid,pitch)
                    observed = rows["profiles"][label][key]
                    saved = {i:tuple(map(Q,observed["axial_mm"][str(i)])) for i in grid}
                    if variant != "shared_offset":
                        need(0 <= gap-Q(observed["min_transverse_gap_mm"]) < Q(1,d)
                             and all(0 <= a-saved[i][0] < Q(1,d) and 0 <= saved[i][1]-b < Q(1,d)
                                     for i,(a,b) in by_grid.items()),"original interval certified by corner-and-slice reconstruction")
                    independent[key] = {i:(Q((a*d).__floor__(),d),Q((b*d).__ceil__(),d)) for i,(a,b) in by_grid.items()}
                    logged[key] = saved
            need(len(independent) == 6 and set(independent) == set(rows["profiles"][label]),"exact six-map inventory")
            audited[label],reported[label] = independent,logged
        crossing_count = shape_count = 0
        independent_cross,independent_shape = [],[]
        values = []
        for a,b in product(reported["03"],reported["04"]):
            saved = rows["pairs"][a+"/"+b]
            D = subtract(reported["04"][b],reported["03"][a])
            actual_edges = D[grid[0]],D[grid[-1]]
            need(actual_edges == tuple(tuple(map(Q,x)) for x in saved["edges_mm"]),"checked both edge margins")
            e = max(Q(0),min(actual_edges[0][0],-actual_edges[1][1]))/2
            need(e == Q(saved["translation_halfwidth_lower_mm"]),"edge-based translation bound")
            crossing_count += e > 0
            lo,hi = map(Q,saved["affine_distance_mm"])
            witness = saved["lower_witness_mm"]
            need(feasible_tilt(D,lo) and (lo == 0 if witness is None else contrast(D,witness)[0] == lo),
                 "tight lower bound for the box relaxation")
            need(hi == max(contrast(D,triplet)[1] for triplet in whole_triples),"same complete affine upper bound")
            shape_count += lo > 0
            estimates = subtract(audited["04"][b],audited["03"][a])
            extra = max(Q(0),min(estimates[grid[0]][0],-estimates[grid[-1]][1]))/2
            proof = contrast(estimates,witness)[0] if witness is not None else Q(0)
            need((e == 0 or extra > 0) and (lo == 0 or proof > 0),"independent positive shape and crossing conclusions")
            independent_cross.append(extra)
            independent_shape.append(proof)
            values.append((e,lo,hi,actual_edges))
        need(len(values) == len(rows["pairs"]) == 36 and crossing_count == rows["crossing_map_pairs"],"complete map pairs")
        need(min(x[0] for x in values) == Q(rows["translation_halfwidth_lower_mm"])
             and [min(x[1] for x in values),max(x[2] for x in values)] == list(map(Q,rows["affine_distance_all_map_pairs_mm"])),
             "same aggregate translation and affine bounds")
        edge = [[min(x[3][i][0] for x in values),max(x[3][i][1] for x in values)] for i in (0,1)]
        need(edge == [list(map(Q,v)) for v in rows["edge_envelope_mm"]],"same aggregate edge envelopes")
        all_checks[variant] = {"map_pairs":len(values),"crossing_map_pairs":crossing_count,"positive_affine_lower_pairs":shape_count,
                               "independent_translation_lower_mm":min(independent_cross),"independent_affine_lower_mm":min(independent_shape)}
    return {"status":"PASS","scenarios":all_checks}
