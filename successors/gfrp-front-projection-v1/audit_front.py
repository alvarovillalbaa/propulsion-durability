"""Recompute the trace, raw correspondences and projective comparison."""

from fractions import Fraction as Q
from hashlib import sha256
from itertools import product

from gray_png import crop,need
from rgb_png import rows as rgb_rows
from run_front import SOURCE,guess,profile


def recorded(values):
    return tuple(map(Q,values))


def trace(plan,pixels,original,info):
    rgb_min = plan["red_channel_strict_minimum"]
    contrast = plan["red_minus_other_channels_strict_minimum"]
    red = []
    for row in pixels:
        visible = [i for i,(r,g,b) in enumerate(zip(row[::3],row[1::3],row[2::3],strict=True))
                   if r > rgb_min and r-g > contrast and r-b > contrast]
        need(0 < len(visible) <= 3 and visible[-1]-visible[0] == len(visible)-1,"one native red mark run")
        red.append(Q(sum(visible),len(visible)))
    need(len(red) == len(original) == info["matched_rows"],"exact numeric and raster row count")
    origin = info["axial_display_origin_px"]
    p = Q(info["pitch_mm"])
    need(p*(len(red)-1) == original[-1][1]-original[0][1],"native CSV pitch")
    residuals = [abs((origin-red[len(red)-1-i])*p-x)/p for i,(x,_) in enumerate(original)]
    worst = max(residuals)
    need(worst == Q(info["maximum_residual_px"]) and worst <= Q(plan["lattice_error_pixels"]),
         "same reversed all-row lattice comparison")
    return red


def verify_matches(label,plan,pixels,raw,matches):
    left,top,_,_ = plan["raw_matching_crop"]
    radius = plan["texture_search_radius"]
    k = plan["template_offsets"]
    offsets = [(s,t) for s in k for t in k]
    n = len(offsets)
    for (v,u),match in zip(product(plan["texture_rows"],plan["texture_columns"]),matches,strict=True):
        need(match["annotated_xy"] == [u,v],"complete match roster")
        template = [pixels[v+t][(u+s)*3+1] for s,t in offsets]
        total = sum(template)
        kernel = [n*z-total for z in template]
        A = n*sum(z*z for z in template)-total**2
        x0,y0 = guess(label,u,v)
        got = tuple(match["raw_xy"])
        winner = Q(match["correlation_squared"])
        need(winner >= Q(plan["minimum_squared_correlation"])
             and max(abs(got[0]-x0),abs(got[1]-y0)) < radius,"registered match strength and search interior")
        for x,y in product(range(x0-radius,x0+radius+1),range(y0-radius,y0+radius+1)):
            patch = [raw[y-top+s][x-left-t] for s,t in offsets]
            dot = sum(k*p for k,p in zip(kernel,patch,strict=True))
            variance = n*sum(z*z for z in patch)-sum(patch)**2
            squared = Q(dot**2,A*variance) if dot>0 and A>0 and variance>0 else Q(0)
            need((squared == winner if (x,y) == got else squared < winner),"independent unique local texture maximum")


def evaluate(H,x,y):
    p = (x,y,Q(1))
    w = 1+H[6]*x+H[7]*y
    need(w > 0,"valid projected coordinates")
    return tuple(sum(a*b for a,b in zip(p,H[i:i+3],strict=True))/w for i in (0,3))


def verify_homography(plan,matches,fit):
    H = recorded(fit["map"])
    normal = [Q(0)]*8
    heldout = []
    for row in matches:
        u,v = (Q(t,1000) for t in row["annotated_xy"])
        x,y = (Q(t,1000) for t in row["raw_xy"])
        a,b = evaluate(H,u,v)
        if row["annotated_xy"][1] in plan["withheld_texture_rows"]:
            heldout.append(1000*max(abs(a-x),abs(b-y)))
        else:
            w = 1+H[6]*u+H[7]*v
            dx,dy = (a-x)*w,(b-y)*w
            changes = (u*dx,v*dx,dx,u*dy,v*dy,dy,-u*(x*dx+y*dy),-v*(x*dx+y*dy))
            normal = [w+z for w,z in zip(normal,changes,strict=True)]
    need(not any(normal),"independent photo-map normal equations")
    need(len(heldout) == fit["heldout_count"] and tuple(heldout) == recorded(fit["heldout_component_errors_px"])
         and max(heldout) == Q(fit["heldout_max_component_error_px"]),"literal withheld pixel errors")
    return H,max(heldout)


