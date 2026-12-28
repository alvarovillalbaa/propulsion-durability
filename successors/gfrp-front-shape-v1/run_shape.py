"""Compare archived GFRP front shapes on a common calibrated axis."""

import argparse
from fractions import Fraction as Q
from itertools import combinations, product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
INITIAL = HERE.with_name("gfrp-front-projection-v1")
JOINT = HERE.with_name("gfrp-front-projection-v1.0.1")
RECEIPT = OWNER/"docs/results/2026/12-03/gfrp-front-projection-verification.json"
FREEZE = HERE/"freeze.json"
RESULT = HERE/"results/study.json"

sys.path.insert(0,str(INITIAL))
from run_front import claim, digest, encode, need, read, transform

sys.path.insert(0,str(JOINT))
from audit_joint import enclosure as shared_difference


def bind():
    plan = read(HERE/"protocol.json")
    pin = plan["projection_receipt_sha256"]
    prior = read(RECEIPT)
    need(pin == digest(RECEIPT) and prior["byte_identical_replay"] and prior["gitless"]
         and prior["status"] == prior["independent_audit"]["status"] == "PASS", "verified shared-location projection")
    names = prior["files_sha256"] | {str(RECEIPT.relative_to(OWNER)):pin}
    for path,want in names.items():
        src = OWNER/path
        need(src.is_relative_to(OWNER) and src.resolve() == src and digest(src) == want,"confined exact input")
    prev = read(JOINT/"results/study.json")
    need(prev["freeze_sha256"] == prior["freeze_sha256"] and digest(JOINT/"results/study.json") == prior["study_sha256"],
         "same verified projection result")
    fiducials = HERE.with_name("gfrp-fiducial-transfer-v1")
    inputs = (read(INITIAL/"protocol.json"),read(INITIAL/"results/study.json"),read(fiducials/"protocol.json"),
              read(fiducials/"results/study.json"),read(HERE.with_name("gfrp-width-scale-v1")/"results/study.json"))
    method = {"study":plan["study"], "source_sha256":names,
              "files_sha256":{n:digest(HERE/n) for n in ("README.md","protocol.json","run_shape.py","audit_shape.py")}}
    return plan,*inputs,method


def interval(values):
    return min(values),max(values)


def minus(a,b):
    return a[0]-b[1],a[1]-b[0]


def multiply(a,b):
    return interval([x*y for x,y in product(a,b)])


def outward(a,scale):
    return [Q((a[0]*scale).__floor__(),scale),Q((a[1]*scale).__ceil__(),scale)]


def translated_map(h,point,axis):
    x,y = point
    g,k = h[6:]
    den = 1+g*x+k*y
    need(den > 0,"positive checker denominator at the correspondence centre")
    a,b,c = h[3*axis:3*axis+3]
    return (0,0,0,a/den,b/den,(a*x+b*y+c)/den,g/den,k/den)


def corner_ranges(h,point,r):
    x,y = point
    corners = [transform(h,x+dx,y+dy) for dx,dy in product((-r,r),repeat=2)]
    return [interval(axis) for axis in zip(*corners,strict=True)]


def projected_vertices(h,points,anchor,r,scenario):
    centre = points[anchor]
    if scenario == "shared_offset":
        origin = [translated_map(h,centre,k) for k in (0,1)]
        return [((Q(0),Q(0)),)*2 if i == anchor else
                tuple(shared_difference(translated_map(h,p,k),origin[k],Q(0),Q(0),r) for k in (0,1))
                for i,p in enumerate(points)]
    radius = r if scenario == "independent_offsets" else Q(0)
    center_boxes = corner_ranges(h,centre,radius)
    return [((Q(0),Q(0)),)*2 if i == anchor else
            tuple(minus(a,b) for a,b in zip(corner_ranges(h,p,radius),center_boxes,strict=True))
            for i,p in enumerate(points)]


def interpolate(vertices,grid,pitch):
    monotonic = min(b[0][0]-a[0][1] for a,b in zip(vertices,vertices[1:]))
    need(monotonic > 0,"ordered transverse vertices for each realization")
    results = {}
    for u in grid:
        target = interval([u/p for p in pitch])
        need(vertices[0][0][1] <= target[0] <= target[1] <= vertices[-1][0][0],"common transverse support")
        if u == 0:
            results[u] = (Q(0),Q(0))
            continue
        options = []
        for (xa,ya),(xb,yb) in zip(vertices,vertices[1:]):
            if target[1] < xa[0] or target[0] > xb[1]:
                continue
            # On feasible segments the interpolation fraction is increasing in
            # target and decreasing in both endpoint coordinates.
            lo,hi = [(target[1-k]-xa[k])/(xb[k]-xa[k]) for k in (1,0)]
            la = min(1,max(0,lo)),min(1,max(0,hi))
            options.extend((1-v)*a+v*b for v,a,b in product(la,ya,yb))
        need(bool(options),"at least one possible intersection")
        results[u] = multiply(interval(options),pitch)
    return results,monotonic*pitch[0]


