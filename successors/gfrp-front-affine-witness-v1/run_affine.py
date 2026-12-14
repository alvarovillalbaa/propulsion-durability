"""Bracket the independent raw-image radius needed for an affine match."""

import argparse
from bisect import bisect_right
from fractions import Fraction as Q
from itertools import combinations, product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PREVIOUS = HERE.with_name("gfrp-front-shape-v1")
RECEIPT = OWNER/"docs/results/2026/12-03/gfrp-front-shape-initial-verification.json"
FREEZE = HERE/"freeze.json"
RESULT = HERE/"results/study.json"

sys.path.insert(0,str(PREVIOUS))
import run_shape as prior
from run_shape import claim, digest, encode, need, read, transform


def bind():
    plan = read(HERE/"protocol.json")
    pin = plan["front_shape_receipt_sha256"]
    proof = read(RECEIPT)
    need(pin == digest(RECEIPT) and proof["byte_identical_replay"] and proof["gitless"]
         and proof["status"] == proof["independent_audit"]["status"] == "PASS", "verified paired front shape study")
    sources = proof["files_sha256"] | {str(RECEIPT.relative_to(OWNER)):pin}
    for path,want in sources.items():
        src = OWNER/path
        need(src.is_relative_to(OWNER) and src.resolve() == src and digest(src) == want,"confined exact input")
    *inputs,old = prior.bind()
    result = read(prior.RESULT)
    need(read(prior.FREEZE) == old and digest(prior.FREEZE) == proof["freeze_sha256"]
         and digest(prior.RESULT) == proof["study_sha256"],"same exact shape study")
    names = ("README.md","protocol.json","run_affine.py","audit_affine.py")
    frozen = {"study":plan["study"],"source_sha256":sources,"files_sha256":{n:digest(HERE/n) for n in names}}
    return plan,inputs,result,frozen


def select_segments(x,grid):
    out = {}
    for u in grid:
        j = bisect_right(x,u)-1
        need(0 <= j < len(x)-1,"probe in the original polyline")
        if x[j] == u:
            out[u] = ((j,Q(1)),)
        else:
            t = (u-x[j])/(x[j+1]-x[j])
            out[u] = ((j,1-t),(j+1,t))
    return out


def candidate_maps(source,front,fid_plan,fid,width,grid):
    first,last = source["transverse_sample_mm"]
    anchor = source["anchor_mm"]-first
    norm = fid_plan["input_normalization_px"]
    banks = {}
    for label,record in front["frames"].items():
        o = fid_plan["frames"][f"{label}-late"]["crop_xyxy"][:2]
        p = sum(map(Q,width["specimens"][label]["full_pitch_range_mm"]))/2
        nodes = [tuple((Q(v)-a)/norm for v,a in zip(record["sampled_rows"][str(t)]["raw_estimate_xy"],o,strict=True))
                 for t in range(first,last+1)]
        maps = {}
        for level,group in fid["cases"][label]["cases"].items():
            for fold,c in group.items():
                H = list(map(Q,c["projective"]["maps"][1]))
                projected = [transform(H,*z) for z in nodes]
                ax,ay = projected[anchor]
                X,Y = ([(v-base)*p for v in dim] for dim,base in zip(zip(*projected,strict=True),(ax,ay),strict=True))
                need(all(b > a for a,b in zip(X,X[1:])),"nominal transverse knots strictly ordered")
                S = select_segments(X,grid)
                used = [i for span in S.values() for i,_ in span]
                if len(set(used)) != len(used):
                    continue
                Y_at_grid = [sum(Y[i]*w for i,w in S[u]) for u in grid]
                maps[f"{level}-{fold}"] = (H,p,nodes,projected,S,Y_at_grid)
        banks[label] = maps
    return banks


def inverse(H,U,V):
    a,b,c,d,e,f,g,h = H
    q,r,s,t = a-g*U,b-h*U,d-g*V,e-h*V
    delta = q*t-r*s
    need(delta != 0,"invertible projective ray")
    x,y = U-c,V-f
    return (t*x-r*y)/delta,(q*y-s*x)/delta


