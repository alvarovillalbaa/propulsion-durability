"""Rebuild the roles, minimax proofs and calibrated intervals."""

from collections import Counter, defaultdict
from fractions import Fraction as Q
from itertools import product
from statistics import median

from audit_program_transfer import literal_programme, raw_rows
from audit_separate_weights import allowed_rectangles, dominance_region, literal_point
from run_programme_calibration import need


def decode(value):
    return Q(value) if value is not None else None


def order(a,b):
    return a[0] >= b[0] and a[1] >= b[1]


def check_fit(rows,rels,zero,reference,entry):
    weights = tuple(map(Q,entry["weights"]))
    factor = Q(entry["factor_squared"])
    need(len(weights) == 2 and all(0 <= w <= 1 for w in weights),"weight domain")
    points = {i:literal_point(stress,zero,weights) for i,(stress,_,_) in rows.items()}
    direct = max((obs/shorter for (i,(_,obs,_)),(j,(_,shorter,failed)) in product(rows.items(),repeat=2)
                  if failed and order(points[i],points[j])),default=Q(1))
    need(factor == max(Q(1),direct),"direct optimum attainment")
    contrasts = [(rels[i,j],x/y) for (i,(_,x,_)),(j,(_,y,event)) in product(rows.items(),repeat=2)
                 if event and x > y and (i,j) in rels]
    if factor > 1:
        need(next(allowed_rectangles({box for box,r in contrasts if r >= factor}),None) is None,
             "no strictly better training fit")
    at_reference = max((r for ((a,b),(c,d)),r in contrasts if a <= reference <= b and c <= reference <= d),default=Q(1))
    if at_reference == factor:
        need(weights == (reference,reference) and entry["selected_box"] is None,"fixed reference tie")
    else:
        def rank(rectangle):
            (a,b,_,_),(c,d,_,_) = rectangle
            return -(b-a)*(d-c),-(b-a+d-c),a,c
        selected = min(allowed_rectangles({box for box,r in contrasts if r > factor}),key=rank)
        reported = tuple((Q(a),Q(b),left,right) for a,b,left,right in entry["selected_box"])
        need(selected == reported and weights == tuple(Q(a+b,2) for a,b,_,_ in reported),"independent optimal cell tie")
    return weights,factor


def check_anchors(saved,expected,train,points):
    i = saved["row"]
    _,n,event = expected[i]
    need(Q(saved["cycles"]) == n and saved["event"] == bool(event),"literal specimen endpoint and censoring")
    a = max(((life,j) for j,(_,life,_) in train.items() if order(points[j],points[i])),default=(None,None))
    b = min(((life,j) for j,(_,life,failed) in train.items() if failed and order(points[i],points[j])),default=(None,None))
    need((a,b) == tuple((decode(cycles),row) for cycles,row in saved["anchors"]),"only literal training anchors")
    return n,bool(event),a[0],b[0]


def classify(l,u,n,event,k):
    if k is None:
        return "uncalibrated"
    if u is not None and Q(n*n,u*u) > k:
        return "above_upper"
    if not event:
        return "runout_open" if u is None else "runout_compatible"
    if l is not None and Q(l*l,n*n) > k:
        return "below_lower"
    return "one_or_no_sides" if None in (l,u) else "contained"


