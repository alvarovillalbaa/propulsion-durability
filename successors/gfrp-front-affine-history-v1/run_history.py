"""Certify continuous front agreement with separate or shared affine tilt."""

import argparse
from fractions import Fraction as Q
from itertools import pairwise
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
BENCHMARK = HERE.with_name("benchmark-crack-front-v1")
PROJECTION = HERE.with_name("gfrp-front-projection-v1")
SHAPE = HERE.with_name("gfrp-front-shape-v1")
FRONTIER = HERE.with_name("gfrp-autonomous-front-bow-threshold-v1")
RECEIPTS = OWNER/"docs/results/2026/12-03"
FREEZE = HERE/"freeze.json"
RESULT = HERE/"results/study.json"

sys.path.insert(0,str(BENCHMARK))
from fronts import bind as admit, crop, digest, encoded, load, read, require


def claim(path,obj):
    with path.open("xb") as stream:
        stream.write(encoded(obj))


def receipt(plan,key,name):
    path = RECEIPTS/name
    pin = plan[key]
    record = load(path)
    require(pin == digest(path) and record["status"] == record["independent_audit"]["status"] == "PASS"
            and record["byte_identical_replay"] and record["gitless"],"accepted antecedent")
    return record,{str(path.relative_to(OWNER)):pin}


def bind():
    plan = load(HERE/"protocol.json")
    root,paths = receipt(plan,"frontier_receipt_sha256","gfrp-autonomous-front-bow-threshold-verification.json")
    optical,extras = receipt(plan,"calibrated_shape_receipt_sha256","gfrp-front-shape-initial-verification.json")
    paths.update(extras)
    src_root = str(BENCHMARK.relative_to(OWNER))+"/"
    paths.update({name:pin for name,pin in root["files_sha256"].items() if name.startswith(src_root)})
    for path,record in ((FRONTIER/"results/study.json",root),(SHAPE/"results/study.json",optical),
                        (PROJECTION/"protocol.json",optical)):
        rel = str(path.relative_to(OWNER))
        paths[rel] = record["files_sha256"][rel]
    require(digest(FRONTIER/"results/study.json") == root["study_sha256"]
            and digest(SHAPE/"results/study.json") == optical["study_sha256"],"same prior outcomes")
    for name,pin in paths.items():
        p = OWNER/name
        require(p.is_relative_to(OWNER) and p.resolve() == p and digest(p) == pin,"confined exact input")
    science = load(BENCHMARK/"protocol.json")
    older = load(FRONTIER/"results/study.json")
    cycles = [int(load(PROJECTION/"protocol.json")["frames"][name]["cycle"]) for name in ("03","04")]
    require([older["frames"][i][1] for i in plan["pairs"]["prior_optical_pair"]] == cycles,"same previously calibrated frames")
    low, = [pair for pair in older["decisive_orders"] if all(older["frames"][i][2] == 140000 for i in pair)]
    require(sorted(older["frames"][i][1] for i in low) == sorted(plan["native_photo_intake"]["cycles"]),"same low-load decisive pair")
    old_shape = load(SHAPE/"results/study.json")
    files = ("README.md","protocol.json","run_history.py","audit_history.py")
    frozen = {"study":plan["study"],"source_sha256":paths,"files_sha256":{n:digest(HERE/n) for n in files}}
    return plan,science,older["frames"],old_shape,frozen


def cross(a,b,c):
    return (b[0]-a[0])*(c[1]-b[1])-(b[1]-a[1])*(c[0]-b[0])


def hull(data,upper):
    result = []
    for p in data:
        while len(result) > 1:
            bend = cross(result[-2],result[-1],p)
            if (bend < 0 if upper else bend > 0):
                break
            result.pop()
        result.append(p)
    return result


def support(points,s,maximum):
    selector = max if maximum else min
    return selector(points,key=lambda row:row[1]-s*row[0])


def width_lines(data,name):
    upper,lower = hull(data,True),hull(data,False)
    tangents = sorted({(b[1]-a[1])/(b[0]-a[0]) for H in (upper,lower) for a,b in pairwise(H)})
    tests = [tangents[0]-1,*((a+b)/2 for a,b in pairwise(tangents)),tangents[-1]+1]
    lines = []
    for s in tests:
        lo,hi = support(lower,s,False),support(upper,s,True)
        lines.append(((lo[0]-hi[0])/2,(hi[1]-lo[1])/2,name,hi[0],lo[0]))
    return lines


