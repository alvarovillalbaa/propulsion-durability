"""Corrected prospective policies continue the exact forecast-cutoff unit state."""

import argparse
import random
import time
from study import ROOT, read, write, sha, check_freeze, encoded
from propulsion_durability.data import observe, thermal_step, stress
from propulsion_durability.models import predict


def initial_state(unit):
    rng=random.Random(710000+int(unit["unit_id"].split("-")[-1]))
    rate=rng.uniform(.000075,.000125);proxy=rng.uniform(.02,.08)
    prefix=[s for s in unit["samples"] if s["time_s"]<=1800]
    for s in prefix[1:]:proxy+=60*rate*stress(s["load"],s["true_temperature_K"])
    return proxy,prefix[-1]["true_temperature_K"],rate


def simulate(unit,model,health,policy,law,scale):
    initial,temperature,true_rate=initial_state(unit)
    d=initial;ambient=unit["samples"][0]["ambient_K"]
    demanded=delivered=0.;heat=interventions=0;stopped=False;trace=[]
    for step in range(60):
        demand=20000*(.8+.25*(step%12<4));demanded+=demand*60
        inspection=health["status"]!="predicted" and policy!="static"
        if policy=="static":cap=.75
        elif inspection:cap=0.
        else:
            remaining=health["rul_s"] if policy=="point" else health["interval_s"][0]
            cap=min(1.,max(.3,(remaining-step*60)/3600),max(.3,(390-temperature)/50))
        power=min(demand,cap*20000) if not stopped else 0.
        interventions+=power<demand
        new_temperature,balance=thermal_step(temperature,ambient,power/20000,cooling=model["thermal_cooling_W_K"])
        d+=60*true_rate*scale*stress(power/20000,new_temperature,law)
        heat+=new_temperature>390;delivered+=power*60
        stopped=stopped or d>=1 or new_temperature>=410
        trace.append({"time_s":1800+step*60,"demand_W":demand,"delivered_W":power,"cap":cap,
                      "initial_temperature_K":temperature,"temperature_K":new_temperature,"proxy":d,
                      "balance":balance,"stopped":stopped})
        temperature=new_temperature
    return {"unit_id":unit["unit_id"],"regime":unit["regime"],"policy":policy,"law":law,"rate_scale":scale,
        "cutoff_s":1800,"initial_proxy":initial,"initial_temperature_K":initial_state(unit)[1],
        "true_unit_rate_s_inv":true_rate,"demanded_J":demanded,"delivered_J":delivered,"unmet_J":demanded-delivered,
        "completed_fraction":delivered/demanded,"mission_complete":delivered/demanded>=.95,
        "heat_exceedance_steps":heat,"degradation_proxy_change":d-initial,"interventions":interventions,
        "inspection_required":inspection,"trace":trace}


def build():
    check_freeze("main")
    f=read("experiments/policy-v2-freeze.json")
    for p,h in f["paths"].items():
        if sha(p)!=h:raise ValueError("policy-v2 freeze differs: "+p)
    s=read("results/main/study.json.gz");rows=[]
    for u in read("data/main/histories.json.gz"):
        if u["split"]!="evaluation":continue
        health=predict(s["model"],observe(u,1800),"hybrid")
        for law in ("linear","cubic","hot"):
            for scale in (.7,1.,1.3):
                for policy in ("static","point","interval"):
                    rows.append(simulate(u,s["model"],health,policy,law,scale))
    return {"schema":"ae05-policy-v2","policies":rows,"scheduled":len(rows),
        "forecast_source_sha256":sha("results/main/study.json.gz"),
        "correction":"Continue exact cutoff state and latent per-unit rate; never expose latent state to policy"}


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--check",action="store_true");a=p.parse_args();start=time.monotonic();r=build()
    path="results/main/policy-v2.json.gz"
    if a.check:
        if encoded(read(path))!=encoded(r):raise ValueError("policy-v2 replay differs")
    else:
        if (ROOT/path).exists():raise ValueError("immutable results exist")
        write(path,r);write("results/main/policy-v2-execution.json",{"elapsed_s":time.monotonic()-start,"status":"complete","scheduled":len(r["policies"]),"spend_EUR":0})
    print("policy-v2",len(r["policies"]),"reproduced")
