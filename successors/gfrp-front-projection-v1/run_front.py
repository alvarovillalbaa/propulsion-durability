"""Reconcile the archived traces and compare checker maps at the crack front."""

import argparse
import csv
from fractions import Fraction as Q
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
SOURCE = HERE/"source"
RECEIPTS = OWNER/"docs/results/2026/12-03"
GRID = OWNER/"successors/benchmark-crack-front-v1/source"
FIDUCIAL = HERE.with_name("gfrp-fiducial-transfer-v1")
WIDTH = HERE.with_name("gfrp-width-scale-v1")
DECODE = HERE.with_name("crack-front-raw-registration-v1")
FREEZE = HERE/"freeze.json"
STUDY = HERE/"results/study.json"

sys.path.insert(0,str(FIDUCIAL))
from run_fiducials import solve_normal
from gray_png import crop,need
from run_raw import claim,digest,encode,read
from rgb_png import rows as rgb_rows


def bind():
    plan = read(HERE/"protocol.json")
    sources = {}
    receipts = {}
    for kind,name in (("fiducial","gfrp-fiducial-transfer"),("width","gfrp-width-scale"),("grid","gfrp-exported-grid")):
        path = RECEIPTS/f"{name}-verification.json"
        pin = plan[f"{kind}_receipt_sha256"]
        proof = read(path)
        need(digest(path) == pin and proof["byte_identical_replay"]
             and proof["status"] == proof["independent_audit"]["status"] == "PASS","accepted frozen antecedent")
        sources[path] = pin
        receipts[kind] = proof["files_sha256"]

    def inherit(path,kind):
        sources[path] = receipts[kind][str(path.relative_to(OWNER))]
        return path

    fid_plan = read(inherit(FIDUCIAL/"protocol.json","fiducial"))
    fid = read(inherit(FIDUCIAL/"results/study.json","fiducial"))
    width = read(inherit(WIDTH/"results/study.json","width"))
    inherit(FIDUCIAL/"run_fiducials.py","fiducial")
    for name in ("run_raw.py","markers.py","gray_png.py"):
        inherit(DECODE/name,"fiducial")
    intake_path = SOURCE/"intake.json"
    intake = read(intake_path)
    need(intake["status"] == "PASS","publisher photo hashes and independent decoder")
    sources[intake_path] = digest(intake_path)
    csv_sources = {}
    for label,frame in plan["frames"].items():
        specimen = "DEM_"+label
        csv_sources[label] = inherit(GRID/specimen/f'CrackExtension_Cycle{frame["cycle"]}.txt',"grid")
        native = inherit(FIDUCIAL/"source"/f"{specimen}.json","fiducial")
        annotated = SOURCE/f"{specimen}-annotated.json"
        sources[annotated] = digest(annotated)
        for variant,listing in (("annotated",annotated),("raw",native)):
            k = f"{label}-{variant}"
            info = intake["images"][k]
            row, = (r for r in read(listing) if r["filename"] == info["name"])
            pub = row["content_details"]
            path = SOURCE/f"{k}.png"
            need(info["publisher_bytes"] == pub["size"] == path.stat().st_size
                 and info["publisher_sha256"] == pub["sha256_hash"] and info["url"] == pub["download_url"]
                 and (variant == "raw" or row["folder_id"] == frame["annotated_folder"]),"versioned source bindings")
            sources[path] = info["publisher_sha256"]
    need(sum(v["publisher_bytes"] for v in intake["images"].values()) < plan["maximum_publisher_bytes"],
         "bounded native source retention")
    for path,pin in sources.items():
        need(path.resolve() == path and path.is_relative_to(OWNER) and digest(path) == pin,"confined exact input")
    files = ("README.md","protocol.json","rgb_png.py","run_front.py","audit_front.py")
    method = {"study":plan["study"],"files_sha256":{n:digest(HERE/n) for n in files},
              "source_sha256":{str(path.relative_to(OWNER)):pin for path,pin in sources.items()}}
    return plan,fid_plan,fid,width,csv_sources,intake,method


def profile(path):
    with path.open(newline="") as stream:
        return [tuple(map(Q,r)) for r in csv.reader(stream)]


