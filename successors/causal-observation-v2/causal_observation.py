"""Strict observation admission for the unchanged fixed-cadence toy estimators."""

from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path

from propulsion_durability import models as legacy
from propulsion_durability.data import UNITS

VERSION = "ae05-causal-observation/2.0.0"
CONFIGURATION = "toy-motor-inverter-bearing-cooling-v1"
SAMPLING = {"interval_s": 60, "clock": "unit-relative", "synchronization_error_s": 0,
            "vibration_bandwidth_Hz": [10, 1000], "aggregation": "synthetic RMS"}
LEGACY_SHA256 = {"data.py": "bb86952142f7eaee0aca3b0d221a3f1d5ec631b5ed525f2ccdde6b5cca48b662",
                 "models.py": "d57a8b3c9574369e6ea5282c8810ca01ad9288f7c7ea2c4b4f0f15427df2410f"}
IMPLEMENTATION_SHA256 = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
VIEW_FIELDS = {"schema", "unit_id", "component_serial", "configuration", "calibration",
               "mechanism", "maintenance", "cutoff_s", "samples", "units", "sampling", "provenance"}


def digest(value):
    try:
        return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                         allow_nan=False).encode()).hexdigest()
    except (ValueError, TypeError) as exc:
        raise ValueError("finite JSON records required") from exc


def numeric(value, low=0, high=1e12):
    return (not isinstance(value, bool) and isinstance(value, (float, int))
            and low <= value <= high and math.isfinite(value))


def identities(values):
    return (isinstance(values, list) and bool(values)
            and all(isinstance(v, str) and v for v in values)
            and len(values) == len(set(values)))


def check_model(model):
    """Check supported model structure; this cannot certify calibration evidence."""
    required = {"schema", "train_ids", "lifetime_s", "drift_s_inv", "stress_rate_s_inv",
                "sequence_library", "sequence_k", "interval_radius_s", "thermal_cooling_W_K",
                "censored_train_units", "label_policy"}
    optional = {"calibration_ids", "interval_method"}
    if (not isinstance(model, dict) or not required <= set(model) <= required | optional
            or model["schema"] != "ae05-model-v1" or not identities(model["train_ids"])):
        raise ValueError("unsupported legacy model structure")
    for name in ("lifetime_s", "drift_s_inv", "stress_rate_s_inv", "thermal_cooling_W_K"):
        if not numeric(model[name]):
            raise ValueError("unsupported model parameter: " + name)
    if not model["lifetime_s"] or not model["thermal_cooling_W_K"]:
        raise ValueError("positive model lifetime and cooling required")
    library = model["sequence_library"]
    if (not isinstance(library, list) or not library or len(library) > 100000
            or type(model["sequence_k"]) is not int or model["sequence_k"] != 5
            or not numeric(model["censored_train_units"], 0, len(model["train_ids"]))
            or type(model["censored_train_units"]) is not int):
        raise ValueError("unsupported training library")
    for row in library:
        if (not isinstance(row, dict) or set(row) != {"features", "rul_s", "unit_id", "cutoff_s"}
                or row["unit_id"] not in model["train_ids"]
                or row["cutoff_s"] not in legacy.CUTOFFS or isinstance(row["cutoff_s"], bool)
                or not numeric(row["rul_s"]) or not isinstance(row["features"], list)
                or len(row["features"]) != 4
                or any(not numeric(v, -1e12, 1e12) for v in row["features"])):
            raise ValueError("unsupported sequence target or feature")
    radii = model["interval_radius_s"]
    if not isinstance(radii, dict) or not set(radii) <= set(legacy.ARMS):
        raise ValueError("unsupported interval radii")
    if any(not numeric(radius) for radius in radii.values()):
        raise ValueError("invalid interval radius")
    if radii:
        if (not identities(model.get("calibration_ids")) or not model.get("interval_method")
                or set(model["train_ids"]) & set(model["calibration_ids"])):
            raise ValueError("calibration identity missing or overlaps training")
    digest(model)


def source_binding():
    folder = Path(legacy.__file__).parent
    for name, expected in LEGACY_SHA256.items():
        if hashlib.sha256((folder/name).read_bytes()).hexdigest() != expected:
            raise ValueError("legacy source changed; use an explicit successor")
    return {**LEGACY_SHA256, "causal_observation.py": IMPLEMENTATION_SHA256}