def shared_minimum(lines):
    parallel = {}
    for row in lines:
        m,b,*_ = row
        if m not in parallel or b > parallel[m][1]:
            parallel[m] = row
    envelope = []
    for m in sorted(parallel):
        row = parallel[m]
        start = None
        while envelope:
            before,edge = envelope[-1]
            start = (before[1]-row[1])/(row[0]-before[0])
            if edge is None or start > edge:
                break
            envelope.pop()
        envelope.append((row,start))
    offered = [(edge,i) for i,(line,edge) in enumerate(envelope) if line[0] >= 0]
    s,index = offered[0]
    require(s is not None and index > 0,"two finite envelope supports straddle the minimum")
    left,right = [envelope[i][0] for i in (index-1,index)]
    e = left[0]*s+left[1]
    require(left[0] < 0 <= right[0] and e == right[0]*s+right[1],"active opposite slope lines")
    return s,e,[{"pair":name,"upper_u_mm":hi,"lower_u_mm":lo} for _,_,name,hi,lo in (left,right)]


def fit(data,lines,group,baseline):
    s,e,dual = shared_minimum([line for key in group for line in lines[key]])
    rows = {}
    for key in group:
        shifted = [v-s*u for u,v in data[key]]
        a,b = min(shifted),max(shifted)
        unshifted = [value for _,value in data[key]]
        rows[key] = {"offset_mm":(a+b)/2,"halfwidth_mm":(b-a)/2,
                     "translation_only_halfwidth_mm":(max(unshifted)-min(unshifted))/2}
    require(e == max(row["halfwidth_mm"] for row in rows.values()),"attaining correction")
    return {"slope_mm_per_mm":s,"edge_tilt_mm":s*baseline,"halfwidth_mm":e,"pairs":rows,"dual":dual}


def assemble(plan,records):
    matching = {f"checkpoint_{i+1}":(i,i+8) for i in range(8)}
    other = {f"{name}_{i+1}_to_{i+2}":(base+i,base+i+1) for name,base in zip(plan["specimens"],(0,8),strict=True)
             for i in range(7)}
    optical_key = "previously_calibrated_pair"
    index = matching|other|{optical_key:tuple(plan["pairs"]["prior_optical_pair"])}
    catalogue = {name:[records[i],records[j]] for name,(i,j) in index.items()}
    groups = {name:list(matching)[a:b] for name,(a,b) in plan["phases"].items()}|{"all_matched":list(matching)}
    return index,catalogue,groups


def build(plan,science,archived,old_shape,marker):
    slots = admit(science)
    profiles = []
    records = []
    for number,specimen in enumerate(plan["specimens"]):
        entries = sorted(slots[specimen].items())
        require(len(entries) == 8,"same archive checkpoints")
        origin = entries[0][0]
        for cycles,path in entries:
            profiles.append(read(path,False))
            records.append([number,cycles,cycles-origin])
    require(records == archived,"same phase clock index")
    index,catalogue,groups = assemble(plan,records)
    ref = Q(plan["reference_mm"])
    baseline = Q(plan["tilt_report_baseline_mm"])
    phases = {}
    for window,(left,right) in plan["shape_windows_mm"].items():
        curves = [crop(p,Q(left),Q(right)) for p in profiles]
        data = {}
        for name,(i,j) in index.items():
            P,R = curves[i],curves[j]
            shared_knots = sorted(set(P.positions)|set(R.positions))
            data[name] = [(x-ref,R.at(x)-P.at(x)) for x in shared_knots]
        lines = {name:width_lines(d,name) for name,d in data.items()}
        single = {name:fit(data,lines,[name],baseline) for name in data}
        grouped = {name:fit(data,lines,keys,baseline) for name,keys in groups.items()}
        phases[window] = {"knots_by_pair":{name:len(d) for name,d in data.items()},"individual":single,"shared":grouped}
    bridge = old_shape["scenarios"]["nominal"]["affine_distance_all_map_pairs_mm"]
    return marker|{"frames":records,"pairs":catalogue,"windows":phases,"calibrated_grid_reference_mm":bridge}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs,method = bind()
    if args.action == "seal":
        require(not RESULT.parent.exists(),"fresh GFRP affine history study")
        claim(FREEZE,method)
        print(digest(FREEZE))
        return
    require(load(FREEZE) == method and digest(FREEZE) == args.freeze_sha256,"pinned GFRP affine history method")
    marker = {"study":method["study"],"freeze_sha256":args.freeze_sha256}
    first = RESULT.with_name("first-attempt.json")
    if args.action == "capture":
        RESULT.parent.mkdir()
        claim(first,marker)
        claim(RESULT,build(*inputs,marker))
        print(digest(RESULT))
        return
    require(load(first) == marker and digest(RESULT) == args.study_sha256,"pinned GFRP affine history outcome")
    if args.action == "replay":
        require(encoded(build(*inputs,marker)) == RESULT.read_bytes(),"byte-identical GFRP affine history replay")
        print(digest(RESULT))
    else:
        from audit_history import audit
        sys.stdout.buffer.write(encoded(audit(BENCHMARK,*inputs,load(RESULT),marker)|{"study_sha256":digest(RESULT)}))


if __name__ == "__main__":
    main()
