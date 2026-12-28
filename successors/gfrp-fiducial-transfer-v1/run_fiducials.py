"""Verify held-out affine and projective checker registration."""

import argparse
from fractions import Fraction as Q
import gzip
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
DECODE = HERE.with_name("crack-front-raw-registration-v1")
GRID = HERE.with_name("gfrp-exported-grid-v1")/"results/study.json"
GRID_RECEIPT = OWNER/"docs/results/2026/12-03/gfrp-exported-grid-verification.json"
DECODE_RECEIPT = OWNER/"docs/results/2026/11-27/crack-front-raw-registration-verification.json"
FREEZE = HERE/"freeze.json"
STUDY = HERE/"results/study.json"
SOURCE = HERE/"source"

sys.path.insert(0,str(DECODE))
from gray_png import need
from markers import measure,plane
from run_raw import claim,digest,encode,read


def bind():
    plan = read(HERE/"protocol.json")
    methods = {}
    for path,key in ((GRID_RECEIPT,"exported_grid_receipt_sha256"),(DECODE_RECEIPT,"raw_registration_receipt_sha256")):
        methods[path] = plan[key]
        need(digest(path) == plan[key],"pinned prior verification")
    receipt = read(GRID_RECEIPT)
    need(receipt["status"] == receipt["independent_audit"]["status"] == "PASS"
         and receipt["byte_identical_replay"],"accepted exported-grid threshold")
    methods[GRID] = receipt["files_sha256"][str(GRID.relative_to(OWNER))]
    decoder = read(DECODE_RECEIPT)
    manifest = DECODE/"results/export-manifest.json"
    need(decoder["status"] == "PASS" and decoder["checks"]["isolated_stage"]["status"] == "PASS","accepted decoder evidence")
    methods[manifest] = decoder["files_sha256"][str(manifest.relative_to(OWNER))]
    shared = read(manifest)["files_sha256"]
    for name in ("gray_png.py","markers.py","run_raw.py","audit_raw.py"):
        path = DECODE/name
        methods[path] = shared[str(path.relative_to(OWNER))]
    for path,pin in methods.items():
        need(path.resolve() == path and path.is_relative_to(OWNER) and digest(path) == pin,"confined verified parent bytes")

    grid = read(GRID)
    need(grid["status"] == "exact_open_infimum","same exact threshold")
    limit = min(grid["lifted_directions"],key=lambda d:Q(d["fraction_threshold"]))
    r = Q(grid["lower_pitch_fraction"])
    need(r == Q(limit["fraction_threshold"]),"same deciding pair")
    frame_margin = {}
    for i in limit["tested_order"]:
        specimen,n,_ = grid["frames"][i]
        key = f"{specimen+3:02d}-late"
        need(plan["frames"][key]["name"] == f"{n:07d}.png","matched deciding original frame")
        frame_margin[key] = r*Q(grid["pitch_rows"][i]["pitch_mm"])

    decoder_check = read(SOURCE/"crop-verification.json")
    need(decoder_check["status"] == "PASS" and set(decoder_check["frames"]) == set(plan["frames"]),
         "all native crops independently checked")
    src_files = [SOURCE/"crop-verification.json"]
    listings = {s:read(SOURCE/f"{s}.json") for s in plan["publisher_folder_ids"]}
    src_files.extend(SOURCE/f"{s}.json" for s in listings)
    for label,frame in plan["frames"].items():
        pub, = (r["content_details"] for r in listings[frame["specimen"]] if r["filename"] == frame["name"])
        check = decoder_check["frames"][label]
        path = SOURCE/f"{label}.pgm.gz"
        need(check["publisher_sha256"] == pub["sha256_hash"] and check["publisher_bytes"] == pub["size"]
             and check["crop_gzip_sha256"] == digest(path),"same verified publisher crop")
        src_files.append(path)
    names = ("README.md","protocol.json","extract_crops.py","run_fiducials.py","audit_fiducials.py")
    sources = {str(p.relative_to(OWNER)):h for p,h in methods.items()}
    sources.update({str(p.relative_to(OWNER)):digest(p) for p in src_files})
    return plan,frame_margin,{"study":plan["study"],"source_sha256":sources,
                              "files_sha256":{n:digest(HERE/n) for n in names}}


def raster(label,frame):
    a,b,c,d = frame["crop_xyxy"]
    w,h = c-a,d-b
    header = f"P5\n{w} {h}\n255\n".encode()
    rows = gzip.decompress((SOURCE/f"{label}.pgm.gz").read_bytes())
    need(rows.startswith(header) and len(rows) == len(header)+w*h,"exact native grayscale crop")
    pixels = rows[len(header):]
    return [pixels[start:start+w] for start in range(0,len(pixels),w)]


def points(squares,frame,plan):
    x0,y0 = frame["crop_xyxy"][:2]
    unit,scale = plan["centroid_units_per_raw_pixel"],plan["input_normalization_px"]
    return {(r["column"],r["row"]):
            ((Q(round(x*unit),unit)-x0)/scale,(Q(round(y*unit),unit)-y0)/scale)
            for r in squares for x,y in [r["center_xy_px"]]}


