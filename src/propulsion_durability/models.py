"""Five causal estimators; labels are used only inside fit/calibration/scoring."""

import math
from statistics import mean, median
from .data import observe, stress, validate_history

ARMS = ("threshold", "trend", "state_space", "sequence", "hybrid")
CUTOFFS = (600, 1800, 3600)


def damage(sample):
    return max(0., (sample["vibration_m_s2"] - 0.1) / 1.8)


def slope(samples):
    ts = [s["time_s"] for s in samples]; ds = [damage(s) for s in samples]
    mt, md = mean(ts), mean(ds)
    denominator = sum((t - mt) ** 2 for t in ts)
    return sum((t - mt) * (d - md) for t, d in zip(ts, ds)) / denominator if denominator else 0.


def features(view):
    s = view["samples"]
    return [damage(s[-1]), slope(s[-6:]) * 6000, mean(x["load"] for x in s),
            (mean(x["temperature_K"] for x in s) - 300) / 100]


def issue(view):
    if view.get("schema") != "ae05-observation-v1": return "unknown_schema"
    s = view["samples"]
    if len(s) < 3 or s[-1]["time_s"] != view["cutoff_s"]: return "insufficient_history"
    times = [x["time_s"] for x in s]
    if times != sorted(set(times)) or times[0] < 0 or times[-1] > view["cutoff_s"]: return "invalid_clock"
    for x in s:
        for k in ("load", "temperature_K", "vibration_m_s2"):
            v = x[k]
            if v is None: return "missing_sensor"
            if not isinstance(v, (int, float)) or not math.isfinite(v): return "invalid_sensor"
        if not 0.3 <= x["load"] <= 1.2 or not 270 <= x["temperature_K"] <= 400: return "outside_domain"
    if view["calibration"] != "authored-sensor-v1": return "unverified_calibration"
    if view["mechanism"] != "proxy_wear": return "unknown_mechanism"
    if view["maintenance"]: return "unresolved_maintenance"
    if view["component_serial"] != view["unit_id"].replace("unit-", "bearing-"): return "identity_changed"
    return None


def fit(units):
    if not units or any(u["split"] != "train" for u in units): raise ValueError("training split only")
    if len({u["unit_id"] for u in units}) != len(units): raise ValueError("duplicate unit")
    library, rates, lifetimes, ratios, thermal_xx, thermal_xy = [], [], [], [], 0., 0.
    censored = 0
    for u in units:
        validate_history(u)
        for a, b in zip(u["samples"], u["samples"][1:]):
            # Fit the toy cooling coefficient to synthetic observations; not a physical calibration.
            x = a["true_temperature_K"] - b["ambient_K"]
            y = 2400 * b["load"] ** 2 - 12000 * (b["true_temperature_K"] - a["true_temperature_K"]) / 60
            thermal_xx += x * x; thermal_xy += x * y
        for cutoff in CUTOFFS:
            view = observe(u, cutoff)
            samples = view["samples"]
            if issue(view): continue
            ds = damage(samples[-1]) - damage(samples[0])
            exposure = sum(60 * stress(s["load"], s["temperature_K"]) for s in samples[1:])
            if exposure > 0 and ds > 0: ratios.append(ds / exposure)
            rates.append(max(0., slope(samples)))
            if u["event"]["censoring"] == "none":
                library.append({"features": features(view), "rul_s": u["event"]["time_s"] - cutoff,
                                "unit_id": u["unit_id"], "cutoff_s": cutoff})
        if u["event"]["censoring"] == "none": lifetimes.append(u["event"]["time_s"])
        else: censored += 1
    if not library or not rates or not ratios or thermal_xx == 0: raise ValueError("failed fit: no identifiable training evidence")
    return {"schema": "ae05-model-v1", "train_ids": [u["unit_id"] for u in units],
            "lifetime_s": median(lifetimes), "drift_s_inv": median(rates), "stress_rate_s_inv": median(ratios),
            "sequence_library": library, "sequence_k": 5, "interval_radius_s": {},
            "thermal_cooling_W_K": thermal_xy / thermal_xx,
            "censored_train_units": censored,
            "label_policy": "censored units inform drift/stress/thermal fits; excluded from lifetime/sequence targets"}


def predict(model, view, arm):
    if arm not in ARMS: raise ValueError("unknown arm")
    reason = issue(view)
    result = {"schema": "ae05-health-v1", "unit_id": view["unit_id"], "cutoff_s": view["cutoff_s"],
              "arm": arm, "status": "abstain" if reason else "predicted", "reason": reason,
              "health_definition": "1 minus inferred synthetic proxy; not physical health",
              "validity": "toy proxy_wear, load 0.3..1.2, temperature 270..400 K; constant future-duty assumption",
              "uncertainty": "validation-unit maximum absolute residual radius; no catastrophic-risk probability"}
    if reason: return result
    samples = view["samples"]; d = damage(samples[-1])
    if arm == "threshold":
        estimate = 0. if d >= 0.75 or samples[-1]["temperature_K"] >= 380 else max(0., model["lifetime_s"] - view["cutoff_s"])
    elif arm == "trend":
        estimate = (1 - d) / max(slope(samples[-6:]), 1e-7)
    elif arm == "state_space":
        # Local-level state estimate with pooled training drift, no survival assumptions.
        estimate = (1 - mean(damage(s) for s in samples[-3:])) / max(model["drift_s_inv"], 1e-7)
    elif arm == "sequence":
        f = features(view)
        neighbors = sorted(model["sequence_library"], key=lambda r: sum((a-b)**2 for a,b in zip(f,r["features"])))[:model["sequence_k"]]
        estimate = mean(r["rul_s"] for r in neighbors)
    else:
        exposure = sum(60 * stress(s["load"], s["temperature_K"]) for s in samples[1:])
        local = max(1e-7, (d - damage(samples[0])) / max(exposure, 1.))
        rate = 0.5 * model["stress_rate_s_inv"] + 0.5 * local
        recent = mean(stress(s["load"], s["temperature_K"]) for s in samples[-6:])
        estimate = (1 - d) / max(rate * recent, 1e-7)
    estimate = max(0., min(30000., estimate))
    radius = model["interval_radius_s"].get(arm)
    result.update(rul_s=estimate, health_proxy=max(0., 1-d), interval_s=None if radius is None else [max(0., estimate-radius), estimate+radius])
    return result


def calibrate(model, units):
    if any(u["split"] != "calibration" for u in units): raise ValueError("calibration split only")
    ids = {u["unit_id"] for u in units}
    if len(ids) != len(units) or ids.intersection(model["train_ids"]): raise ValueError("unit split overlap")
    model["calibration_ids"] = sorted(ids)
    for arm in ARMS:
        residuals = []
        for u in units:
            if u["event"]["censoring"] != "none": continue
            errors = []
            for cutoff in CUTOFFS:
                p = predict(model, observe(u, cutoff), arm)
                if p["status"] == "predicted": errors.append(abs(p["rul_s"] - (u["event"]["time_s"]-cutoff)))
            if errors: residuals.append(max(errors))
        rank = math.ceil((len(residuals)+1) * 0.9)
        if rank > len(residuals): raise ValueError("insufficient independent calibration units for finite 90% radius")
        model["interval_radius_s"][arm] = sorted(residuals)[rank-1]
    model["interval_method"] = "split residual, maximum across three cutoffs per uncensored calibration unit, nominal 90%"
    return model
