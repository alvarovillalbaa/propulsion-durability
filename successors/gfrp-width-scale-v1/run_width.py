"""Use the nominal plate width to express checker residuals in physical units."""

import argparse
from bisect import bisect_right
from fractions import Fraction as Q
import gzip
from hashlib import sha256
from itertools import pairwise
from math import isqrt
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
FIDUCIALS = HERE.with_name("gfrp-fiducial-transfer-v1")
RECEIPT = OWNER/"docs/results/2026/12-03/gfrp-fiducial-transfer-verification.json"
FREEZE = HERE/"freeze.json"
STUDY = HERE/"results/study.json"
SOURCE = HERE/"source"

sys.path.insert(0,str(HERE.with_name("crack-front-raw-registration-v1")))
from run_raw import claim,digest,encode,need,read
from extract_edges import crop_window


def bind():
    plan = read(HERE/"protocol.json")
    receipt = read(RECEIPT)
    pin = plan["fiducial_receipt_sha256"]
    need(pin == digest(RECEIPT) and receipt["byte_identical_replay"]
         and receipt["status"] == receipt["independent_audit"]["status"] == "PASS","accepted checker projection")
    names = ("protocol.json","results/study.json","source/crop-verification.json")
    sources = {str(RECEIPT.relative_to(OWNER)):pin}
    for name in names:
        rel = str((FIDUCIALS/name).relative_to(OWNER))
        sources[rel] = receipt["files_sha256"][rel]
    source = plan["geometry_source"]
    sources[source["path"]] = source["sha256"]
    for name,pin in sources.items():
        src = OWNER/name
        need(src.is_relative_to(OWNER) and src.resolve() == src and digest(src) == pin,"confined exact ancestor")
    original = read(FIDUCIALS/"protocol.json")
    parent = read(FIDUCIALS/"results/study.json")
    prior_crops = read(FIDUCIALS/"source/crop-verification.json")
    native = SOURCE/"edge-crop-verification.json"
    decodes = read(native)
    need(decodes["status"] == "PASS" and set(decodes["frames"]) == set(plan["edge_search_x"])
         == set(original["frames"]),"same four photographs")
    sources[str(native.relative_to(OWNER))] = digest(native)
    for frame,info in decodes["frames"].items():
        old = prior_crops["frames"][frame]
        need(info["publisher_sha256"] == old["publisher_sha256"] and info["publisher_bytes"] == old["publisher_bytes"],
             "same native publisher bytes")
        for side in ("left","right"):
            src = SOURCE/f"{frame}-{side}.pgm.gz"
            want = info["edges"][side]["crop_gzip_sha256"]
            need(src.resolve() == src and digest(src) == want,"retained independently decoded edge crop")
            sources[str(src.relative_to(OWNER))] = want
    methods = ("README.md","protocol.json","extract_edges.py","run_width.py","audit_width.py")
    return plan,original,parent,decodes,{"study":plan["study"],"source_sha256":sources,
                                        "files_sha256":{n:digest(HERE/n) for n in methods}}


def raster(plan,frame,side,record):
    a,b,c,d = crop_window(plan,frame,side)
    w,h = c-a,d-b
    header = f"P5\n{w} {h}\n255\n".encode()
    raw = gzip.decompress((SOURCE/f"{frame}-{side}.pgm.gz").read_bytes())
    need(raw.startswith(header) and len(raw) == len(header)+w*h,"exact edge raster")
    pixels = raw[len(header):]
    need(sha256(pixels).hexdigest() == record["pixel_sha256"],"same independently decoded native pixels")
    return [pixels[start:start+w] for start in range(0,len(pixels),w)]


def detect(plan,frame,side,rows):
    x0,y0,_,_ = crop_window(plan,frame,side)
    start,stop = plan["edge_search_x"][frame][side]
    vr = plan["vertical_radius_px"]
    sign = 1 if side == "left" else -1
    profiles = [list(map(sum,zip(*rows[y-y0-vr:y-y0+vr+1],strict=True))) for y in plan["scan_rows"]]
    answer = {}
    for k in plan["contrast_widths_px"]:
        positions = []
        for row in profiles:
            scores = {x:sign*(sum(row[x-x0:x-x0+k])-sum(row[x-x0-k:x-x0])) for x in range(start,stop)}
            best = max(scores.values())
            xs = [x for x,v in scores.items() if v == best]
            need(xs[0] > start and xs[-1] < stop-1 and best >= plan["minimum_average_contrast"]*(2*vr+1)*k,
                 "interior signed edge contrast")
            positions.append([Q(xs[0]+xs[-1]-1,2),Q(best,(2*vr+1)*k)])
        answer[str(k)] = positions
    return answer


