"""Reconstruct the edge scores, projected widths and conditional comparison."""

from fractions import Fraction as Q
from itertools import accumulate,pairwise

from extract_edges import crop_window
from run_width import raster
from gray_png import need


def verify_edges(plan,frame,side,patch,record):
    a,b,_,_ = crop_window(plan,frame,side)
    low,high = plan["edge_search_x"][frame][side]
    v = plan["vertical_radius_px"]
    sense = 1 if side == "left" else -1
    tested = 0
    need(set(record) == set(map(str,plan["contrast_widths_px"])),"complete contrast stencils")
    for k in plan["contrast_widths_px"]:
        q = (2*v+1)*k
        for y,actual in zip(plan["scan_rows"],record[str(k)],strict=True):
            per_row = [list(accumulate(line,initial=0)) for line in patch[y-b-v:y-b+v+1]]
            direct = [sense*sum(acc[x-a+k]-2*acc[x-a]+acc[x-a-k] for acc in per_row)
                      for x in range(low,high)]
            value = max(direct)
            matches = [low+i for i,x in enumerate(direct) if x == value]
            need(low < matches[0] <= matches[-1] < high-1 and Q(value,q) >= plan["minimum_average_contrast"],
                 "valid signed edge contrast")
            need(tuple(map(Q,actual)) == (Q(matches[0]+matches[-1]-1,2),Q(value,q)),
                 "independent raw edge cut")
            tested += 1
    return tested


def polyline(plan,original,frame,matrix,edge):
    x0,y0 = original["frames"][frame]["crop_xyxy"][:2]
    s = original["input_normalization_px"]
    a,b,c,d,e,f,g,h = map(Q,matrix)
    out = []
    for (x,_),y in zip(edge,plan["scan_rows"],strict=True):
        x,y = Q(x)-x0,Q(y)-y0
        denom = s+g*x+h*y
        need(denom > 0,"valid far-field projection")
        out.append(((d*x+e*y+f*s)/denom,(a*x+b*y+c*s)/denom))
    need(all(y<z for (y,_),(z,_) in pairwise(out)),"ordered projected polyline")
    return out


def sections(plan,orig,frame,matrix,edge_pair,observed):
    L,R = [polyline(plan,orig,frame,matrix,e) for e in edge_pair]
    low = max(L[0][0],R[0][0])
    high = min(L[-1][0],R[-1][0])
    need(low < high,"same axial overlap")
    slope = max(abs((v-u)/(z-y)) for (y,u),(z,v) in pairwise(R))
    nominal = Q(plan["nominal_plate_width_mm"])
    tick = Q(1,plan["pitch_ticks_per_mm"])
    for frac,saved in zip(plan["overlap_fractions"],observed,strict=True):
        t = low+Q(frac)*(high-low)
        edge = []
        for side in (L,R):
            v,w = next(((a,x),(b,y)) for (a,x),(b,y) in pairwise(side) if a <= t <= b)
            edge.append((v[1]*(w[0]-t)+w[1]*(t-v[0]))/(w[0]-v[0]))
        distance = edge[1]-edge[0]
        need(distance > 0,"positive section width")
        horizontal = nominal/distance
        square = horizontal**2*(1+slope**2)
        l,h = map(Q,saved)
        need(l <= horizontal < l+tick and h**2 >= square > (h-tick)**2,
             "independent outward bounds on pitch")


def audit(plan,original,parent,decodes,study,marker):
    frames = plan["edge_search_x"]
    need(set(study["cases"]) == set(frames) and all(study[key] == v for key,v in marker.items()),"study identity and frame roster")
    cuts = scenarios = cross_sections = 0
    ranges = {"03":[],"04":[]}
    for frame,case in study["cases"].items():
        specimen,time = frame.split("-")
        for side in ("left","right"):
            patch = raster(plan,frame,side,decodes["frames"][frame]["edges"][side])
            cuts += verify_edges(plan,frame,side,patch,case["detected_edges"][side])
        seen = set()
        for t,folds in parent["cases"][specimen]["cases"].items():
            for fold,models in folds.items():
                for name,model in models.items():
                    H = model["maps"][int(time=="late")]
                    for k in map(str,plan["contrast_widths_px"]):
                        key = f"{t}/{fold}/{name}/{k}"
                        seen.add(key)
                        rows = case["width_pitch_samples_mm"][key]
                        sections(plan,original,frame,H,
                                 [case["detected_edges"][side][k] for side in ("left","right")],rows)
                        scenarios += 1
                        cross_sections += len(rows)
                        ranges[specimen].extend(tuple(map(Q,v)) for v in rows)
        need(seen == set(case["width_pitch_samples_mm"]),"complete set of scale comparisons")
    for s,record in study["specimens"].items():
        p = parent["cases"][s]
        lo = min(v[0] for v in ranges[s])
        hi = max(v[1] for v in ranges[s])
        error = Q(p["observed_projective_axial_max_in_squares"])
        limit = Q(p["conditional_threshold_mm"])
        status = "below" if hi*error < limit else "above" if lo*error > limit else "intersects"
        need(tuple(map(Q,record["full_pitch_range_mm"])) == (lo,hi)
             and Q(record["max_paired_projective_residual_in_squares"]) == error
             and Q(record["front_threshold_mm"]) == limit
             and tuple(map(Q,record["conditional_local_residual_mm"])) == (lo*error,hi*error)
             and record["conditional_local_relation"] == status,"same conditional local threshold comparison")
    need(set(study["specimens"]) == set(ranges),"both specimens")
    return {"status":"PASS","independent_raw_edge_positions":cuts,
            "independent_mapped_cases":scenarios,"independent_cross_sections":cross_sections}
