"""Authored unit histories with a dimensionless degradation proxy, never fatigue."""

from copy import deepcopy
import math
import random

DT = 60
UNITS = {"time_s": "s", "speed_rad_s": "rad/s", "torque_Nm": "N*m",
         "power_W": "W", "temperature_K": "K", "ambient_K": "K",
         "vibration_m_s2": "m/s^2", "load": "1"}


def thermal_step(temperature, ambient, load, dt=DT, capacity=12000., cooling=40.):
    loss = 2400 * load * load
    heat_out = cooling * (temperature - ambient)
    new = temperature + dt * (loss - heat_out) / capacity
    return new, {"loss_J": loss * dt, "cooling_J": heat_out * dt,
                 "stored_J": capacity * (new - temperature)}


def stress(load, temperature, law="linear"):
    factor = max(0.2, 1 + (temperature - 300) / 120)
    return load ** (3 if law == "cubic" else 2) * (factor ** (2 if law == "hot" else 1))


def generate_unit(number, split, regime="nominal"):
    rng = random.Random(710000 + number)
    ambient = {"nominal": 295., "hot": 315., "transfer": 325.}[regime]
    rate = rng.uniform(0.000075, 0.000125)
    damage, temperature = rng.uniform(0.02, 0.08), ambient
    censored = number % 5 == 0
    stop = 7800 if censored else 18000
    samples, event = [], None
    for t in range(0, stop + DT, DT):
        load = (0.72 if regime == "nominal" else 0.86) + 0.12 * math.sin(t / 430 + number)
        if regime == "transfer": load += 0.13 * (t % 1200 < 300)
        if t:
            temperature, ledger = thermal_step(temperature, ambient, load)
            damage += DT * rate * stress(load, temperature)
        else:
            ledger = {"loss_J": 0., "cooling_J": 0., "stored_J": 0.}
        power = 20000 * load + 2400 * load * load
        samples.append({"time_s": t, "load": load, "speed_rad_s": 400.,
                        "torque_Nm": 20000 * load / 400, "power_W": power,
                        "temperature_K": temperature + rng.gauss(0, 0.35), "ambient_K": ambient,
                        "vibration_m_s2": 0.1 + 1.8 * damage + rng.gauss(0, 0.018),
                        "balance": ledger, "true_temperature_K": temperature})
        if damage >= 1:
            event = {"type": "proxy_threshold", "time_s": t, "censoring": "none",
                     "label": "dimensionless proxy >=1; not physical failure"}
            break
    if event is None:
        event = {"type": "test_stop", "time_s": samples[-1]["time_s"],
                 "censoring": "right", "label": "planned convenience stop; failure unobserved"}
    return {"schema": "ae05-history-v1", "unit_id": f"unit-{number}",
            "component_serial": f"bearing-{number}", "configuration": "toy-motor-inverter-bearing-cooling-v1",
            "split": split, "regime": regime, "units": UNITS,
            "sampling": {"interval_s": DT, "clock": "unit-relative", "synchronization_error_s": 0,
                         "vibration_bandwidth_Hz": [10, 1000], "aggregation": "synthetic RMS"},
            "calibration": "authored-sensor-v1", "maintenance": [], "mechanism": "proxy_wear",
            "event": dict(event, provenance="authored generator v1", assessor_confidence="synthetic exact event"),
            "provenance": "urn:ae05:authored:toy-v1", "samples": samples}


def validate_history(unit):
    if unit.get("schema") != "ae05-history-v1" or unit.get("units") != UNITS:
        raise ValueError("unknown history schema or units")
    if not unit.get("unit_id") or not unit.get("component_serial") or not unit.get("provenance"):
        raise ValueError("identity/provenance required")
    samples = unit["samples"]
    if not samples: raise ValueError("empty history")
    times = [s["time_s"] for s in samples]
    if times != sorted(set(times)) or times[0] < 0: raise ValueError("nonmonotonic time")
    for sample in samples:
        for key in UNITS:
            value = sample[key]
            if value is None and key == "vibration_m_s2": continue
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError("nonfinite sample: " + key)
        if sample["power_W"] < 0 or sample["temperature_K"] <= 0: raise ValueError("physical sign")
    event = unit["event"]
    if event["censoring"] not in ("none", "right", "unknown"): raise ValueError("unknown censoring")
    if event["type"] not in ("proxy_threshold", "test_stop", "unknown"): raise ValueError("unknown event")
    if event["type"] == "test_stop" and event["censoring"] != "right": raise ValueError("stop is not failure")
    if event["time_s"] < times[-1] or not event.get("provenance"): raise ValueError("event chronology/provenance")


def observe(unit, cutoff, fault="none"):
    """Return a causal view with no event time, split, or latent degradation rate."""
    validate_history(unit)
    samples = deepcopy([s for s in unit["samples"] if s["time_s"] <= cutoff])
    for s in samples:
        s.pop("balance", None); s.pop("true_temperature_K", None)
    view = {k: deepcopy(unit[k]) for k in ("unit_id", "component_serial", "configuration", "calibration", "mechanism", "maintenance")}
    view.update(schema="ae05-observation-v1", cutoff_s=cutoff, samples=samples)
    if fault == "sensor_drift":
        for s in samples: s["vibration_m_s2"] += s["time_s"] / 8000
    elif fault == "missing_vibration":
        for s in samples: s["vibration_m_s2"] = None
    elif fault == "unknown_maintenance": view["maintenance"] = [{"type": "unknown", "time_s": 0}]
    elif fault == "replaced_component": view["component_serial"] = "replacement-without-rebaseline"
    elif fault == "unknown_mechanism": view["mechanism"] = "unclassified"
    elif fault == "ood_load": samples[-1]["load"] = 1.7
    elif fault != "none": raise ValueError("unknown fault")
    return view
