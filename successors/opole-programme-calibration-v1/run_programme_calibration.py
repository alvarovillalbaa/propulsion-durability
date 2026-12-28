"""Fit, widen and evaluate disjoint Opole programme roles."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction as Q
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("opole-separate-mean-weights-v1")
RECEIPT = OWNER/"docs/results/2026/12-03/opole-separate-mean-weights-verification.json"
FREEZE = HERE/"freeze.json"
OUT = HERE/"results"

sys.path.insert(0,str(PARENT))
import run_separate_weights as prior
from run_separate_weights import anchors, claim, digest, encode, fit, lines, need, programme, read, read_tests, rectangles, risks


def bind():
    plan = read(HERE/"protocol.json")
    receipt = read(RECEIPT)
    pin = plan["separate_weight_verification_sha256"]
    need(pin == digest(RECEIPT) and receipt["byte_identical_replay"]
         and receipt["status"] == receipt["independent_audit"]["status"] == "PASS","pinned separate-weight evidence")
    for relative,expected in receipt["files_sha256"].items():
        path = OWNER/relative
        need(path.resolve() == path and path.is_relative_to(OWNER) and digest(path) == expected,"confined verified input")
    (parameters,original,source,_),method = prior.bind()
    before = PARENT/"results/study.json"
    need(digest(before) == receipt["study_sha256"] and digest(prior.FREEZE) == receipt["freeze_sha256"]
         and read(prior.FREEZE) == method,"same fixed prior programme roster")
    names = ("protocol.json","README.md","run_programme_calibration.py","audit_programme_calibration.py")
    freeze = {"study":plan["study"],"separate_weight_verification_sha256":pin,
              "files_sha256":{name:digest(HERE/name) for name in names}}
    return plan,parameters,original,source,read(before),freeze


def calibration_names(names,i):
    return [names[(i+j)%len(names)] for j in (1,2)]


def observations(held,train,vectors,weights):
    lookup = anchors(held,train,vectors,weights)
    return [{"row":i,"event":bool(event),"cycles":n,"anchors":lookup[i]} for i,_,n,event in held]


def inflate_score(row,k):
    (l,_),(u,_) = row["anchors"]
    if not row["event"] or l is None or u is None:
        return None
    metric = row["cycles"]**2
    return max(Q(1),Q(l*l,metric*k),Q(metric,u*u*k))


def status(row,k):
    if k is None:
        return "uncalibrated"
    (l,_),(u,_) = row["anchors"]
    metric = row["cycles"]**2
    if u is not None and metric > u*u*k:
        return "above_upper"
    if not row["event"]:
        return "runout_open" if u is None else "runout_compatible"
    if l is not None and l*l > metric*k:
        return "below_lower"
    return "contained" if l is not None and u is not None else "one_or_no_sides"


def summarize(folds):
    result = {}
    for material,groups in folds.items():
        total = Counter()
        width = []
        for group in groups.values():
            available = group["expansion_squared"] is not None
            total["programmes"] += 1
            total["programmes_with_calibration"] += available
            for row in group["evaluation"]:
                if row["event"]:
                    total["failures"] += 1
                    two = all(anchor[0] is not None for anchor in row["anchors"])
                    total["baseline_two_sided"] += two
                    total["baseline_contained"] += two and row["baseline_status"] == "contained"
                    if two and available:
                        total["paired_two_sided"] += 1
                        total["paired_baseline_contained"] += row["baseline_status"] == "contained"
                        total["paired_calibrated_contained"] += row["calibrated_status"] == "contained"
                        width.append(Q(group["expansion_squared"]))
                else:
                    total["runouts"] += 1
                    total["paired_runouts_with_upper"] += available and row["anchors"][1][0] is not None
                    total["paired_baseline_runout_exclusions"] += available and row["baseline_status"] == "above_upper"
                    total["paired_calibrated_runout_exclusions"] += row["calibrated_status"] == "above_upper"
        result[material] = dict(total)|{"paired_median_width_multiplier":median(width) if width else None,
                                       "paired_max_width_multiplier":max(width) if width else None}
    return result


def evaluate(plan,params,original,source,archived,marker):
    zero = Q(original["axial_zero_band_MPa"])
    reference = Q(plan["reference_weight"])
    need(0 <= reference <= 1,"reference coefficient in domain")
    folds = {}
    for material,rows in read_tests(source,original["sheets"]):
        groups = defaultdict(list)
        for row in rows:
            groups[programme(params,row[1],zero)].append(row)
        names = sorted(groups)
        need(set(names) == archived["folds"][material].keys() and len(names) >= 4,"same complete programme roster")
        vectors = {i:lines(stress,zero) for i,stress,_,_ in rows}
        spans = rectangles(vectors)
        output = folds[material] = {}
        for i,name in enumerate(names):
            calibration = calibration_names(names,i)
            train = [row for key,group in groups.items() if key not in (name,*calibration) for row in group]
            k,weights,box = fit(risks(train,spans),reference)
            ready = {}
            for key in calibration:
                measured = observations(groups[key],train,vectors,weights)
                scored = [row|{"expansion_squared":inflate_score(row,k)} for row in measured]
                ready[key] = {"observations":scored,
                              "maximum_expansion_squared":max((r["expansion_squared"] for r in scored
                                                               if r["expansion_squared"] is not None),default=None)}
            maxima = [ready[key]["maximum_expansion_squared"] for key in calibration]
            dilation = max(maxima) if all(v is not None for v in maxima) else None
            applied = k*dilation if dilation is not None else None
            scored = [row|{"baseline_status":status(row,k),"calibrated_status":status(row,applied)}
                      for row in observations(groups[name],train,vectors,weights)]
            output[name] = {"training_rows":sorted(r[0] for r in train),"calibration_programmes":calibration,
                            "weights":weights,"factor_squared":k,"selected_box":box,"calibration":ready,
                            "expansion_squared":dilation,"evaluation":scored}
        print(f"Checked {material}: {len(names)} withheld programmes",file=sys.stderr,flush=True)
    return marker|{"folds":folds,"summary":summarize(folds)}


def serialize(payload):
    return json.loads(json.dumps(payload,default=str))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs,method = bind()
    if args.action == "seal":
        need(not OUT.exists(),"fresh programme calibration study")
        claim(FREEZE,method)
        print(digest(FREEZE))
        return
    need(read(FREEZE) == method and digest(FREEZE) == args.freeze_sha256,"pinned programme calibration method")
    marker = {"study":method["study"],"freeze_sha256":args.freeze_sha256}
    first,study = OUT/"first-attempt.json",OUT/"study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first,marker)
        claim(study,serialize(evaluate(*inputs,marker)))
        print(digest(study))
        return
    need(read(first) == marker and digest(study) == args.study_sha256,"pinned programme calibration result")
    if args.action == "audit":
        from audit_programme_calibration import audit
        evidence = audit(*inputs,read(study),marker)
        sys.stdout.buffer.write(encode(evidence|{"study_sha256":args.study_sha256}))
    else:
        result = encode(serialize(evaluate(*inputs,marker)))
        need(result == study.read_bytes(),"byte-identical calibrated outcomes")
        print(args.study_sha256)


if __name__ == "__main__":
    main()