def observe(history, cutoff_s, fault="none"):
    """Construct a causal view without inspecting future sensor values or labels."""
    if (not isinstance(history, dict) or history.get("schema") != "ae05-history-v1"
            or not numeric(cutoff_s, 0, 1e8)):
        raise ValueError("history object and finite nonnegative cutoff required")
    samples = history.get("samples")
    if not isinstance(samples, list):
        raise ValueError("history samples must be a list")
    prefix = []
    for row in samples:
        if not isinstance(row, dict) or not numeric(row.get("time_s"), 0, 1e8):
            raise ValueError("unclassifiable history clock")
        if row["time_s"] <= cutoff_s:
            # Project only declared sensors; do not export latent truth or labels.
            prefix.append({name: deepcopy(row.get(name)) for name in UNITS})
    keys = VIEW_FIELDS - {"schema", "samples", "cutoff_s", "maintenance"}
    view = {key: deepcopy(history.get(key)) for key in keys}
    maintenance = history.get("maintenance")
    if not isinstance(maintenance, list):
        view["maintenance"] = maintenance
    else:
        view["maintenance"] = [deepcopy(event) for event in maintenance
                               if not isinstance(event, dict) or not numeric(event.get("time_s"), 0, 1e8)
                               or event["time_s"] <= cutoff_s]
    view.update(schema="ae05-observation-v2", cutoff_s=cutoff_s, samples=prefix)
    if fault == "sensor_drift":
        for row in prefix:
            if numeric(row["vibration_m_s2"]):
                row["vibration_m_s2"] += row["time_s"]/8000
    elif fault == "missing_vibration":
        for row in prefix:
            row["vibration_m_s2"] = None
    elif fault == "unknown_maintenance":
        view["maintenance"] = [{"type": "unknown", "time_s": 0}]
    elif fault == "replaced_component":
        view["component_serial"] = "replacement-without-rebaseline"
    elif fault == "unknown_mechanism":
        view["mechanism"] = "unclassified"
    elif fault == "ood_load" and prefix:
        prefix[-1]["load"] = 1.7
    elif fault != "none":
        raise ValueError("unknown observation fault")
    return view


def issue(view):
    if not isinstance(view, dict) or set(view) != VIEW_FIELDS or view.get("schema") != "ae05-observation-v2":
        return "missing_or_unknown_observation_contract"
    if (not isinstance(view["unit_id"], str) or not view["unit_id"]
            or not isinstance(view["provenance"], str) or not view["provenance"]):
        return "missing_identity_or_provenance"
    if view["configuration"] != CONFIGURATION:
        return "unsupported_configuration"
    if view["units"] != UNITS:
        return "unsupported_units"
    sampling = view["sampling"]
    if not isinstance(sampling, dict) or sampling != SAMPLING:
        return "unsupported_sampling_metadata"
    for name in ("interval_s", "synchronization_error_s"):
        if not numeric(sampling[name]):
            return "unsupported_sampling_metadata"
    if any(not numeric(v) for v in sampling["vibration_bandwidth_Hz"]):
        return "unsupported_sampling_metadata"
    cutoff = view["cutoff_s"]
    if not numeric(cutoff) or cutoff not in legacy.CUTOFFS:
        return "unsupported_calibration_cutoff"
    rows = view["samples"]
    if not isinstance(rows, list) or len(rows) != int(cutoff/60)+1:
        return "missing_cadence_samples"
    for index, row in enumerate(rows):
        if not isinstance(row, dict) or set(row) != set(UNITS):
            return "missing_or_extra_sensor_fields"
        if not numeric(row["time_s"]) or row["time_s"] != index*60:
            return "invalid_cadence_clock"
        for name in UNITS:
            if row[name] is None and name == "vibration_m_s2":
                return "missing_sensor"
            if not numeric(row[name]):
                return "invalid_sensor"
        if row["temperature_K"] == 0 or row["ambient_K"] == 0:
            return "invalid_temperature"
    if not isinstance(view["maintenance"], list):
        return "unknown_maintenance_state"
    legacy_view = {key: view[key] for key in VIEW_FIELDS - {"units", "sampling", "provenance"}}
    legacy_view["schema"] = "ae05-observation-v1"
    return legacy.issue(legacy_view)


def predict(model, view, arm):
    """Withhold unsupported observations; preserve in-domain estimator equations."""
    if arm not in legacy.ARMS:
        raise ValueError("unknown estimator arm")
    check_model(model)
    sources = source_binding()
    reason = issue(view)
    try:
        observation_sha = digest(view)
    except ValueError:
        observation_sha = None
    binding = {"model_sha256": digest(model), "observation_sha256": observation_sha,
               "source_sha256": sources, "sampling_contract_sha256": digest(SAMPLING)}
    if reason:
        result = {"unit_id": view.get("unit_id") if isinstance(view, dict) else None,
                  "cutoff_s": view.get("cutoff_s") if isinstance(view, dict) and numeric(view.get("cutoff_s")) else None,
                  "arm": arm, "status": "abstain", "reason": reason}
        if not isinstance(result["unit_id"], str):
            result["unit_id"] = None
    else:
        legacy_view = {key: deepcopy(value) for key, value in view.items()
                       if key not in {"units", "sampling", "provenance"}}
        legacy_view["schema"] = "ae05-observation-v1"
        result = legacy.predict(model, legacy_view, arm)
        for name in ("rul_s", "health_proxy"):
            if name in result and not numeric(result[name]):
                raise ValueError("nonfinite estimator output")
    return {**result, "schema": "ae05-causal-health-v2", "model_version": VERSION,
            "input_binding": binding, "physical_validation": False,
            "scope": "fixed 60 s authored proxy samples at 600, 1800 or 3600 s only",
            "maintenance_authority": "none"}
