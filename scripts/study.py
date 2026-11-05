"""Freeze inputs, run the complete ledger, or recompute from frozen artifacts."""

import argparse
from datetime import datetime, timezone
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from propulsion_durability.data import generate_unit, observe
from propulsion_durability.models import ARMS, CUTOFFS, fit, calibrate, predict
from propulsion_durability.policy import simulate_policy, envelope

FAULTS = ("none", "sensor_drift", "missing_vibration", "unknown_maintenance", "replaced_component", "unknown_mechanism", "ood_load")


def encoded(obj): return (json.dumps(obj, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
def digest(data): return hashlib.sha256(data).hexdigest()
def sha(path): return digest((ROOT / path).read_bytes())
def read(path):
    p = ROOT / path
    return json.loads(gzip.decompress(p.read_bytes()) if p.suffix == ".gz" else p.read_bytes())
def write(path, obj):
    p = ROOT / path; p.parent.mkdir(parents=True, exist_ok=True)
    data = encoded(obj)
    p.write_bytes(gzip.compress(data, mtime=0) if p.suffix == ".gz" else data)
def source_paths():
    return sorted([str(p.relative_to(ROOT)) for folder in ("src", "scripts") for p in (ROOT / folder).rglob("*.py")])


def prepare(stage):
    p = read(f"experiments/{stage}-protocol.json")
    units = []
    start = p["first_unit"]
    for split, count in p["unit_counts"].items():
        for i in range(count):
            regime = "transfer" if split == "evaluation" and i % 3 == 2 else "hot" if i % 2 else "nominal"
            u = generate_unit(start, split, regime)
            if split == "evaluation" and i % 17 == 0:
                u["event"].update(type="unknown", censoring="unknown", label="label deliberately withheld in fixture")
            units.append(u); start += 1
    write(f"data/{stage}/histories.json.gz", units)
    write(f"splits/{stage}.json", {s: [u["unit_id"] for u in units if u["split"] == s] for s in p["unit_counts"]})


def freeze(stage):
    target = ROOT / f"experiments/{stage}-freeze.json"
    if target.exists(): raise ValueError("immutable freeze exists")
    prepare(stage)
    paths = source_paths() + [f"experiments/{stage}-protocol.json", f"data/{stage}/histories.json.gz", f"splits/{stage}.json", "environment.json", "data_cards/toy-v1.json"]
    revision = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True)
    write(str(target.relative_to(ROOT)), {"frozen_at": datetime.now(timezone.utc).isoformat(),
        "code_revision": revision.stdout.strip() if revision.returncode == 0 else "pilot-uncommitted-content-addressed",
        "paths": {p: sha(p) for p in paths}, "meaning": "exact source and unit artifacts frozen before stage execution"})


def check_freeze(stage):
    f = read(f"experiments/{stage}-freeze.json")
    for p, expected in f["paths"].items():
        if sha(p) != expected: raise ValueError("frozen content changed: " + p)
    return f


def compute(stage):
    f = check_freeze(stage)
    units = read(f"data/{stage}/histories.json.gz")
    model = calibrate(fit([u for u in units if u["split"] == "train"]), [u for u in units if u["split"] == "calibration"])
    rows, policies, envelopes = [], [], []
    for u in units:
        if u["split"] != "evaluation": continue
        for cutoff in CUTOFFS:
            for fault in FAULTS:
                view = observe(u, cutoff, fault)
                for arm in ARMS:
                    p = predict(model, view, arm)
                    event = u["event"]
                    target = event["time_s"] - cutoff if event["censoring"] == "none" else None
                    row = dict(p, regime=u["regime"], fault=fault, event=event, truth_rul_s=target,
                               censor_lower_bound_s=event["time_s"]-cutoff if event["censoring"] == "right" else None,
                               horizon={600:"early",1800:"middle",3600:"late"}[cutoff])
                    if p["status"] == "predicted":
                        lo, hi = p["interval_s"]
                        row.update(absolute_error_s=abs(p["rul_s"]-target) if target is not None else None,
                                   covered=lo<=target<=hi if target is not None else None,
                                   interval_width_s=hi-lo,
                                   warning=p["rul_s"]<=1800, interval_warning=lo<=1800,
                                   deterioration_within_horizon=target<=1800 if target is not None else
                                       False if row["censor_lower_bound_s"] is not None and row["censor_lower_bound_s"]>=1800 else None)
                        if fault == "none" and arm == "hybrid":
                            envelopes.append(envelope(p, view["samples"][-1]["temperature_K"], view["samples"][-1]["load"]))
                    rows.append(row)
        health = predict(model, observe(u, 1800), "hybrid")
        for law in ("linear", "cubic", "hot"):
            for scale in (0.7, 1., 1.3):
                for policy in ("static", "point", "interval"):
                    policies.append(simulate_policy(u, model, health, policy, law, scale))
    return {"schema": "ae05-study-v1", "stage": stage, "input_digest": sha(f"data/{stage}/histories.json.gz"),
            "protocol_digest": sha(f"experiments/{stage}-protocol.json"), "model": model, "forecasts": rows,
            "policies": policies, "envelopes": envelopes, "scheduled_forecasts": len(rows), "scheduled_policies": len(policies),
            "failed_fits": 0, "provider_calls": 0, "spend_EUR": 0}


def main():
    parser = argparse.ArgumentParser(); parser.add_argument("operation", choices=["freeze", "run", "replay"])
    parser.add_argument("stage", choices=["pilot", "main"]); a = parser.parse_args()
    if a.operation == "freeze": freeze(a.stage); print("frozen", a.stage); return
    start = time.monotonic()
    try:
        result = compute(a.stage)
        if time.monotonic()-start > 120: raise TimeoutError("120 s study budget exceeded")
        path = f"results/{a.stage}/study.json.gz"
        if a.operation == "replay":
            if encoded(result) != encoded(read(path)): raise ValueError("replay differs")
        else:
            if (ROOT/path).exists(): raise ValueError("immutable results exist")
            write(path, result)
            write(f"results/{a.stage}/execution.json", {"status": "complete", "elapsed_s": time.monotonic()-start,
                "CPU_process_s": time.process_time(), "interpreter": sys.version, "units": len(read(f"data/{a.stage}/histories.json.gz")),
                "forecasts": result["scheduled_forecasts"], "policies": result["scheduled_policies"],
                "result_sha256": sha(path), "energy_measured": False, "provider_calls": 0, "spend_EUR": 0})
        print(a.operation, a.stage, result["scheduled_forecasts"], result["scheduled_policies"])
    except Exception as exc:
        if a.operation == "run": write(f"results/{a.stage}/failure-{time.time_ns()}.json", {"error": repr(exc), "elapsed_s": time.monotonic()-start})
        raise


if __name__ == "__main__": main()
