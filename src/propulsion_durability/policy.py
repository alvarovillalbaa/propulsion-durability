"""Conditional toy envelopes and matched mission trade-offs; no approved limits."""

from .data import thermal_step, stress


def envelope(health, temperature_K, load, duration_s=3600):
    base = {"schema": "ae05-envelope-v1", "model_version": "0.1.0", "source": "urn:ae05:toy-v1",
            "duration_s": duration_s, "evidence": "synthetic_fixture", "temperature_K": temperature_K,
            "degradation_state": health.get("health_proxy"), "requested_load": load,
            "margin_assumptions": "toy heat 390 K, proxy wear 1; confidence is not physical margin",
            "units": {"max_power_W": "W", "duration_s": "s", "temperature_K": "K"}}
    if (health["status"] != "predicted" or not 270 <= temperature_K <= 400 or
            not 0.3 <= load <= 1.2 or not 0 < duration_s <= 3600):
        return dict(base, region="indeterminate", max_power_W=None, reason="unsupported observation/load/duration")
    if temperature_K >= 390 or health["health_proxy"] <= 0:
        return dict(base, region="invalid", max_power_W=0., reason="modeled limit already exceeded")
    cap = min(1., max(0.3, health["health_proxy"]), max(0.3, (390-temperature_K)/50))
    return dict(base, region="valid", max_power_W=20000*cap, reason="conditional toy cap; unknown catastrophic modes unbounded")


def simulate_policy(unit, model, health, policy, law="linear", rate_scale=1.):
    if policy not in ("static", "point", "interval"): raise ValueError("unknown policy")
    # Common initial conditions/demand for every paired policy, including censored histories.
    number = int(unit["unit_id"].split("-")[-1])
    initial = 0.12 + (number % 7) * 0.08
    d, temperature = initial, unit["samples"][0]["ambient_K"]
    ambient = temperature
    demanded, delivered, heat, interventions, stopped, trace = 0., 0., 0, 0, False, []
    for step in range(60):
        demand = 20000 * (0.8 + 0.25 * (step % 12 < 4))
        demanded += demand * 60
        if policy == "static": cap = 0.75
        elif health["status"] != "predicted": cap = 0.; interventions += 1
        else:
            remaining = health["rul_s"] if policy == "point" else health["interval_s"][0]
            # Each interval's action uses the forecast at the mission start and elapsed time.
            cap = min(1., max(0.3, (remaining-step*60)/3600), max(0.3, (390-temperature)/50))
        power = min(demand, cap*20000) if not stopped else 0.
        if power < demand: interventions += 1
        load = power/20000
        new_temperature, balance = thermal_step(temperature, ambient, load, cooling=model["thermal_cooling_W_K"])
        d += 60 * model["stress_rate_s_inv"] * rate_scale * stress(load, new_temperature, law)
        heat += new_temperature > 390
        delivered += power * 60
        stopped = stopped or d >= 1 or new_temperature >= 410
        trace.append({"time_s": step*60, "demand_W": demand, "delivered_W": power, "temperature_K": new_temperature,
                      "proxy": d, "balance": balance, "cap": cap, "stopped": stopped})
        temperature = new_temperature
    return {"unit_id": unit["unit_id"], "regime": unit["regime"], "policy": policy, "law": law,
            "rate_scale": rate_scale, "initial_proxy": initial, "demanded_J": demanded, "delivered_J": delivered,
            "unmet_J": demanded-delivered, "completed_fraction": delivered/demanded,
            "mission_complete": delivered/demanded >= 0.95, "heat_exceedance_steps": heat,
            "degradation_proxy_change": d-initial, "interventions": interventions,
            "inspection_required": health["status"] != "predicted", "trace": trace}
