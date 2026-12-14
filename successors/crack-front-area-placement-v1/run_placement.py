"""Freeze and replay paired area bounds under transverse probe displacement."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
from itertools import pairwise
import json
from pathlib import Path
import sys

from placement_area import bounds, coefficients, score_group

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("crack-front-area-registration-v1")
AREA = HERE.with_name("crack-front-area-v1")
RECEIPT = OWNER/"docs/results/2026/11-26/crack-front-area-registration-verification.json"
FILES = ("README.md","protocol.json","run_placement.py","placement_area.py","audit_placement.py","tests/test_placement.py")


def need(condition, message):
    if not condition:
        raise ValueError(message)


def encode(value):
    return (json.dumps(value,default=str,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def bind(plan):
    need(digest(RECEIPT)==plan["paired_area_receipt_sha256"],"pinned paired area receipt")
    receipt = read(RECEIPT)
    need(receipt["status"]=="PASS" and receipt["source"]["dataset_doi"]==plan["dataset_doi"],"same archive")
    for name,pin in receipt["files_sha256"].items():
        need(digest(OWNER/name)==pin,f"unchanged paired result {name}")
    for name,pin in read(PARENT/"freeze.json")["files_sha256"].items():
        need(digest(PARENT/name)==pin,f"unchanged paired area method {name}")
    parent_plan = read(PARENT/"protocol.json")
    need(parent_plan["span_mm"]==plan["span_mm"] and
         parent_plan["pointwise_error_mm"]==plan["axial_error_mm"],"inherited span and axial uncertainty")
    sys.path.insert(0,str(PARENT))
    try:
        import run_registration as parent
        archive = parent.bind(parent_plan)
    finally:
        sys.path.pop(0)
    return archive,read(PARENT/"results/study.json")


def project(sites,width,fit,eps,first,last,vertices):
    from area import area_interval

    old,new = (coefficients(sites,y,width,fit,eps,area_interval) for y in (first,last))
    return {tag:bounds(old,new,points) for tag,points in vertices.items()}


def summary(rows,truth,arms):
    result = {}
    for tag in arms:
        active = [r for r in rows if tag in r["intervals_mm2"]]
        valid = [r for r in active if r["intervals_mm2"][tag] is not None]
        failures = [r for r in valid if not r["intervals_mm2"][tag][0]<=truth<=r["intervals_mm2"][tag][1]]
        widths = [hi-lo for lo,hi in (r["intervals_mm2"][tag] for r in valid)]
        reductions = []
        for row in valid:
            other = row["intervals_mm2"]["independent"]
            if other is not None:
                x,y = row["intervals_mm2"][tag]
                reductions.append((other[1]-other[0])-(y-x))
        ids = lambda group: [[r["pattern"],*r["shift_mm"]] for r in group]
        result[tag] = {"admitted":len(active),"nonadmitted":len(rows)-len(active),"covered":len(valid)-len(failures),
                       "bounded":len(valid),"contradiction_cases":ids(r for r in active if r["intervals_mm2"][tag] is None),
                       "miss_cases":ids(failures),"width_sum_mm2":sum(widths),
                       "positive_lower":sum(r["intervals_mm2"][tag][0]>0 for r in valid),
                       "matched_independent":len(reductions),"reduction_sum_vs_independent_mm2":sum(reductions)}
    return result


def analyze(plan,inputs,pin):
    (parent,(protocol,benchmark,_),area),previous = inputs
    width = Q(plan["span_mm"])
    frames,n = parent.read_archive(protocol,benchmark,width)
    result = {}
    for key,fold in area["folds"].items():
        layout = fold["designs"]["area_fit_center_sites"]
        sites,fit = (tuple(map(Q,layout[k])) for k in ("sites_mm","fit_rise_fall_diameter"))
        ids = [tuple(r["target"]) for r in layout["by_axial_error"][plan["axial_error_mm"]]["cases"]]
        rows = []
        old = previous["folds"][key]
        parents = [*old["adjacent"],old["first_to_last"]]
        for (first,last),row in zip([*pairwise(ids),(ids[0],ids[-1])],parents,strict=True):
            need(list(first)==row["earlier"] and list(last)==row["later"],"same paired archive role")
            truth = frames[last][1]-frames[first][1]
            need(truth==Q(row["true_change_mm2"]),"same projected area change")
            outputs = {}
            for r in plan["radii_mm"]:
                group = score_group((frames[first][0],frames[last][0]),sites,width,fit,r,plan,project)
                outcomes = group["rows"]
                nominal = group["nominal"]["intervals_mm2"]
                counts = summary(outcomes,truth,plan["arms"])
                if Q(r)==0:
                    base = row["arms"]["pointwise"]
                    need(nominal["as_commanded"] == (None if base is None else tuple(map(Q,base["bounds_mm2"]))),
                         "exact zero-displacement parent parity")
                coherent = nominal["shared"]
                exact = nominal["as_commanded"]
                widening = None if coherent is None else (coherent[1]-coherent[0])-(exact[1]-exact[0])
                quadratic_floor = 2*(fit[0]+fit[1])*Q(r)**2
                need(widening is None or widening>=quadratic_floor,"quadratic shared-placement width floor")
                if all(row["front_members"]):
                    need(all(counts[a]["covered"]==counts[a]["admitted"] for a in ("known_positions","independent","bounded_drift","shared")),
                         "compatible source fronts must be covered by every applicable model")
                outputs[r] = {"summary":counts,"nominal_intervals_mm2":nominal,
                              "scenarios":len(outcomes),"all_scenarios_sha256":sha256(encode(outcomes)).hexdigest(),
                              "nominal_shared_widening_mm2":widening,"shared_quadratic_floor_mm2":quadratic_floor}
            rows.append({"earlier":first,"later":last,"true_change_mm2":truth,"front_members":row["front_members"],"radii_mm":outputs})
        result[key] = {"adjacent":rows[:-1],"first_to_last":rows[-1]}
    high = result["40_to_50_Nm"]["adjacent"]
    primary = {}
    for tag in ("shared","bounded_drift"):
        cards = [x["radii_mm"][plan["primary_radius_mm"]]["summary"][tag] for x in high]
        count = sum(r["matched_independent"] for r in cards)
        reduction = Q(sum(r["reduction_sum_vs_independent_mm2"] for r in cards))/count if count else None
        primary[tag] = {"admitted":sum(r["admitted"] for r in cards),"covered":sum(r["covered"] for r in cards),
                        "mean_reduction_vs_independent_mm2":reduction}
    met = all(row["covered"]==row["admitted"] and row["mean_reduction_vs_independent_mm2"]>0 for row in primary.values())
    return {"version":plan["version"],"freeze_sha256":pin,"source_rows":n,"folds":result,
            "primary":{"radius_mm":plan["primary_radius_mm"],"coupled_arms":primary,"criterion_met":met}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze","capture","replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = read(HERE/"protocol.json")
    archive = bind(plan)
    freeze = HERE/"freeze.json"
    manifest = {"version":plan["version"],"before_first_pair_displacement_scores":True,
                "files_sha256":{name:digest(HERE/name) for name in FILES}}

    def keep(path,value):
        data = encode(value)
        if args.action=="replay":
            need(path.read_bytes()==data,f"exact replay {path.name}")
        else:
            with path.open("xb") as stream:
                stream.write(data)

    if args.action=="freeze":
        keep(freeze,manifest)
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    need(pin==digest(freeze) and read(freeze)==manifest,"external pin and unchanged placement study")
    out = HERE/"results"
    if args.action=="capture":
        out.mkdir()
    keep(out/"first-attempt.json",{"exclusive":True,"freeze_sha256":pin})
    result = analyze(plan,archive,pin)
    keep(out/"study.json",result)
    print(json.dumps({"status":"PASS","criterion_met":result["primary"]["criterion_met"],
                      "study_sha256":digest(out/"study.json")}))


if __name__=="__main__":
    main()
