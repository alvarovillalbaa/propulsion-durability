"""Verify marker identities, least-squares equations and held-out comparisons."""

from fractions import Fraction as Q
from hashlib import sha256

from audit_raw import literal_squares
from gray_png import need
from run_fiducials import SOURCE,raster,read


def controls(plan,frame,squares):
    a,b = frame["crop_xyxy"][:2]
    d = plan["centroid_units_per_raw_pixel"]
    k = plan["input_normalization_px"]
    x = {}
    for mark in squares:
        u,v = mark["center_xy_px"]
        x[mark["column"],mark["row"]] = Q(round(u*d)-a*d,k*d),Q(round(v*d)-b*d,k*d)
    return x


def verify_rank(design,dimension):
    basis = {}
    for row in design:
        row = list(map(Q,row))
        for i in range(len(row)):
            col = row[i]
            if not col:
                continue
            if i not in basis:
                basis[i] = [v/col for v in row]
                break
            row = [a-col*b for a,b in zip(row,basis[i],strict=True)]
        if len(basis) == dimension:
            break
    need(len(basis) == dimension,"independent full-rank checker design")


def verify_map(model,key,all_points,held):
    a,b,c,d,e,f,g,h = map(Q,model)
    rows = []
    cal_residuals = []
    leave = {}
    if key == "affine":
        need(g == h == 0,"zero projective terms for affine model")
    for (col,row),(x,y) in all_points.items():
        scale = 1+g*x+h*y
        need(scale > 0,"positive denominator over marker points")
        u,v = a*x+b*y+c-col*scale,d*x+e*y+f-row*scale
        if row in held:
            leave[col,row] = (u/scale,v/scale)
        else:
            coeffx = (x,y,1,0,0,0)
            coeffy = (0,0,0,x,y,1)
            if key == "projective":
                coeffx += (-col*x,-col*y)
                coeffy += (-row*x,-row*y)
            rows.extend((coeffx,coeffy))
            cal_residuals.extend((u,v))
    verify_rank(rows,len(rows[0]))
    need(all(sum(e*c for e,c in zip(cal_residuals,column,strict=True)) == 0
             for column in zip(*rows,strict=True)),"fit satisfies independently reconstructed normal equations")
    return leave


def check_maximum(expected,values):
    lines = tuple(values)
    need(list(map(Q,expected)) == [max(abs(v[k]) for v in lines) for k in (0,1)],"exact held-out maximum")


def audit(plan,threshold,result,marker):
    need(all(result[key] == value for key,value in marker.items()),"same sealed study")
    decoder = read(SOURCE/"crop-verification.json")
    frames = {}
    centroids = maps = paired = 0
    for label,frame in plan["frames"].items():
        rows = raster(label,frame)
        need(sha256(b"".join(rows)).hexdigest() == decoder["frames"][label]["pixel_sha256"],"independent native pixel digest")
        frames[label] = {}
        for t in plan["gray_thresholds"]:
            marks = literal_squares(rows,t,plan|frame)
            centroids += len(marks)
            frames[label][str(t)] = controls(plan,frame,marks)
    for specimen in ("03","04"):
        row = result["cases"][specimen]
        worst_projective = Q(0)
        levels = row["cases"]
        need(set(levels) == set(map(str,plan["gray_thresholds"])),"complete gray thresholds")
        for t,folds in levels.items():
            need(set(folds) == set(plan["heldout_rows"]),"complete checker regions")
            for fold,cases in folds.items():
                held = plan["heldout_rows"][fold]
                need(set(cases) == {"affine","projective"},"both registration families")
                for key,case in cases.items():
                    ref,late = [verify_map(model,key,frames[f"{specimen}-{phase}"][t],held)
                                for model,phase in zip(case["maps"],("ref","late"),strict=True)]
                    need(ref.keys() == late.keys(),"matched held-out positions")
                    check_maximum(case["reference_abs_max"],ref.values())
                    check_maximum(case["late_abs_max"],late.values())
                    deltas = [(p[0]-ref[k][0],p[1]-ref[k][1]) for k,p in late.items()]
                    check_maximum(case["paired_abs_max"],deltas)
                    if key == "projective":
                        worst_projective = max(worst_projective,max(abs(d[1]) for d in deltas))
                    maps += 2
                    paired += len(late)
        m = threshold[f"{specimen}-late"]
        need(Q(row["conditional_threshold_mm"]) == m
             and Q(row["observed_projective_axial_max_in_squares"]) == worst_projective
             and Q(row["square_pitch_for_equal_local_residual_mm"])*worst_projective == m,"conditional dimensional comparison")
    return {"status":"PASS","verified_crops":len(frames),"independent_centroid_measurements":centroids,
            "independent_full_rank_fits":maps,"heldout_paired_marker_tests":paired}