def solve_normal(design,rhs):
    vec = list(zip(*design,strict=True))
    augmented = [[sum(x*y for x,y in zip(row,col,strict=True)) for col in (*vec,rhs)] for row in vec]
    n = len(vec)
    for k in range(n):
        pivot = next(i for i in range(k,n) if augmented[i][k])
        augmented[k],augmented[pivot] = augmented[pivot],augmented[k]
        values = augmented[k]
        augmented[k] = [Q(v)/values[k] for v in values]
        for i in (i for i in range(n) if i != k):
            factor = augmented[i][k]
            augmented[i] = [a-factor*b for a,b in zip(augmented[i],augmented[k],strict=True)]
    return [line[-1] for line in augmented]


def fits(calibration):
    raw = list(calibration.values())
    dest = list(calibration)
    affine = [v for k in (0,1) for v in plane(raw,[Q(p[k]) for p in dest])]
    # plane returns intercept first for each output coordinate.
    h0,h1,h2,j0,j1,j2 = affine
    ax = [h1,h2,h0,j1,j2,j0,Q(0),Q(0)]
    design, rhs = [], []
    for ((u,v),(x,y)) in calibration.items():
        design.extend(((x,y,1,0,0,0,-u*x,-u*y),(0,0,0,x,y,1,-v*x,-v*y)))
        rhs.extend((u,v))
    return {"affine":ax,"projective":solve_normal(design,rhs)}


def errors(matrix,heldout):
    a,b,c,d,e,f,g,h = matrix
    result = {}
    for (u,v),(x,y) in heldout.items():
        den = 1+g*x+h*y
        need(den > 0,"valid projective patch")
        result[(u,v)] = ((a*x+b*y+c)/den-u,(d*x+e*y+f)/den-v)
    return result


def compare(ref,late,holdout):
    need(set(ref) == set(late),"matched nominal checker positions")
    models = [fits({k:v for k,v in p.items() if k[1] not in holdout}) for p in (ref,late)]
    checks = [{k:v for k,v in p.items() if k[1] in holdout} for p in (ref,late)]
    rows = {}
    for method in ("affine","projective"):
        estimators = [m[method] for m in models]
        a,b = [errors(h,p) for h,p in zip(estimators,checks,strict=True)]
        largest = lambda measured: [max(abs(v[k]) for v in measured.values()) for k in (0,1)]
        rows[method] = {"maps":estimators,"reference_abs_max":largest(a),"late_abs_max":largest(b),
                        "paired_abs_max":largest({k:(v[0]-a[k][0],v[1]-a[k][1]) for k,v in b.items()})}
    return rows


def build(plan,threshold,marker):
    all_points = {}
    decoder = read(SOURCE/"crop-verification.json")
    for label,frame in plan["frames"].items():
        measure_out = measure(raster(label,frame),plan|frame)
        need(measure_out["crop_sha256"] == decoder["frames"][label]["pixel_sha256"],"same independently checked crop")
        all_points[label] = {level:points(squares,frame,plan) for level,squares in measure_out["squares"].items()}
    cases = {}
    for specimen in ("03","04"):
        values = {}
        for t in map(str,plan["gray_thresholds"]):
            a,b = (all_points[f"{specimen}-{name}"][t] for name in ("ref","late"))
            values[t] = {k:compare(a,b,held) for k,held in plan["heldout_rows"].items()}
        margin = threshold[f"{specimen}-late"]
        largest = max(v["projective"]["paired_abs_max"][1] for r in values.values() for v in r.values())
        cases[specimen] = {"cases":values,"observed_projective_axial_max_in_squares":largest,
                           "conditional_threshold_mm":margin,
                           "square_pitch_for_equal_local_residual_mm":margin/largest}
    return marker|{"cases":cases}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan,threshold,frozen = bind()
    if args.action == "seal":
        need(not STUDY.parent.exists(),"fresh fiducial study")
        claim(FREEZE,frozen)
        print(digest(FREEZE))
        return
    need(read(FREEZE) == frozen and digest(FREEZE) == args.freeze_sha256,"pinned fiducial method")
    marker = {"study":frozen["study"],"freeze_sha256":args.freeze_sha256}
    first = STUDY.with_name("first-attempt.json")
    if args.action == "capture":
        STUDY.parent.mkdir()
        claim(first,marker)
        claim(STUDY,build(plan,threshold,marker))
        print(digest(STUDY))
        return
    need(read(first) == marker and digest(STUDY) == args.study_sha256,"pinned fiducial outcome")
    if args.action == "replay":
        need(encode(build(plan,threshold,marker)) == STUDY.read_bytes(),"byte-identical fiducial replay")
        print(digest(STUDY))
    else:
        from audit_fiducials import audit
        sys.stdout.buffer.write(encode(audit(plan,threshold,read(STUDY),marker)|{"study_sha256":digest(STUDY)}))


if __name__ == "__main__":
    main()