def audit(plan,params,original,source,archived,saved,marker):
    need(all(saved[k] == v for k,v in marker.items()),"same pinned calibration result")
    zero = Q(original["axial_zero_band_MPa"])
    reference = Q(plan["reference_weight"])
    records = raw_rows(source)
    counters = Counter()
    verified_summary = {}
    need(records.keys() == saved["folds"].keys(),"same material roster")
    for material,rows in records.items():
        groups = defaultdict(dict)
        for i,row in rows.items():
            groups[literal_programme(row[0],zero,params)][i] = row
        names = sorted(groups)
        need(groups.keys() == saved["folds"][material].keys() == archived["folds"][material].keys(),
             "all literal programmes evaluated once")
        counters["literal_rows"] += len(rows)
        counters["literal_runouts"] += sum(not r[2] for r in rows.values())
        rels = {(i,j):box for i,j in product(rows,repeat=2)
                if (box := dominance_region(rows[i][0],rows[j][0],zero)) is not None}
        summary = Counter()
        widths = []
        for j,name in enumerate(names):
            entry = saved["folds"][material][name]
            calibration = (names[(j+1)%len(names)],names[(j+2)%len(names)])
            need(list(calibration) == entry["calibration_programmes"] and set(calibration) == entry["calibration"].keys(),
                 "predeclared calibration programmes")
            reserved = set(groups[name])|set(groups[calibration[0]])|set(groups[calibration[1]])
            train = {i:r for i,r in rows.items() if i not in reserved}
            need(sorted(train) == entry["training_rows"],"evaluation and calibration disjoint from training")
            weights,k = check_fit(train,rels,zero,reference,entry)
            points = {i:literal_point(r[0],zero,weights) for i,r in rows.items()}
            counters["training_fits"] += 1
            maxima = []
            for other in calibration:
                programme = entry["calibration"][other]
                check = programme["observations"]
                need(len(check) == len(groups[other]) and {r["row"] for r in check} == set(groups[other]),"complete calibration roster")
                required = []
                for row in check:
                    n,event,l,u = check_anchors(row,groups[other],train,points)
                    score = max(Q(1),max(Q(l,n)**2,Q(n,u)**2)/k) if event and None not in (l,u) else None
                    need(decode(row["expansion_squared"]) == score,"exact calibration score")
                    if score is not None:
                        required.append(score)
                high = max(required,default=None)
                need(decode(programme["maximum_expansion_squared"]) == high,"minimum covering programme factor")
                maxima.append(high)
                counters["calibration_rows"] += len(check)
            dilation = max(maxima) if None not in maxima else None
            need(decode(entry["expansion_squared"]) == dilation,"apply only fully supported calibration")
            ev = entry["evaluation"]
            need(len(ev) == len(groups[name]) and {r["row"] for r in ev} == set(groups[name]),"complete held-out programme")
            counters["evaluation_rows"] += len(ev)
            summary["programmes"] += 1
            active = dilation is not None
            summary["programmes_with_calibration"] += active
            for row in ev:
                n,event,l,u = check_anchors(row,groups[name],train,points)
                baseline = classify(l,u,n,event,k)
                calibrated = classify(l,u,n,event,k*dilation if active else None)
                need(row["baseline_status"] == baseline and row["calibrated_status"] == calibrated,"direct withheld interval check")
                if event:
                    summary["failures"] += 1
                    finite = None not in (l,u)
                    summary["baseline_two_sided"] += finite
                    summary["baseline_contained"] += baseline == "contained"
                    if finite and active:
                        summary["paired_two_sided"] += 1
                        summary["paired_baseline_contained"] += baseline == "contained"
                        summary["paired_calibrated_contained"] += calibrated == "contained"
                        widths.append(dilation)
                else:
                    summary["runouts"] += 1
                    summary["paired_runouts_with_upper"] += active and u is not None
                    summary["paired_baseline_runout_exclusions"] += active and baseline == "above_upper"
                    summary["paired_calibrated_runout_exclusions"] += calibrated == "above_upper"
        verified_summary[material] = dict(summary)|{
            "paired_median_width_multiplier":str(median(widths)) if widths else None,
            "paired_max_width_multiplier":str(max(widths)) if widths else None}
    need(verified_summary == saved["summary"],"independent material summary")
    need(counters["literal_rows"] == counters["evaluation_rows"] == 300 and counters["literal_runouts"] == 14
         and counters["training_fits"] == 23 and counters["calibration_rows"] == 600,"complete split accounting")
    return {"status":"PASS","counts":dict(counters)}
