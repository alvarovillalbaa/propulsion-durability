"""Unit-cluster uncertainty and complete horizon/regime accounting."""

import argparse
import csv
from collections import Counter, defaultdict
import io
import random
from statistics import mean
from study import ROOT, ARMS, read, write, encoded, check_freeze


def bootstrap(values, draws=2000):
    if not values: return None
    rng = random.Random(50501)
    samples = sorted(mean(rng.choices(values, k=len(values))) for _ in range(draws))
    return [samples[int(draws*.025)], samples[int(draws*.975)]]


def summary(rows):
    ok = [r for r in rows if r["status"] == "predicted"]
    scored = [r for r in ok if r["truth_rul_s"] is not None]
    by_unit = defaultdict(list)
    for r in scored: by_unit[r["unit_id"]].append(r["covered"])
    simultaneous = [float(all(x)) for x in by_unit.values()]
    warnings = [r for r in ok if r["deterioration_within_horizon"] is not None]
    n = len(simultaneous); hits = sum(simultaneous)
    # Wilson interval over independent unit successes; bootstrap alone degenerates at all/zero coverage.
    if n:
        center = (hits/n + 1.96**2/(2*n))/(1+1.96**2/n)
        half = 1.96*((hits/n*(1-hits/n)/n+1.96**2/(4*n*n))**.5)/(1+1.96**2/n)
        coverage_ci = [max(0.,center-half),min(1.,center+half)]
    else: coverage_ci = None
    return {"scheduled": len(rows), "attempted": len(rows), "predicted": len(ok), "abstained": len(rows)-len(ok),
        "failed": sum(r["status"] == "error" for r in rows), "reasons": dict(Counter(r["reason"] for r in rows if r["reason"])),
        "uncensored_scored": len(scored), "censored": sum(r["event"]["censoring"]=="right" for r in rows),
        "unknown_labels": sum(r["event"]["censoring"]=="unknown" for r in rows),
        "MAE_s": mean(r["absolute_error_s"] for r in scored) if scored else None,
        "mean_interval_width_s": mean(r["interval_width_s"] for r in ok) if ok else None,
        "simultaneous_coverage": hits/n if n else None, "coverage_unit_count": n, "coverage_Wilson95": coverage_ci,
        "calibration_claim": "not established" if not n or coverage_ci[0]<0.9 else "target supported in this toy regime",
        "warning_eligible": len(warnings),
        "false_alarms": sum(r["warning"] and not r["deterioration_within_horizon"] for r in warnings),
        "missed_events": sum(not r["warning"] and r["deterioration_within_horizon"] for r in warnings),
        "interval_false_alarms": sum(r["interval_warning"] and not r["deterioration_within_horizon"] for r in warnings),
        "interval_missed_events": sum(not r["interval_warning"] and r["deterioration_within_horizon"] for r in warnings),
        "warning_lead_time_s": [r["truth_rul_s"] for r in warnings if r["warning"] and r["deterioration_within_horizon"]],
        "censor_compatible": sum(r["interval_s"][1]>=r["censor_lower_bound_s"] for r in ok if r["censor_lower_bound_s"] is not None)}


def build(stage):
    check_freeze(stage); s = read(f"results/{stage}/study.json.gz")
    groups = defaultdict(list); per_unit = defaultdict(list)
    for r in s["forecasts"]:
        groups[(r["arm"],r["regime"],r["horizon"],r["fault"])].append(r)
        per_unit[(r["unit_id"],r["arm"],r["fault"])].append(r)
    metrics = [{"arm":k[0],"regime":k[1],"horizon":k[2],"fault":k[3],**summary(v)} for k,v in sorted(groups.items())]
    primary = {}
    for r in s["forecasts"]:
        if r["fault"]=="none" and r["cutoff_s"]==600 and r["regime"]=="transfer" and r.get("absolute_error_s") is not None:
            primary.setdefault(r["unit_id"],{})[r["arm"]]=r["absolute_error_s"]
    diffs = [v["hybrid"]-v["sequence"] for v in primary.values()]
    ci = bootstrap(diffs)
    policy_groups=defaultdict(list)
    for r in s["policies"]: policy_groups[(r["policy"],r["law"],r["rate_scale"],r["regime"])].append(r)
    tradeoffs=[]
    for k,rows in sorted(policy_groups.items()):
        tradeoffs.append({"policy":k[0],"law":k[1],"rate_scale":k[2],"regime":k[3],"units":len(rows),
            **{field:mean(r[field] for r in rows) for field in ("completed_fraction","mission_complete","heat_exceedance_steps","degradation_proxy_change","unmet_J","interventions")}})
    paired=defaultdict(dict)
    for r in s["policies"]:
        if r["law"]=="linear" and r["rate_scale"]==1: paired[r["unit_id"]][r["policy"]]=r
    comparisons=[]
    for a,b in (("interval","point"),("interval","static")):
        comparisons.append({"contrast":a+" minus "+b,"units":len(paired),
            **{field:{"difference":mean(v[a][field]-v[b][field] for v in paired.values()),
                     "cluster95":bootstrap([v[a][field]-v[b][field] for v in paired.values()])}
               for field in ("completed_fraction","degradation_proxy_change","heat_exceedance_steps")}})
    return {"study":f"ae05-{stage}-v1", "primary": {"endpoint":"early transfer MAE hybrid minus sequence, seconds",
        "paired_units":len(diffs),"difference_s":mean(diffs) if diffs else None,"unit_bootstrap95_s":ci,
        "meaningful_improvement_s":300,"H1_supported": bool(ci and ci[1]<-300)},
        "scheduled_forecasts":len(s["forecasts"]),"scheduled_policies":len(s["policies"]),
        "metrics":metrics,"per_unit":[{"unit_id":k[0],"arm":k[1],"fault":k[2],**summary(v)} for k,v in sorted(per_unit.items())],
        "policy_tradeoffs":tradeoffs,"policy_comparisons":comparisons,"failed_fits":s["failed_fits"],
        "inference":"synthetic units; one primary contrast, others descriptive; no physical life or operational calibration claim"}


def outputs(stage):
    a=build(stage)
    stream=io.StringIO(); fields=["arm","regime","horizon","fault","scheduled","predicted","abstained","uncensored_scored","MAE_s","simultaneous_coverage","mean_interval_width_s","false_alarms","missed_events"]
    writer=csv.DictWriter(stream,fieldnames=fields,extrasaction="ignore");writer.writeheader();writer.writerows(a["metrics"])
    plotted=[m for m in a["metrics"] if m["fault"]=="none" and m["horizon"]=="early"]
    bars=[]
    for i,m in enumerate(plotted):
        width=min(580,(m["MAE_s"] or 0)/20)
        bars.append(f'<text x="5" y="{30+i*25}">{m["arm"]}/{m["regime"]}</text><rect x="190" y="{17+i*25}" width="{width:.3f}" height="15" fill="#225588"/>')
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="820" height="440"><title>AE05 {stage} v1 early MAE; bar scale 20 seconds per pixel; data analysis.json</title>'+''.join(bars)+'</svg>\n'
    return {f"reports/{stage}/analysis.json":encoded(a),f"reports/{stage}/metrics.csv":stream.getvalue().encode(),f"reports/{stage}/error.svg":svg.encode()}


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("stage",choices=["pilot","main"]);p.add_argument("--check",action="store_true");args=p.parse_args()
    for path,data in outputs(args.stage).items():
        target=ROOT/path
        if args.check:
            if target.read_bytes()!=data: raise ValueError("analysis differs: "+path)
        else: target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
    print("analysis",args.stage,"reproduced")
