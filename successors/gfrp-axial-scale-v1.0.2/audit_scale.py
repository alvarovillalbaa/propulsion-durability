"""Verify simultaneous reading witnesses and continuous shift covers."""

from collections import Counter
from fractions import Fraction as Q
from itertools import pairwise
import sys

from run_scale import admission,arguments,bind,encode,need,probe_id,saved_result,source_frames
from audit import range_from_source,rectangle


def decode(key):
    name,cycles,changes,mode = key.split("|")
    need(mode in ("common","independent"),"explicit scale model identity")
    return name,tuple(map(int,cycles.split("/"))),tuple(map(Q,changes.split("/"))),mode=="common"


def height(curve,y,shift,strip):
    left,right = strip
    fraction = (y-left)/(right-left)
    return (curve.at(y+shift) -
            (curve.at(left+shift)*(right-y)+curve.at(right+shift)*(y-left))/(right-left)),fraction


def verify_probe(inputs,key,proof,count):
    plan,inherited,_,band = inputs
    _,_,strip,limit,_ = inherited
    specimen,cycles,shifts,common = decode(key)
    n = len(cycles)
    need(n>=2 and len(shifts)==n and all(abs(s)<=limit for s in shifts)
         and all(i<j for i,j in pairwise(cycles)), "valid source-frame probe")
    frames = source_frames(inherited,specimen,cycles)
    x = {k:Q(v) for k,v in proof["point"].items()}
    columns = ["s"]*n if common else [f"s{i}" for i in range(n)]
    pad = 2*Q(plan["reading_allowance_mm"])
    offsets = [(Q(0),Q(0))]+[(x[f"u{i}L"]-pad,x[f"u{i}R"]-pad) for i in range(1,n)]
    need(set(x)=={"r",*columns,*(f"u{i}{side}" for i in range(1,n) for side in "LR")}
         and min(x.values())>=0 and x["r"]<=1 and all(abs(x[k]-1)<=x["r"] for k in columns),
         "primal nonnegative coordinates and per-frame scale radius")
    left,right = strip
    ordinates = sorted(set(strip)|{v-s for curve,s in zip(frames,shifts,strict=True)
                                    for v in curve.positions if left<v-s<right})
    for y in ordinates:
        residuals = [height(curve,y,shift,strip) for curve,shift in zip(frames,shifts,strict=True)]
        images = [x[s]*v+(1-t)*u+t*w for s,(v,t),(u,w) in zip(columns,residuals,offsets,strict=True)]
        error = pad/2
        if n==2:
            need(-pad<=images[1]-images[0]<=(cycles[1]-cycles[0])*band+pad,
                 "pointwise two-frame reading witness")
        else:
            z = [max(h-error+min(Q(0),(later-earlier)*band) for h,earlier in zip(images,cycles,strict=True))
                 for later in cycles]
            need(all(abs(v-h)<=error for v,h in zip(z,images,strict=True)) and
                 all(0<=z[i+1]-z[i]<=(cycles[i+1]-cycles[i])*band for i in range(n-1)),
                 "one common reading correction per frame across the full sequence")
        count["primal_strip_knots_checked"] += 1

    masses = Counter()
    total = Q(0)
    seen = set()
    for constraint,token in proof["dual"]:
        weight = Q(token)
        need(weight>0 and constraint not in seen,"positive unique dual rows")
        seen.add(constraint)
        if constraint=="r:max":
            masses["r"] += weight
            total += weight
        elif constraint.startswith("s"):
            target,s = constraint.split(":")
            sign = int(s)
            need(target in columns and sign in (-1,1),"scale box row")
            masses["r"] -= weight
            masses[target] += weight*sign
            total += weight*sign
        else:
            role,i,j,y,sign = constraint.split(":")
            i,j,y,sign = int(i),int(j),Q(y),int(sign)
            need(role=="p" and 0<=i<j<n and left<=y<=right and sign in (-1,1),"valid profile inequality")
            f,t = height(frames[i],y,shifts[i],strip)
            g,_ = height(frames[j],y,shifts[j],strip)
            signed = weight*sign
            masses[columns[i]] -= signed*f
            masses[columns[j]] += signed*g
            for frame,coef in ((i,-signed),(j,signed)):
                if frame:
                    masses[f"u{frame}L"] += coef*(1-t)
                    masses[f"u{frame}R"] += coef*t
            rhs = ((cycles[j]-cycles[i])*band + (pad if i else 2*pad)) if sign>0 else (pad if i else Q(0))
            total += weight*rhs
        count["dual_rows_checked"] += 1
    need(total==-x["r"] and masses["r"]>=-1 and all(masses[v]>=0 for v in x if v!="r"),
         "nonnegative primal and exact matching dual optimum")
    count["exact_probes_checked"] += 1


def minima_independent(frames,strip,box,dual,count):
    out = []
    for slot,(curve,(lo,hi)) in enumerate(zip(frames,box,strict=True)):
        static = sum(Q(w)*int(key.split(":")[1]) for key,w in dual if key.startswith(f"s{slot}:"))
        signed = [(Q(key.split(":")[3]),Q(w)*int(key.split(":")[4])*(2*slot-1))
                  for key,w in dual if key.startswith("p:")]
        controls = set(strip)|{y for y,_ in signed}
        offsets = {lo,hi}|{k-y for k in curve.positions for y in controls if y+lo<k<y+hi}
        out.append(min(static+sum(w*height(curve,y,shift,strip)[0] for y,w in signed)
                       for shift in offsets))
        count["weighted_source_events_checked"] += len(offsets)
    return out


