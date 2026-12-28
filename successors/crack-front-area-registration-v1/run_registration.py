"""Freeze and reproduce paired optical area-change intervals."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
from itertools import pairwise
import json
from pathlib import Path
import sys

from paired_area import compare

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
AREA = HERE.with_name("crack-front-area-v1")
PEAK = HERE.with_name("crack-front-registration-v1")
FILES = ("README.md","protocol.json","paired_area.py","run_registration.py","audit_registration.py","tests/test_registration.py")


def need(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encode(r):
    return (json.dumps(r,default=str,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()


def bind(plan):
    area = OWNER/"docs/results/2026/11-26/crack-front-area-verification.json"
    peak = OWNER/"docs/results/2026/11-25/crack-front-registration-verification.json"
    need(digest(area)==plan["area_receipt_sha256"] and digest(peak)==plan["peak_registration_receipt_sha256"],
         "pinned area and peak-registration receipts")
    prior_a, prior_p = read(area),read(peak)
    need(prior_a["source"]["doi"]==prior_p["source"]["doi"]==plan["dataset_doi"],"same primary archive")
    for report,field in ((prior_a,"files_sha256"),(prior_p,"artifacts_sha256")):
        for name,pin in report[field].items():
            need(digest(OWNER/name)==pin,f"unchanged archive lineage {name}")
    for directory in (AREA,PEAK):
        for name,pin in read(directory/"freeze.json")["files_sha256"].items():
            need(digest(directory/name)==pin,f"unchanged method {name}")
    design = read(PEAK/"protocol.json")
    need(all(plan[a]==design[b] for a,b in (("span_mm","transverse_span_mm"),("pointwise_error_mm","absolute_probe_error_mm"),
         ("shift_mm","offset_mm"),("edge_to_edge_tilt_mm","edge_to_edge_tilt_mm"),("local_error_mm","local_error_mm"))),
         "retained absolute and affine error levels")
    sys.path.insert(0,str(AREA))
    try:
        import run as source
        archive = source.bind(read(AREA/"protocol.json"))
    finally:
        sys.path.pop(0)
    return source,archive,read(AREA/"results/study.json")


def frame_rows(frames, records, sites):
    from area import required_diameter

    rows = []
    for r in records:
        key = tuple(r["target"])
        shape,area = frames[key]
        readings = tuple(shape.at(x) for x in sites)
        need(area==Q(r["area_mm2"]) and readings==tuple(map(Q,r["readings_mm"])),
             "pinned reconstructed readings and areas")
        rows.append((key,shape,area,readings))
    return rows


def score_pair(before,after,sites,width,fit,limits,absolute):
    from area import area_interval, cone_integral, required_diameter

    start,end = before[0],after[0]
    need(start[0]==end[0] and start[1]<end[1],"same-specimen temporal order")
    truth = after[2]-before[2]
    members = [required_diameter(row[1],*fit[:2])<=fit[2] for row in (before,after)]
    first,last = before[3],after[3]
    initial,final = (area_interval(sites,r,width,*fit,absolute) for r in (first,last))
    independent = None if initial is None or final is None else {"bounds_mm2":(final[0]-initial[1],final[1]-initial[0])}
    domains, coupled = compare(sites,width,fit,first,last,limits,cone_integral)
    arms = {"pointwise":independent,**coupled}
    included = {name:card is not None and card["bounds_mm2"][0]<=truth<=card["bounds_mm2"][1]
                for name,card in arms.items()}
    need(not all(members) or all(included.values()),"conditional coverage for both archive fronts inside the tube")
    for outer,inner in (("pointwise","affine_free"),("affine_free","shared_shift"),
                        ("affine_free","bounded_drift"),("bounded_drift","shared_shift_and_tilt"),
                        ("shared_shift","shared_shift_and_tilt")):
        big,small = arms[outer],arms[inner]
        if small is not None:
            need(big is not None and big["bounds_mm2"][0]<=small["bounds_mm2"][0]<=small["bounds_mm2"][1]
                 <=big["bounds_mm2"][1],"nested feasible registration classes")
    return {"earlier":start,"later":end,"true_change_mm2":truth,"front_members":members,
            "tilt_domains_mm":domains,"arms":arms,"included":included}


def summarize(rows,labels):
    output = {}
    for arm in labels:
        active = [x["arms"][arm]["bounds_mm2"] for x in rows if x["arms"][arm] is not None]
        output[arm] = {"bounded":len(active),"contradictory":len(rows)-len(active),
                       "included":sum(x["included"][arm] for x in rows),"positive_lower":sum(lo>0 for lo,_ in active),
                       "mean_width_mm2":sum(hi-lo for lo,hi in active)/len(active) if active else None}
    return output


def analyze(plan, bound, pin):
    parent,(source,bench,_),previous = bound
    width = Q(plan["span_mm"])
    absolute,shift,tilt,local = (Q(plan[k]) for k in ("pointwise_error_mm","shift_mm","edge_to_edge_tilt_mm","local_error_mm"))
    need(absolute==shift+tilt/2+local,"same pointwise error envelope")
    limits = (shift,tilt,local,Q(plan["bounded_drift"]["shift_change_mm"]),Q(plan["bounded_drift"]["tilt_change_mm"]))
    frames,n = parent.read_archive(source,bench,width)
    report = {}
    for fold,old in previous["folds"].items():
        card = old["designs"]["area_fit_center_sites"]
        sites = tuple(map(Q,card["sites_mm"]))
        fit = tuple(map(Q,card["fit_rise_fall_diameter"]))
        records = card["by_axial_error"][plan["pointwise_error_mm"]]["cases"]
        rows = frame_rows(frames,records,sites)
        adjacent = [score_pair(a,b,sites,width,fit,limits,absolute) for a,b in pairwise(rows)]
        whole = score_pair(rows[0],rows[-1],sites,width,fit,limits,absolute)
        report[fold] = {"adjacent":adjacent,"summary":summarize(adjacent,plan["arms"]),"first_to_last":whole}
    high = report["40_to_50_Nm"]["adjacent"]
    key = "affine_free"
    arms = ("bounded_drift","shared_shift_and_tilt")
    criterion = {}
    for name in arms:
        widths = []
        for r in high:
            base, bounded = (r["arms"][label] for label in (key,name))
            widths.append(base is not None and bounded is not None and
                          bounded["bounds_mm2"][1]-bounded["bounds_mm2"][0] <
                          base["bounds_mm2"][1]-base["bounds_mm2"][0])
        criterion[name] = sum(widths)
    need(sorted(len(r["adjacent"]) for r in report.values())==[3,3,7],"same specimens and adjacent roles")
    return {"version":plan["version"],"freeze_sha256":pin,"source_rows":n,"folds":report,
            "primary":{"strictly_narrower_adjacent_pairs":criterion,
                       "criterion_met":all(criterion[name]==7 and all(r["included"][name] for r in high) for name in arms)}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze","capture","replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = read(HERE/"protocol.json")
    bound = bind(plan)
    freeze = HERE/"freeze.json"
    manifest = {"study":plan["version"],"before_first_paired_area_scores":True,
                "files_sha256":{name:digest(HERE/name) for name in FILES}}

    def keep(path,data):
        content = encode(data)
        if args.action=="replay":
            need(path.read_bytes()==content,f"exact replay {path.name}")
        else:
            with path.open("xb") as stream:
                stream.write(content)

    if args.action=="freeze":
        keep(freeze,manifest)
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    need(pin==digest(freeze) and read(freeze)==manifest,"external pin and unchanged registration study")
    out = HERE/"results"
    if args.action=="capture":
        out.mkdir()
    keep(out/"first-attempt.json",{"exclusive":True,"freeze_sha256":pin})
    outcome = analyze(plan,bound,pin)
    keep(out/"study.json",outcome)
    print(json.dumps({"status":"PASS","primary":outcome["primary"],"study_sha256":digest(out/"study.json")}))


if __name__=="__main__":
    main()