def ranges(plan,fid_plan,fid,label,location):
    origin = fid_plan["frames"][label+"-late"]["crop_xyxy"][:2]
    scale = fid_plan["input_normalization_px"]
    radius = plan["raw_sensitivity_radius_px"]
    box = tuple(product(*[((z-o-radius)/scale,(z-o+radius)/scale) for z,o in zip(location,origin,strict=True)]))
    answer = []
    for group in fid["cases"][label]["cases"].values():
        for fit in group.values():
            coefs = recorded(fit["projective"]["maps"][1])
            mapped = [evaluate(coefs,*q)[1] for q in box]
            answer.append((min(mapped),max(mapped)))
    return answer


def extent(values):
    low,high = zip(*values,strict=True)
    return max(0,max(low)-min(high)),max(high)-min(low)


def audit_samples(plan,fid_plan,fid,width,label,profile,red,H,item):
    a,b = plan["transverse_sample_mm"]
    samples = item["sampled_rows"]
    need(set(samples) == {str(y) for y in range(a,b+1)},"all registered transverse samples")
    compiled = {}
    for t,row in samples.items():
        j = row["annotation_row"]
        err = abs(profile[len(red)-1-j][1]-int(t))
        need(err == min(abs(y-int(t)) for _,y in profile),"nearest numeric profile row")
        x,y = evaluate(H,red[j]/1000,Q(j,1000))
        raw = x*1000,y*1000
        need(raw == recorded(row["raw_estimate_xy"]),"same mapped red center")
        compiled[t] = ranges(plan,fid_plan,fid,label,raw)
    anchor = str(plan["anchor_mm"])
    base = compiled[anchor]
    fields = ("axial_spread_in_squares","anchor_adjusted_spread_in_squares")
    maxs = [[Q(0),Q(0)] for _ in fields]
    for t,band in compiled.items():
        paired = [(a-d,b-c) for (a,b),(c,d) in zip(band,base,strict=True)]
        local = [extent(band),extent(paired) if t!=anchor else (Q(0),Q(0))]
        for i,k in enumerate(fields):
            need(recorded(samples[t][k]) == local[i],"same conditional spread")
            maxs[i] = [max(a,b) for a,b in zip(maxs[i],local[i],strict=True)]
    scale = recorded(width["specimens"][label]["full_pitch_range_mm"])
    for k,values in zip(fields,maxs,strict=True):
        result = item["conditional_maximums"][k.replace("_in_squares","_maximum_mm")]
        need(recorded(result) == tuple(a*b for a,b in zip(values,scale,strict=True)),"same nominal-width conversion")
    need(Q(item["front_threshold_mm"]) == Q(width["specimens"][label]["front_threshold_mm"]),"same threshold allocation")
    return len(samples)


def audit(plan,fid_plan,fid,width,csv_sources,intake,result,marker):
    need(set(result["frames"]) == set(plan["frames"]) and all(result[k] == v for k,v in marker.items()),"same sealed study")
    n_rgb = n_hold = n_sample = 0
    for label,frame in plan["frames"].items():
        row = result["frames"][label]
        pixels = list(rgb_rows(SOURCE/f"{label}-annotated.png",frame["annotated_width_height"]))
        need(sha256(b"".join(pixels)).hexdigest() == intake["images"][label+"-annotated"]["native_rgb_sha256"],
             "independent native decoder hash")
        numeric = profile(csv_sources[label])
        red = trace(plan,pixels,numeric,row["overlay"])
        raw = crop(SOURCE/f"{label}-raw.png",plan["raw_width_height"],plan["raw_matching_crop"])
        verify_matches(label,plan,pixels,raw,row["texture_matches"])
        H,error = verify_homography(plan,row["texture_matches"],row["texture_fit"])
        n_rgb += len(red)
        n_hold += row["texture_fit"]["heldout_count"]
        if error <= plan["maximum_heldout_mapping_error_px"]:
            need(row["status"] == "transfer_evaluated","admitted photo mapping")
            n_sample += audit_samples(plan,fid_plan,fid,width,label,numeric,red,H,row)
        else:
            need(row["status"] == "mapping_holdout_unresolved" and "sampled_rows" not in row,"retained failed mapping gate")
    return {"status":"PASS","verified_annotated_rows":n_rgb,
            "independent_withheld_texture_points":n_hold,"sampled_front_rows":n_sample}