def verify_shift(inputs,old,row,probes,count):
    plan,inherited,_,band = inputs
    _,_,strip,radius,_ = inherited
    cycles = old["cycles"]
    frames = source_frames(inherited,old["specimen"],cycles)
    threshold = (cycles[1]-cycles[0])*band+4*Q(plan["reading_allowance_mm"])
    seeds = []
    original = old["with_independent_shifts"]["cover"]
    new = row["independent_shift"]
    for leaf in original:
        xy = tuple(map(Q,leaf["triangle_mm"]))
        boxes = rectangle(radius,leaf["path"])
        (a,b),(c,d) = [range_from_source(f,xy,window)[0] for f,window in zip(frames,boxes,strict=True)]
        candidates = [Q(0)]
        if c>b+threshold:
            candidates.append((c-b-threshold)/(abs(c)+abs(b)))
        if a>d+threshold:
            candidates.append((a-d-threshold)/(abs(d)+abs(a)))
        seeds.append(max(candidates))
    seed = min(seeds)
    need(seed>0 and seed==Q(new["inherited_lower_radius"]),"independent positive triangle-seed obstruction")
    leaves = new["leaves"]
    paths = sorted(leaves)
    need(len(paths)<=plan["maximum_rectangle_splits"]+1 and
         all(set(k)<={"0","1"} for k in paths) and
         sum(Q(1,2**len(k)) for k in paths)==1 and
         all(not b.startswith(a) for a,b in pairwise(paths)), "complete disjoint continuous shift cover")
    for path,leaf in leaves.items():
        box = rectangle(radius,path)
        center = tuple((a+b)/2 for a,b in box)
        key = probe_id(old["specimen"],cycles,center,False)
        need(key==leaf["center_probe"],"center dual at the correct translated frame positions")
        probe = probes[key]
        terms = minima_independent(frames,strip,box,probe["dual"],count)
        need(terms==list(map(Q,leaf["scale_column_minima"])),"independent event extrema of dual scale columns")
        R = Q(leaf["radius_for_support"])
        net = sum(max(-v*(1-R),-v*(1+R)) for v in terms)
        need(0<=R<=1 and Q(leaf["lower"])==max(Q(0),min(R,Q(probe["point"]["r"])-net)),
             "directly audited continuous lower bound")
        count["shift_rectangles_checked"] += 1
    lower = max(seed,min(Q(x["lower"]) for x in leaves.values()))
    group = {key:Q(pr["point"]["r"]) for key,pr in probes.items()
             if key.startswith(f'{old["specimen"]}|{"/".join(map(str,cycles))}|')}
    upper,key = min((r,k) for k,r in group.items())
    need(lower==Q(new["lower_radius"])<=upper==Q(new["upper_radius"]) and
         key==new["upper_probe"] and new["tolerance_met"]==(upper-lower<=Q(plan["target_pair_bracket_width"])),
         "same global lower and attained shift witness")
    return lower


def audit(inputs,result):
    plan,inherited,prior,band = inputs
    probes = result["probes"]
    count = Counter()
    for key,probe in probes.items():
        verify_probe(inputs,key,probe,count)
    lower = []
    for old,row in zip(prior["intervals"],result["intervals"],strict=True):
        name,cycles = old["specimen"],old["cycles"]
        key = probe_id(name,cycles,(Q(0),Q(0)),False)
        w = Q(old["nominal_affine_width_mm"])
        diameter = (cycles[1]-cycles[0])*band+4*Q(plan["reading_allowance_mm"])
        independent = Q(probes[key]["point"]["r"])
        shared = max(Q(0),1-diameter/w) if w else Q(0)
        need(name==row["specimen"] and cycles==row["cycles"] and key==row["nominal_probe"] and
             independent==Q(row["nominal_independent_radius"])<=shared==Q(row["nominal_common_radius"]),
             "paired nominal independent and common scale bounds")
        need(("with_independent_shifts" in old)==("independent_shift" in row),"same inherited robust roster")
        if "independent_shift" in row:
            lower.append(verify_shift(inputs,old,row,probes,count))
    target = inherited[0]["target"]
    cycles = inherited[0]["checkpoints"][target]
    joint = result["joint"]
    need(joint["specimen"]==target and joint["cycles"]==cycles,"same all-frame target")
    for label,common in (("common",True),("independent",False)):
        key = probe_id(target,cycles,[Q(0)]*len(cycles),common)
        record = joint["nominal"][label]
        need(record["probe"]==key and Q(record["minimum_radius"])==Q(probes[key]["point"]["r"]),
             "same joint frame witness")
    combined = joint["with_independent_shifts"]
    lo,hi = max(lower),Q(joint["nominal"]["independent"]["minimum_radius"])
    need(lo==Q(combined["lower_radius"])<=hi==Q(combined["upper_radius"]),"independent joint necessary and sufficient bounds")
    return {"status":"PASS",**count}


if __name__=="__main__":
    args = arguments(False)
    inputs,freeze = bind()
    marker = admission(freeze,args.freeze_sha256)
    result = saved_result(marker,args.study_sha256)
    need(result["status"]=="PASS" and all(result[k]==v for k,v in marker.items()), "same published calibration result")
    sys.stdout.buffer.write(encode(audit(inputs,result)|{"study_sha256":args.study_sha256}))