def red_center(row,plan):
    lower,contrast = plan["red_channel_strict_minimum"],plan["red_minus_other_channels_strict_minimum"]
    red = [x//3 for x in range(0,len(row),3)
           if row[x] > lower and row[x]-max(row[x+1],row[x+2]) > contrast]
    need(red and red == list(range(red[0],red[-1]+1)) and len(red)<=3,"one contiguous red trace per row")
    return Q(red[0]+red[-1],2)


def reconcile(plan,original,codes):
    need(len(original) == len(codes),"one RGB row per numeric transverse sample")
    p = (original[-1][1]-original[0][1])/(len(original)-1)
    values = [u+x/p for u,(x,_) in zip(codes,reversed(original),strict=True)]
    origin = round(values[0])
    residual = max(abs(v-origin) for v in values)
    need(residual <= Q(plan["lattice_error_pixels"]),"red overlay matches all reversed CSV rows")
    return {"matched_rows":len(codes),"pitch_mm":p,"axial_display_origin_px":origin,
            "maximum_residual_px":residual}


def guess(label,u,v):
    if label == "03":
        return (round(2276-Q(497,500)*v+Q((u-100)*v,70000)),
                round(668+Q(491,500)*u+Q(7,250)*v))
    return (round(2164-Q(991,1000)*v+Q((u-100)*(v-650),90000)),
            round(874+Q(39,40)*u+Q(17,1000)*v))


def corr_moments(ref,trial):
    n = len(ref)
    total_a,total_b = sum(ref),sum(trial)
    cross = n*sum(a*b for a,b in zip(ref,trial,strict=True))-total_a*total_b
    scale = (n*sum(a*a for a in ref)-total_a**2)*(n*sum(b*b for b in trial)-total_b**2)
    return Q(cross**2,scale) if cross > 0 and scale > 0 else Q(0)


def match_texture(label,plan,annotation,raw):
    a,b,c,d = plan["raw_matching_crop"]
    k = plan["texture_search_radius"]
    offsets = tuple(product(plan["template_offsets"],repeat=2))
    found = []
    for v,u in product(plan["texture_rows"],plan["texture_columns"]):
        check = [annotation[v+j][3*(u+i)+1] for i,j in offsets]
        x0,y0 = guess(label,u,v)
        need(a <= x0-k-12 < x0+k+12 < c and b <= y0-k-12 < y0+k+12 < d,"search is inside registered raw crop")
        scored = [(corr_moments(check,[raw[y+i-b][x-j-a] for i,j in offsets]),x,y)
                  for x in range(x0-k,x0+k+1) for y in range(y0-k,y0+k+1)]
        best,runner = sorted(scored,reverse=True)[:2]
        score,x,y = best
        need(score > runner[0] and score >= Q(plan["minimum_squared_correlation"])
             and max(abs(x-x0),abs(y-y0)) < k,"unique strong interior texture match")
        found.append({"annotated_xy":[u,v],"raw_xy":[x,y],"correlation_squared":score})
    return found


def transform(matrix,u,v):
    a,b,c,d,e,f,g,h = matrix
    w = g*u+h*v+1
    need(w > 0,"valid warp denominator")
    return (a*u+b*v+c)/w,(d*u+e*v+f)/w


def photo_fit(plan,matches):
    design,targets = [],[]
    heldout = []
    for row in matches:
        u,v = row["annotated_xy"]
        x,y = row["raw_xy"]
        if v in plan["withheld_texture_rows"]:
            heldout.append(row)
            continue
        U,V,X,Y = [Q(t,1000) for t in (u,v,x,y)]
        design.extend(((U,V,1,0,0,0,-X*U,-X*V),(0,0,0,U,V,1,-Y*U,-Y*V)))
        targets.extend((X,Y))
    H = solve_normal(design,targets)
    residue = [max(abs(1000*t-p) for t,p in zip(transform(H,*(Q(q,1000) for q in r["annotated_xy"])),
                                               r["raw_xy"],strict=True)) for r in heldout]
    return {"map":H,"heldout_count":len(heldout),"heldout_max_component_error_px":max(residue),
            "heldout_component_errors_px":residue}


def corners(H,x,y,origin,scale,r):
    ys = [transform(H,(x+dx-origin[0])/scale,(y+dy-origin[1])/scale)[1]
          for dx,dy in product((-r,r),repeat=2)]
    return min(ys),max(ys)


def spread(ranges):
    return (max(Q(0),max(lo for lo,_ in ranges)-min(hi for _,hi in ranges)),
            max(hi for _,hi in ranges)-min(lo for lo,_ in ranges))