def affine_distance(rows,triples):
    lower,upper = Q(0),Q(0)
    witness = None
    for i,j,k,weight in triples:
        a,b,c = rows[i],rows[j],rows[k]
        margin_lo = weight*a[0]+(1-weight)*c[0]-b[1]
        margin_hi = weight*a[1]+(1-weight)*c[1]-b[0]
        grade = max(margin_lo,-margin_hi,Q(0))/2
        if grade > lower:
            lower,witness = grade,[i,j,k]
        upper = max(upper,abs(margin_lo)/2,abs(margin_hi)/2)
    return [lower,upper],witness


def pair_records(maps,grid):
    triples = [(i,j,k,Q(k-j,k-i)) for i,j,k in combinations(grid,3)]
    rows = {}
    for (a,A),(b,B) in product(maps["03"].items(),maps["04"].items()):
        difference = {i:minus(B["axial_mm"][str(i)],A["axial_mm"][str(i)]) for i in grid}
        left,right = difference[grid[0]],difference[grid[-1]]
        bound = max(Q(0),min(left[0],-right[1]))/2
        affine,witness = affine_distance(difference,triples)
        rows[a+"/"+b] = {"edges_mm":[left,right],"translation_halfwidth_lower_mm":bound,
                         "affine_distance_mm":affine,"lower_witness_mm":witness}
    return rows


def build(plan,source,front,fid_plan,fid,width,marker):
    g = plan["normalized_transverse_grid_mm"]
    grid = list(range(g["first"],g["last"]+1,g["step"]))
    scale = plan["ordinate_rounding_denominator_per_mm"]
    t0,t1 = source["transverse_sample_mm"]
    anchor = source["anchor_mm"]-t0
    r = Q(source["raw_sensitivity_radius_px"],fid_plan["input_normalization_px"])
    variants = {key:{label:{} for label in front["frames"]} for key in plan["perturbations"]}
    for label,record in front["frames"].items():
        need(record["status"] == "transfer_evaluated","positive inherited transfer gate")
        origin = fid_plan["frames"][f"{label}-late"]["crop_xyxy"][:2]
        pix = fid_plan["input_normalization_px"]
        points = [tuple((Q(v)-a)/pix for v,a in zip(record["sampled_rows"][str(t)]["raw_estimate_xy"],origin,strict=True))
                  for t in range(t0,t1+1)]
        pitch_bounds = list(map(Q,width["specimens"][label]["full_pitch_range_mm"]))
        need(0 < pitch_bounds[0] <= pitch_bounds[1],"positive conditional checker pitch")
        middle = sum(pitch_bounds)/2
        for thresh,by_fold in fid["cases"][label]["cases"].items():
            for fold,item in by_fold.items():
                h = list(map(Q,item["projective"]["maps"][1]))
                for variant in variants:
                    vertices = projected_vertices(h,points,anchor,r,variant)
                    axial,gap = interpolate(vertices,grid,[middle,middle] if variant == "nominal" else pitch_bounds)
                    variants[variant][label][f"{thresh}-{fold}"] = {"axial_mm":{str(u):outward(x,scale) for u,x in axial.items()},
                                                                    "min_transverse_gap_mm":outward((gap,gap),scale)[0]}
    results = {}
    for name,maps in variants.items():
        pairs = pair_records(maps,grid)
        cases = list(pairs.values())
        results[name] = {"profiles":maps,"pairs":pairs,
                         "crossing_map_pairs":sum(row["translation_halfwidth_lower_mm"] > 0 for row in cases),
                         "translation_halfwidth_lower_mm":min(row["translation_halfwidth_lower_mm"] for row in cases),
                         "affine_distance_all_map_pairs_mm":[min(row["affine_distance_mm"][0] for row in cases),
                                                            max(row["affine_distance_mm"][1] for row in cases)],
                         "edge_envelope_mm":[[min(row["edges_mm"][i][0] for row in cases),
                                             max(row["edges_mm"][i][1] for row in cases)] for i in (0,1)]}
    return marker|{"grid_mm":grid,"scenarios":results}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs,method = bind()
    if args.action == "seal":
        need(not RESULT.parent.exists(),"fresh front shape study")
        claim(FREEZE,method)
        print(digest(FREEZE))
        return
    need(read(FREEZE) == method and digest(FREEZE) == args.freeze_sha256,"pinned GFRP shape method")
    marker = {"study":method["study"],"freeze_sha256":args.freeze_sha256}
    first = RESULT.with_name("first-attempt.json")
    if args.action == "capture":
        RESULT.parent.mkdir()
        claim(first,marker)
        claim(RESULT,build(*inputs,marker))
        print(digest(RESULT))
        return
    need(read(first) == marker and digest(RESULT) == args.study_sha256,"pinned GFRP shape outcome")
    if args.action == "replay":
        need(encode(build(*inputs,marker)) == RESULT.read_bytes(),"byte-identical GFRP shape replay")
        print(digest(RESULT))
    else:
        from audit_shape import audit
        sys.stdout.buffer.write(encode(audit(*inputs,read(RESULT),marker)|{"study_sha256":digest(RESULT)}))


if __name__ == "__main__":
    main()