def realize(grid,pair,error,nominal_upper,norm):
    bounds = [((error[j]-error[i]-2*nominal_upper)/(grid[j]-grid[i]),
               (error[j]-error[i]+2*nominal_upper)/(grid[j]-grid[i])) for i,j in combinations(range(len(grid)),2)]
    lo,hi = max(x[0] for x in bounds),min(x[1] for x in bounds)
    need(lo <= hi,"rounded nominal bound admits an affine fit")
    k = (lo+hi)/2
    centered = [v-k*u for v,u in zip(error,grid,strict=True)]
    a = (min(centered)+max(centered))/2
    moved = {}
    for label,model,sign in (("03",pair[0],1),("04",pair[1],-1)):
        H,p,nodes,projected,segments,_ = model
        displacements = [Q(0)]*len(nodes)
        for u,v in zip(grid,centered,strict=True):
            for i,_ in segments[u]:
                displacements[i] = sign*(v-a)/(2*p)
        offsets = []
        for (x,y),(X,Y),dist in zip(nodes,projected,displacements,strict=True):
            new_x,new_y = inverse(H,X,Y+dist)
            offsets.append([(new_x-x)*norm,(new_y-y)*norm])
        moved[label] = offsets
    worst = max(abs(v) for rows in moved.values() for node in rows for v in node)
    return {"radius_px":worst,"raw_offsets_px":moved,"tilt_mm_per_mm":k,"unanchored_intercept_mm":a}


def lower_inputs(plan,inputs):
    old,source,*rest = inputs
    lower = Q(plan["tested_lower_radius_px"])
    need(0 < lower < Q(source["raw_sensitivity_radius_px"]),"interior lower probe")
    return (old|{"perturbations":{"independent_offsets":old["perturbations"]["independent_offsets"]}},
            source|{"raw_sensitivity_radius_px":lower},*rest)


def build(plan,inputs,previous,marker):
    old,source,front,fid_plan,fid,width = inputs
    lower = prior.build(*lower_inputs(plan,inputs),marker)
    grid = previous["grid_mm"]
    options = candidate_maps(source,front,fid_plan,fid,width,grid)
    families = {}
    best = None
    for (a,A),(b,B) in product(options["03"].items(),options["04"].items()):
        key = a+"/"+b
        D = [v-u for u,v in zip(A[-1],B[-1],strict=True)]
        e = Q(previous["scenarios"]["nominal"]["pairs"][key]["affine_distance_mm"][1])
        outcome = realize(grid,(A,B),D,e,fid_plan["input_normalization_px"])
        families[key] = outcome["radius_px"]
        if best is None or outcome["radius_px"] < best["radius_px"]:
            best = outcome|{"map_pair":key}
    need(len(families) > 0 and best is not None,"has an explicit disjoint-support construction")
    lower_residual = lower["scenarios"]["independent_offsets"]["affine_distance_all_map_pairs_mm"][0]
    status = "radius_bracketed" if lower_residual > 0 and best["radius_px"] <= Q(source["raw_sensitivity_radius_px"]) else "unresolved"
    return marker|{"status":status,"tested_lower_radius_px":Q(plan["tested_lower_radius_px"]),
                   "lower_probe":lower,"construction_upper_radii_px":families,"witness":best}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs,method = bind()
    if args.action == "seal":
        need(not RESULT.parent.exists(),"fresh front affine witness study")
        claim(FREEZE,method)
        print(digest(FREEZE))
        return
    need(read(FREEZE) == method and digest(FREEZE) == args.freeze_sha256,"pinned GFRP affine witness method")
    marker = {"study":method["study"],"freeze_sha256":args.freeze_sha256}
    first = RESULT.with_name("first-attempt.json")
    if args.action == "capture":
        RESULT.parent.mkdir()
        claim(first,marker)
        claim(RESULT,build(*inputs,marker))
        print(digest(RESULT))
        return
    need(read(first) == marker and digest(RESULT) == args.study_sha256,"pinned GFRP affine witness outcome")
    if args.action == "replay":
        need(encode(build(*inputs,marker)) == RESULT.read_bytes(),"byte-identical GFRP affine witness replay")
        print(digest(RESULT))
    else:
        from audit_affine import audit
        sys.stdout.buffer.write(encode(audit(*inputs,lower_inputs(*inputs[:2]),read(RESULT),marker)|{"study_sha256":digest(RESULT)}))


if __name__ == "__main__":
    main()