def sample(plan,label,fid_plan,fid,width,original,red,fit):
    bank = [list(map(Q,v["projective"]["maps"][1]))
            for fold in fid["cases"][label]["cases"].values() for v in fold.values()]
    frame = fid_plan["frames"][f"{label}-late"]
    origin = frame["crop_xyxy"][:2]
    scale = fid_plan["input_normalization_px"]
    r = plan["raw_sensitivity_radius_px"]
    comp = {}
    for t in range(plan["transverse_sample_mm"][0],plan["transverse_sample_mm"][1]+1):
        i = min(range(len(original)),key=lambda i:abs(original[i][1]-t))
        j = len(original)-i-1
        x,y = [v*1000 for v in transform(fit["map"],red[j]/1000,Q(j,1000))]
        comp[t] = (j,x,y,[corners(H,x,y,origin,scale,r) for H in bank])
    anchor = comp[plan["anchor_mm"]][3]
    metrics = {}
    for t,(j,x,y,ranges) in comp.items():
        aligned = [(a-d,b-c) for (a,b),(c,d) in zip(ranges,anchor,strict=True)] if t != plan["anchor_mm"] else [(0,0)]*len(ranges)
        metrics[str(t)] = {"annotation_row":j,"raw_estimate_xy":[x,y],"axial_spread_in_squares":spread(ranges),
                           "anchor_adjusted_spread_in_squares":spread(aligned)}
    physical = {}
    pitch_lo,pitch_hi = map(Q,width["specimens"][label]["full_pitch_range_mm"])
    for metric in ("axial_spread_in_squares","anchor_adjusted_spread_in_squares"):
        a = max(m[metric][0] for m in metrics.values())
        b = max(m[metric][1] for m in metrics.values())
        physical[metric.replace("_in_squares","_maximum_mm")] = [a*pitch_lo,b*pitch_hi]
    return {"sampled_rows":metrics,"conditional_maximums":physical,
            "front_threshold_mm":Q(width["specimens"][label]["front_threshold_mm"])}


def build(plan,fid_plan,fid,width,csv_sources,intake,marker):
    results = {}
    for label in plan["frames"]:
        pixels = list(rgb_rows(SOURCE/f"{label}-annotated.png",plan["frames"][label]["annotated_width_height"]))
        need(sha256(b"".join(pixels)).hexdigest() == intake["images"][label+"-annotated"]["native_rgb_sha256"],
             "independent full RGB decode")
        original = profile(csv_sources[label])
        red = [red_center(row,plan) for row in pixels]
        relation = reconcile(plan,original,red)
        raw = crop(SOURCE/f"{label}-raw.png",plan["raw_width_height"],plan["raw_matching_crop"])
        matches = match_texture(label,plan,pixels,raw)
        fit = photo_fit(plan,matches)
        ready = fit["heldout_max_component_error_px"] <= plan["maximum_heldout_mapping_error_px"]
        result = {"overlay":relation,"texture_matches":matches,"texture_fit":fit,
                  "status":"transfer_evaluated" if ready else "mapping_holdout_unresolved"}
        if ready:
            result.update(sample(plan,label,fid_plan,fid,width,original,red,fit))
        results[label] = result
    return marker|{"frames":results}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs,method = bind()
    if args.action == "seal":
        need(not STUDY.parent.exists(),"fresh front projection study")
        claim(FREEZE,method)
        print(digest(FREEZE))
        return
    need(read(FREEZE) == method and digest(FREEZE) == args.freeze_sha256,"pinned front projection method")
    marker = {"study":method["study"],"freeze_sha256":args.freeze_sha256}
    first = STUDY.with_name("first-attempt.json")
    if args.action == "capture":
        STUDY.parent.mkdir()
        claim(first,marker)
        claim(STUDY,build(*inputs,marker))
        print(digest(STUDY))
        return
    need(read(first) == marker and digest(STUDY) == args.study_sha256,"pinned front projection outcome")
    if args.action == "replay":
        need(encode(build(*inputs,marker)) == STUDY.read_bytes(),"byte-identical front projection replay")
        print(digest(STUDY))
    else:
        from audit_front import audit
        sys.stdout.buffer.write(encode(audit(*inputs,read(STUDY),marker)|{"study_sha256":digest(STUDY)}))


if __name__ == "__main__":
    main()
