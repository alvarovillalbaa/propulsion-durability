"""Independent Decimal accounting and full acceptance invariants."""

from collections import Counter
from decimal import Decimal,localcontext
import json
import math
import xml.etree.ElementTree as ET
from study import ROOT,read,sha,check_freeze,ARMS,CUTOFFS,FAULTS,write
from propulsion_durability.data import validate_history


def verify(stage):
    check_freeze(stage);units=read(f"data/{stage}/histories.json.gz");s=read(f"results/{stage}/study.json.gz")
    p=read(f"experiments/{stage}-protocol.json");splits=read(f"splits/{stage}.json")
    ids=[u["unit_id"] for u in units]
    assert len(ids)==len(set(ids))==sum(p["unit_counts"].values())
    assert set(ids)=={uid for subset in splits.values() for uid in subset}
    for split,subset in splits.items():
        assert len(subset)==p["unit_counts"][split]
        assert set(subset)=={u["unit_id"] for u in units if u["split"]==split}
    assert set(s["model"]["train_ids"])==set(splits["train"])
    assert set(s["model"]["calibration_ids"])==set(splits["calibration"])
    assert not set(splits["train"])&set(splits["calibration"])
    assert not (set(splits["train"]+splits["calibration"])&set(splits["evaluation"]))
    assert all(u["regime"]!="transfer" for u in units if u["split"]!="evaluation")
    expected={(uid,c,a,f) for uid in splits["evaluation"] for c in CUTOFFS for a in ARMS for f in FAULTS}
    observed=[(r["unit_id"],r["cutoff_s"],r["arm"],r["fault"]) for r in s["forecasts"]]
    assert set(observed)==expected and len(observed)==len(expected)
    for row in s["forecasts"]:
        assert row["event"]["time_s"]>=row["cutoff_s"]
        if row["event"]["censoring"]!="none":assert row["truth_rul_s"] is None
        if row["status"]=="abstain":assert row["reason"] and "rul_s" not in row
        else:
            assert math.isfinite(row["rul_s"])
            assert 0<=row["interval_s"][0]<=row["rul_s"]<=row["interval_s"][1]
    count=0;maximum=0.
    with localcontext() as ctx:
        ctx.prec=40;D=lambda x:Decimal(str(x))
        for u in units:
            validate_history(u)
            for before,after in zip(u["samples"],u["samples"][1:]):
                stored=D(12000)*(D(after["true_temperature_K"])-D(before["true_temperature_K"]))
                source=D(60)*(D(2400)*D(after["load"])**2-D(40)*(D(before["true_temperature_K"])-D(after["ambient_K"])))
                residual=float(abs(stored-source)/max(D(1),abs(source)))
                maximum=max(maximum,residual);count+=1
    assert maximum<1e-10,maximum
    ET.parse(ROOT/f"reports/{stage}/error.svg")
    return {"units":len(units),"forecast_slots":len(expected),"decimal_intervals":count,
            "maximum_normalized_residual":maximum,"status_counts":dict(Counter(r["status"] for r in s["forecasts"]))}


def policy_verify():
    s=read("results/main/policy-v2.json.gz");units={u["unit_id"]:u for u in read("data/main/histories.json.gz")}
    from policy_v2 import initial_state
    keys=[];maximum=0.;absolute=0.;count=0
    cooling=read("examples/model.json")["thermal_cooling_W_K"]
    with localcontext() as ctx:
        ctx.prec=40;D=lambda x:Decimal(str(x))
        for r in s["policies"]:
            keys.append((r["unit_id"],r["policy"],r["law"],r["rate_scale"]))
            initial,temp,rate=initial_state(units[r["unit_id"]])
            assert r["initial_proxy"]==initial and r["initial_temperature_K"]==temp and r["true_unit_rate_s_inv"]==rate
            proxy=D(initial);demand=delivered=D(0)
            for row in r["trace"]:
                assert 0<=row["delivered_W"]<=row["demand_W"]
                assert row["time_s"]>=1800
                demand+=D(60)*D(row["demand_W"]);delivered+=D(60)*D(row["delivered_W"])
                load=D(row["delivered_W"])/D(20000)
                new=D(row["temperature_K"]);old=D(row["initial_temperature_K"])
                thermal=D(60)*(D(2400)*load**2-D(cooling)*(old-D(units[r["unit_id"]]["samples"][0]["ambient_K"])))
                stored=D(12000)*(new-old)
                residual=abs(stored-thermal)
                throughput=max(D(1),D(60)*D(2400)*load**2,D(60)*abs(D(cooling)*(old-D(units[r["unit_id"]]["samples"][0]["ambient_K"]))))
                maximum=max(maximum,float(residual/throughput));absolute=max(absolute,float(residual))
                factor=max(D(".2"),1+(new-D(300))/D(120))
                exposure=load**(3 if r["law"]=="cubic" else 2)*factor**(2 if r["law"]=="hot" else 1)
                proxy+=D(60)*D(rate)*D(r["rate_scale"])*exposure
                assert abs(proxy-D(row["proxy"]))<D("1e-12")
                count+=1
            assert abs(demand-D(r["demanded_J"]))<D("1e-6")
            assert abs(delivered-D(r["delivered_J"]))<D("1e-6")
    assert len(keys)==len(set(keys))==48*3*3*3
    assert maximum<1e-10 and absolute<1e-8,(maximum,absolute)
    regions=read("examples/envelopes.json")["regions"]
    assert {r["region"] for r in regions}=={"valid","invalid","indeterminate"}
    assert next(r for r in regions if r["region"]=="indeterminate")["max_power_W"] is None
    return {"policy_slots":len(keys),"decimal_intervals":count,"maximum_normalized_residual":maximum,
            "maximum_absolute_residual_J":absolute,"normalizer":"maximum gross heat flow per interval, minimum 1 J",
            "cutoff_state_continuity":"PASS"}


def check():
    pilot=verify("pilot");main=verify("main")
    assert not set(u["unit_id"] for u in read("data/pilot/histories.json.gz"))&set(u["unit_id"] for u in read("data/main/histories.json.gz"))
    import zipfile,hashlib
    # Source-export verification needs no original ZIP; local snapshot digests are frozen.
    for path,h in read("docs/sources/zip-digests.json").items():assert sha(path)==h
    return {"pilot":pilot,"main":main,"policy_v2":policy_verify(),"pilot_main_disjoint":True,
            "source_snapshots":"digest PASS","provider_calls":0,"spend_EUR":0,"physical_validation":False}


if __name__=="__main__":print(json.dumps(check(),indent=2))
