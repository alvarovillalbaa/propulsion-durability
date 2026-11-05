"""Authoritative policy correction; original forecast analysis stays immutable."""

import argparse
from collections import defaultdict
from statistics import mean
from study import ROOT,read,write,encoded
from analyze import bootstrap


def build():
    a=read("reports/main/analysis.json")
    policies=read("results/main/policy-v2.json.gz")["policies"]
    groups=defaultdict(list);paired=defaultdict(dict)
    for r in policies:
        groups[(r["policy"],r["law"],r["rate_scale"],r["regime"])].append(r)
        if r["law"]=="linear" and r["rate_scale"]==1:paired[r["unit_id"]][r["policy"]]=r
    a["study"]="ae05-main-v1-forecasts-policy-v2"
    a["policy_tradeoffs"]=[]
    for k,rows in sorted(groups.items()):
        a["policy_tradeoffs"].append({"policy":k[0],"law":k[1],"rate_scale":k[2],"regime":k[3],"units":len(rows),
            **{f:mean(r[f] for r in rows) for f in ("completed_fraction","mission_complete","heat_exceedance_steps","degradation_proxy_change","unmet_J","interventions")}})
    a["policy_comparisons"]=[]
    for left,right in (("interval","point"),("interval","static")):
        a["policy_comparisons"].append({"contrast":left+" minus "+right,"units":len(paired),
            **{f:{"difference":mean(v[left][f]-v[right][f] for v in paired.values()),
                  "cluster95":bootstrap([v[left][f]-v[right][f] for v in paired.values()])}
               for f in ("completed_fraction","degradation_proxy_change","heat_exceedance_steps")}})
    a["deviation"]="Policy v1 reset initial health independently of forecast and pooled latent rate; invalid for health-conditioned decision inference. Preserved for audit only. V2 frozen before corrected policy execution; post-forecast correction is descriptive, not independent confirmation."
    return a


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--check",action="store_true");args=p.parse_args();a=build();path="reports/main/analysis-v2.json"
    if args.check:
        if encoded(a)!=(ROOT/path).read_bytes():raise ValueError("analysis-v2 differs")
    else:write(path,a)
    print("analysis-v2 reproduced")