def warp(matrix,x,y,origin,scale):
    a,b,c,d,e,f,g,h = map(Q,matrix)
    p,q = (x-origin[0])/scale,(Q(y)-origin[1])/scale
    w = 1+g*p+h*q
    need(w > 0,"valid denominator beyond checker crop")
    return ((a*p+b*q+c)/w,(d*p+e*q+f)/w)


def interpolate(polyline,y):
    index = min(bisect_right([p[1] for p in polyline],y),len(polyline)-1)
    (a,b),(c,d) = polyline[index-1],polyline[index]
    need(b <= y <= d,"no extrapolation past retained edge samples")
    return a+(c-a)*(y-b)/(d-b)


def pitch_range(plan,original,frame,matrix,edges):
    origin = original["frames"][frame]["crop_xyxy"][:2]
    scale = original["input_normalization_px"]
    L,R = [[warp(matrix,xx[0],y,origin,scale) for xx,y in zip(each,plan["scan_rows"],strict=True)]
           for each in edges]
    need(all(b<d for side in (L,R) for (_,b),(_,d) in pairwise(side)),"monotone projected scanlines on each edge")
    lower,upper = max(L[0][1],R[0][1]),min(L[-1][1],R[-1][1])
    need(lower < upper,"overlapping projected axial extent")
    slope = max(abs((c-a)/(d-b)) for (a,b),(c,d) in pairwise(R))
    ticks = plan["pitch_ticks_per_mm"]
    samples = []
    for fraction in map(Q,plan["overlap_fractions"]):
        y = lower+fraction*(upper-lower)
        U = interpolate(R,y)-interpolate(L,y)
        need(U > 0,"positive reconstructed transverse width")
        lower_tick = (Q(plan["nominal_plate_width_mm"])*ticks/U).__floor__()
        squared = (Q(plan["nominal_plate_width_mm"])*ticks/U)**2*(1+slope**2)
        root = isqrt(squared.__floor__())
        upper_tick = root+(root**2 < squared)
        samples.append([Q(lower_tick,ticks),Q(upper_tick,ticks)])
    return samples


def build(plan,original,parent,decodes,marker):
    cases = {}
    for frame in plan["edge_search_x"]:
        edges = {k:detect(plan,frame,k,raster(plan,frame,k,decodes["frames"][frame]["edges"][k]))
                 for k in ("left","right")}
        specimen,phase = frame.split("-")
        matrices = parent["cases"][specimen]["cases"]
        details = {}
        for level,folds in matrices.items():
            for fold,models in folds.items():
                for method,record in models.items():
                    matrix = record["maps"][int(phase=="late")]
                    for k in edges["left"]:
                        details[f"{level}/{fold}/{method}/{k}"] = pitch_range(plan,original,frame,matrix,
                                                                            (edges["left"][k],edges["right"][k]))
        cases[frame] = {"detected_edges":edges,"width_pitch_samples_mm":details}
    summary = {}
    for s,record in parent["cases"].items():
        bounds = [pair for stage in ("ref","late")
                  for scale in cases[f"{s}-{stage}"]["width_pitch_samples_mm"].values() for pair in scale]
        lower,upper = min(p[0] for p in bounds),max(p[1] for p in bounds)
        change = Q(record["observed_projective_axial_max_in_squares"])
        target = Q(record["conditional_threshold_mm"])
        residual = lower*change,upper*change
        label = "below" if residual[1] < target else "above" if residual[0] > target else "intersects"
        summary[s] = {"full_pitch_range_mm":[lower,upper],"max_paired_projective_residual_in_squares":change,
                      "conditional_local_residual_mm": residual,"front_threshold_mm":target,
                      "conditional_local_relation":label}
    return marker|{"cases":cases,"specimens":summary}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs,method = bind()
    if args.action == "seal":
        need(not STUDY.parent.exists(),"fresh width-scale study")
        claim(FREEZE,method)
        print(digest(FREEZE))
        return
    need(read(FREEZE) == method and digest(FREEZE) == args.freeze_sha256,"pinned width-scale method")
    marker = {"study":method["study"],"freeze_sha256":args.freeze_sha256}
    first = STUDY.with_name("first-attempt.json")
    if args.action == "capture":
        STUDY.parent.mkdir()
        claim(first,marker)
        claim(STUDY,build(*inputs,marker))
        print(digest(STUDY))
        return
    need(read(first) == marker and digest(STUDY) == args.study_sha256,"pinned width-scale result")
    if args.action == "replay":
        need(encode(build(*inputs,marker)) == STUDY.read_bytes(),"byte-identical width-scale replay")
        print(digest(STUDY))
    else:
        from audit_width import audit
        sys.stdout.buffer.write(encode(audit(*inputs,read(STUDY),marker)|{"study_sha256":digest(STUDY)}))


if __name__ == "__main__":
    main()
