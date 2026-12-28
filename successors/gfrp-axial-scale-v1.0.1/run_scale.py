"""Exact axial-scale thresholds for the measured GFRP front intervals."""

from fractions import Fraction as Q
import importlib.util
from itertools import pairwise,product
from pathlib import Path
import sys

from scale import OBJECTIVE,bound_from_probe,model_rows,shift_box,triangle_radius

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
SPAN = HERE.with_name("gfrp-spatial-drive-span-v1")
RECEIPT = OWNER/"docs/results/2026/11-28/gfrp-spatial-drive-span-verification.json"
FREEZE = HERE/"freeze.json"
OUT = HERE/"results"
METHOD = ("README.md","protocol.json","scale.py","run_scale.py","audit_scale.py","tests/test_scale.py")

sys.path.insert(0,str(SPAN))
import run_span as previous
from run_span import arguments,claim,digest,encode,need,read


def module(name,path):
    spec = importlib.util.spec_from_file_location(name,path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def kernel():
    base = HERE.with_name("continuous-growth-v1")
    sys.path.insert(0,str(base))
    try:
        model = module("_axial_scale_exact",base/"model.py")
        simplex = module("_axial_scale_tableau",base/"simplex.py")
        linear = module("_axial_scale_basis",HERE.with_name("rate-sharing-v1")/"linear.py")
    finally:
        sys.path.pop(0)
    return model,simplex,linear


def bind():
    plan = read(HERE/"protocol.json")
    failed = HERE.with_name("gfrp-axial-scale-v1")
    failure = read(failed/"results/failure.json")
    need(digest(failed/"freeze.json")==plan["failed_freeze_sha256"]==failure["freeze_sha256"] and
         digest(failed/"results/first-attempt.json")==failure["first_attempt_sha256"] and
         failure["status"]=="FAILED_BEFORE_FIRST_NUMERICAL_OUTCOME" and
         not (failed/"results/study.json").exists(), "preserved first failure and identity")
    earlier = read(failed/"protocol.json")
    need(all(plan[k]==v for k,v in earlier.items() if k!="study"), "identical scientific protocol and budget")
    need(digest(RECEIPT)==plan["parent_receipt_sha256"],"pinned spatial-energy receipt")
    receipt = read(RECEIPT)
    need(receipt["status"]=="PASS" and all(digest(OWNER/path)==pin for path,pin in receipt["files_sha256"].items())
         and all(digest(OWNER/path)==pin for path,pin in plan["kernel_files_sha256"].items()),
         "unchanged source and exact certificate kernel")
    (old,inherited,_,_),parent_freeze = previous.bind()
    bound = receipt["files_sha256"]
    tag = SPAN.relative_to(OWNER).as_posix()
    prior = previous.recorded(previous.admit(parent_freeze,bound[f"{tag}/freeze.json"]),
                              bound[f"{tag}/results/study.json"])
    need(Q(old["reading_allowance_per_frame_mm"])==Q(plan["reading_allowance_mm"]), "same authored reading allowance")
    lo,hi = map(Q,prior["coupon_support"]["rate_interval_mm_per_cycle"])
    freeze = {"study":plan["study"],"parent_receipt_sha256":plan["parent_receipt_sha256"],
              "kernel_files_sha256":plan["kernel_files_sha256"],
              "failed_receipt_sha256":digest(failed/"results/failure.json"),
              "files_sha256":{p:digest(HERE/p) for p in METHOD}}
    return (plan,inherited,prior,hi-lo),freeze


def source_frames(inherited,specimen,cycles):
    parent,profiles,*_ = inherited
    allowed = dict(zip(parent["checkpoints"][specimen],profiles[specimen],strict=True))
    return tuple(allowed[n] for n in cycles)


def probe_id(specimen,cycles,shifts,common):
    return "|".join((specimen,"/".join(map(str,cycles)),"/".join(map(str,shifts)),
                     "common" if common else "independent"))


def solve_probes(inputs, archived):
    plan,inherited,_,width = inputs
    _,_,strip,_,_ = inherited
    error = Q(plan["reading_allowance_mm"])
    model,simplex,linear = kernel()
    records = {}

    def solve(specimen,cycles,shifts,common=False):
        key = probe_id(specimen,cycles,shifts,common)
        if key in records:
            return key,records[key]
        frames = source_frames(inherited,specimen,cycles)
        names,rows = model_rows(frames,cycles,shifts,strip,width,error,common)
        if archived is not None:
            old = archived[key]
            attempts = old["basis_attempts"]
            need([r["settings"] for r in attempts]==plan["basis_attempts"][:len(attempts)] and
                 all(r["status"]=="REFUSED" for r in attempts[:-1]) and attempts[-1]["status"]=="PASS",
                 "pinned exact basis provenance")
            choice = attempts[-1]["basis"]
            point,dual = linear.reconstruct(model,names,rows,OBJECTIVE,choice)
        else:
            attempts = []
            for settings in plan["basis_attempts"]:
                choice = None
                try:
                    choice = linear.propose(simplex,rows,names,OBJECTIVE,*settings,plan["maximum_pivots"])
                    point,dual = linear.reconstruct(model,names,rows,OBJECTIVE,choice)
                except (AssertionError,ArithmeticError,ValueError) as failure:
                    attempts.append({"settings":settings,"status":"REFUSED","basis":choice,"detail":str(failure)})
                else:
                    attempts.append({"settings":settings,"status":"PASS","basis":choice})
                    break
            need(attempts[-1]["status"]=="PASS",f"no exact calibration basis for {key}")
        item = {"point":point,"dual":[[r["row_id"],r["weight"]] for r in dual],
                "basis_attempts":attempts,"constraint_count":len(rows)}
        records[key] = item
        return key,item

    return solve,records


def inherited_lower(prior,threshold):
    return min(triangle_radius(tuple(map(Q,row["early_contrast_mm"])),tuple(map(Q,row["late_contrast_mm"])),threshold)
               for row in prior["with_independent_shifts"]["cover"])


def shifted(inputs,solve,old,nominal):
    plan,inherited,_,width = inputs
    _,_,strip,radius,_ = inherited
    name,cycles = old["specimen"],old["cycles"]
    frames = source_frames(inherited,name,cycles)
    cap = (cycles[1]-cycles[0])*width+4*Q(plan["reading_allowance_mm"])
    seed = inherited_lower(old,cap)
    best = nominal[1]["point"]["r"],nominal[0]
    for corner in product((-radius,radius),repeat=2):
        key,point = solve(name,cycles,corner)
        best = min(best,(point["point"]["r"],key))
    leaves = {}

    def visit(path):
        nonlocal best
        box = shift_box(radius,path)
        center = tuple((a+b)/2 for a,b in box)
        key,proof = solve(name,cycles,center)
        r = proof["point"]["r"]
        best = min(best,(r,key))
        lower,values = bound_from_probe(frames,strip,box,proof,best[0])
        leaves[path] = {"center_probe":key,"radius_for_support":best[0],
                        "scale_column_minima":values,"lower":lower}

    visit("")
    tolerance = Q(plan["target_pair_bracket_width"])
    for _ in range(plan["maximum_rectangle_splits"]):
        address = min(leaves,key=lambda k:(leaves[k]["lower"],k))
        if best[0]-max(seed,leaves[address]["lower"])<=tolerance:
            break
        del leaves[address]
        for branch in "01":
            visit(address+branch)
    floor = max(seed,min(item["lower"] for item in leaves.values()))
    need(0<=floor<=best[0] and seed>0,"positive inherited exclusion and attainable shift bracket")
    return {"lower_radius":floor,"upper_radius":best[0],"upper_probe":best[1],"inherited_lower_radius":seed,
            "tolerance_met":best[0]-floor<=tolerance,"leaves":leaves}


def compute(inputs,marker,archived=None):
    plan,inherited,old,width = inputs
    solve,records = solve_probes(inputs,archived)
    intervals = []
    for row in old["intervals"]:
        name,cycles = row["specimen"],row["cycles"]
        common_width = (cycles[1]-cycles[0])*width+4*Q(plan["reading_allowance_mm"])
        nominal_width = Q(row["nominal_affine_width_mm"])
        nominal = solve(name,cycles,(Q(0),Q(0)))
        item = {"specimen":name,"cycles":cycles,"nominal_probe":nominal[0],"nominal_independent_radius":nominal[1]["point"]["r"],
                "nominal_common_radius":max(Q(0),1-common_width/nominal_width) if nominal_width else Q(0)}
        if "with_independent_shifts" in row:
            item["independent_shift"] = shifted(inputs,solve,row,nominal)
        intervals.append(item)
    target = inherited[0]["target"]
    sequence = inherited[0]["checkpoints"][target]
    outputs = {}
    for name,common in (("independent",False),("common",True)):
        key,proof = solve(target,sequence,[Q(0)]*len(sequence),common)
        outputs[name] = {"probe":key,"minimum_radius":proof["point"]["r"]}
    lower = max(r["independent_shift"]["lower_radius"] for r in intervals if "independent_shift" in r)
    need(lower<=outputs["independent"]["minimum_radius"]<=outputs["common"]["minimum_radius"],
         "nested simultaneous calibration models")
    joint = {"specimen":target,"cycles":sequence,"nominal":outputs,
             "with_independent_shifts":{"lower_radius":lower,"upper_radius":outputs["independent"]["minimum_radius"]}}
    if archived is not None:
        need(set(archived)==set(records),"complete archived probe transcript")
    return {"status":"PASS",**marker,"intervals":intervals,"joint":joint,"probes":records}


def admission(freeze,pin):
    need(digest(FREEZE)==pin and read(FREEZE)==freeze,"externally pinned axial-scale method")
    return {"study":freeze["study"],"freeze_sha256":pin,"exclusive_first_capture":True}


def saved_result(marker,pin):
    output = OUT/"study.json"
    need(digest(output)==pin and read(OUT/"first-attempt.json")==marker,"externally pinned axial-scale capture")
    return read(output)


def main():
    args = arguments(True)
    inputs,freeze = bind()
    if args.action=="seal":
        need(not OUT.exists(),"fresh axial scale version")
        claim(FREEZE,freeze)
        print(digest(FREEZE))
        return
    marker = admission(freeze,args.freeze_sha256)
    if args.action=="capture":
        OUT.mkdir()
        claim(OUT/"first-attempt.json",marker)
        claim(OUT/"study.json",compute(inputs,marker))
    else:
        recorded = saved_result(marker,args.study_sha256)
        need(encode(recorded)==encode(compute(inputs,marker,recorded["probes"])),
             "byte-identical exact axial-scale replay")
    print(digest(OUT/"study.json"))


if __name__=="__main__":
    main()
