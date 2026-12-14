"""Freeze and replay the single-fault projected-area experiment."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
import importlib.util
from itertools import product
import json
from pathlib import Path
import sys

from geometry import certify_six, grid_search, worst_omission
from witness import construct

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
AREA = HERE.with_name("crack-front-area-v1")
FAULT_KERNEL = HERE.with_name("crack-front-corrupt-v1") / "faults.py"
RECEIPT = OWNER / "docs/results/2026/11-26/crack-front-area-verification.json"
FROZEN = ("README.md", "protocol.json", "geometry.py", "witness.py", "study.py", "audit.py", "tests/test_fault_area.py")


def require(condition, label):
    if not condition:
        raise ValueError(label)


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encoded(data):
    return (json.dumps(data, default=str, sort_keys=True, separators=(",", ":"), allow_nan=False)+"\n").encode()


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    out = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(out)
    return out


def bind(plan):
    require(digest(RECEIPT) == plan["area_receipt_sha256"], "pinned projected-area receipt")
    require(digest(FAULT_KERNEL) == plan["fault_kernel_sha256"], "pinned single-report kernel")
    receipt = load(RECEIPT)
    require(receipt["source"]["doi"] == plan["dataset_doi"], "same published GFRP archive")
    for name, pin in receipt["files_sha256"].items():
        require(digest(OWNER / name) == pin, f"unchanged area artifact {name}")
    for name, pin in load(AREA / "freeze.json")["files_sha256"].items():
        require(digest(AREA / name) == pin, f"unchanged area method {name}")
    sys.path.insert(0,str(AREA))
    try:
        parent = module("original_area_study", AREA / "run.py")
    finally:
        sys.path.pop(0)
    source, benchmark, prior = parent.bind(load(AREA / "protocol.json"))
    return parent, source, benchmark, prior, load(AREA / "results/study.json"), module("previous_fault_kernel", FAULT_KERNEL)


def get_layouts(plan):
    width = plan["span_mm"]
    spacing = plan["minimum_spacing_mm"]
    from area import centers

    chosen = {"one_known_loss_grid_5": grid_search(width, spacing, 5, 1),
              "one_unknown_fault_grid_7": grid_search(width, spacing, 7, 2),
              "equal_bin_centers_7": {"sites_mm": centers(Q(width), 7), "considered_layouts": None}}
    target = Q(width**2,6)
    six = width**2 * certify_six(plan["six_site_certificate"])
    claims = {"target_gap_cost_mm2": target, "six_site_lower_bound_mm2": six, "minimum_known_loss_count": 5,
              "minimum_unknown_fault_count": 7, "equal_bin_eight_unknown_gap_cost_mm2": worst_omission(centers(Q(width),8),width,2)[0]}
    for label, layout in chosen.items():
        coords = layout["sites_mm"]
        for losses in (1,2):
            worst, witness = worst_omission(coords, width, losses)
            layout[f"{losses}_omission"] = {"gap_cost_mm2": worst,"worst_omission":witness}
        grid_result = layout.pop("worst_gap_cost_mm2",None)
        if grid_result is not None:
            count = 1 if label=="one_known_loss_grid_5" else 2
            require(grid_result==layout[f"{count}_omission"]["gap_cost_mm2"], "same exact grid winner when rescored")
    require(chosen["one_known_loss_grid_5"]["1_omission"]["gap_cost_mm2"] <= target < six and
            chosen["one_unknown_fault_grid_7"]["2_omission"]["gap_cost_mm2"] <= target < chosen["equal_bin_centers_7"]["2_omission"]["gap_cost_mm2"] and
            claims["equal_bin_eight_unknown_gap_cost_mm2"]<=target, "certified minimum counts and equal-bin failure")
    return chosen, claims


def scenarios(values, error):
    for pattern in ("zero","alternating"):
        reports = [v if pattern=="zero" else v + (-1 if j%2 else 1)*error for j,v in enumerate(values)]
        yield pattern,None,0,reports
        for i, delta in product(range(len(reports)), (-10,-1,1,10)):
            altered = reports.copy()
            altered[i] += delta
            yield pattern,i,delta,altered


def contains(band, point):
    return band is not None and band[0] <= point <= band[1]


def describe(cases, truth):
    bounded = [case for case in cases if case["union_mm2"]]
    return {"cases": len(cases), "unknown_bounded": len(bounded),
            "unknown_covered": sum(any(contains(v,truth) for v in case["union_mm2"]) for case in bounded),
            "unknown_disconnected": sum(len(case["union_mm2"])>1 for case in bounded),
            "all_reports_covered": sum(contains(case["all_reports_mm2"],truth) for case in cases),
            "known_position_covered": sum(contains(case["known_position_mm2"],truth) for case in cases),
            "maximum_unknown_width_mm2": max((case["union_mm2"][-1][1]-case["union_mm2"][0][0] for case in bounded),default=None)}


def evaluate(coords, truth, values, width, fit, kernel, scorer, sharp):
    cards = []
    for pattern, bad, change, readings in scenarios(values, fit[-1]):
        possibilities = kernel.explanations(readings,list(coords),width,fit,
                                            lambda vals, sites, w, *args: scorer(sites, vals, w, *args))
        union = kernel.merge(possibilities.values())
        nominal = scorer(coords,readings,width,*fit)
        require(not union or union[-1][1]-union[0][0] <= sharp, "area hull stays inside sharp bound")
        cards.append({"pattern":pattern,"bad_index":bad,"offset_mm":change,"possible_omissions":list(possibilities),"union_mm2":union,
                      "all_reports_mm2":nominal,"known_position_mm2":nominal if bad is None else possibilities.get(bad)})
    return {"digest_sha256":sha256(encoded(cards)).hexdigest(),
            "controls":describe([x for x in cards if x["bad_index"] is None],truth),
            "injection":describe([x for x in cards if x["bad_index"] is not None],truth)}


def analyze(plan, inputs, pin):
    parent, source, bench, prior, area_result, kernel = inputs
    from area import area_interval

    width = Q(plan["span_mm"])
    error = Q(plan["axial_error_mm"])
    frames, source_rows = parent.read_archive(source,bench,width)
    layouts, geometry = get_layouts(plan)
    scores = {}
    for name, old in area_result["folds"].items():
        original = old["designs"]["area_fit_center_sites"]
        fit = (*map(Q,original["fit_rise_fall_diameter"]),error)
        p,m,d,e = fit
        slope = (p+m)/2
        require(slope>0, "positive slope for minimum count comparison")
        intact = Q(original["by_axial_error"]["1/4"]["sharp_width_mm2"])
        designs = {}
        for label, layout in layouts.items():
            coords = layout["sites_mm"]
            cost = layout["2_omission"]["gap_cost_mm2"]
            sharp = 2*(d+e)*width + slope*cost
            sharp_known = 2*(d+e)*width + slope*layout["1_omission"]["gap_cost_mm2"]
            example = construct(coords,width,fit,layout["2_omission"]["worst_omission"])
            reports = example["reports_mm"]
            union = kernel.merge(kernel.explanations(reports,list(coords),width,fit,
                                                       lambda vals, sites, w, *args: area_interval(sites,vals,w,*args)).values())
            require(union[-1][1]-union[0][0] == sharp, "same shared reports yield sharp area closure")
            entries = []
            for target in sorted(prior["folds"][name]["target_profiles"]):
                front,truth = frames[tuple(target)]
                values = [front.at(x) for x in coords]
                entries.append({"target":target, **evaluate(coords,truth,values,width,fit,kernel,area_interval,sharp)})
            totals = {k:sum(r["injection"][k] for r in entries) for k in ("cases","unknown_covered","all_reports_covered","known_position_covered","unknown_disconnected")}
            designs[label] = {"known_loss_sharp_width_mm2":sharp_known,"unknown_fault_sharp_width_mm2":sharp,
                              "witness":example,"profiles":entries,"injected_totals":totals}
        scores[name] = {"intact_sharp_width_mm2":intact,"fits":fit,"designs":designs}
    primary = scores["40_to_50_Nm"]
    selected = primary["designs"]["one_unknown_fault_grid_7"]
    criterion = (selected["unknown_fault_sharp_width_mm2"] <= primary["intact_sharp_width_mm2"] and
                 selected["injected_totals"]["cases"] == selected["injected_totals"]["unknown_covered"] == 448)
    return {"study":plan["version"],"freeze_sha256":pin,"source_rows":source_rows,"layouts":layouts,
            "geometry":geometry,"folds":scores,"primary_criterion_met":criterion}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("freeze","capture","replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = load(HERE / "protocol.json")
    inputs = bind(plan)
    freeze = HERE / "freeze.json"
    proof = {"study":plan["version"],"before_first_area_fault_scores":True,
             "files_sha256":{f:digest(HERE/f) for f in FROZEN}}

    def keep(p,value):
        b = encoded(value)
        if args.operation=="replay":
            require(p.read_bytes()==b,f"unchanged replay {p.name}")
        else:
            with p.open("xb") as writer:
                writer.write(b)

    if args.operation=="freeze":
        keep(freeze,proof)
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(digest(freeze)==pin and load(freeze)==proof,"external pin and unchanged fault protocol")
    out = HERE / "results"
    if args.operation=="capture":
        out.mkdir()
    keep(out / "first-attempt.json",{"exclusive":True,"freeze_sha256":pin})
    value = analyze(plan,inputs,pin)
    keep(out / "study.json",value)
    print(json.dumps({"status":"PASS","primary_criterion_met":value["primary_criterion_met"],"study_sha256":digest(out / "study.json")}))


if __name__ == "__main__":
    main()
