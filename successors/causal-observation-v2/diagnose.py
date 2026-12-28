"""Read-only reproduction of fixed-cadence and configuration counterexamples."""

from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT/"src"), str(HERE)]
from causal_observation import observe, predict
from propulsion_durability.data import generate_unit
from propulsion_durability.models import predict as legacy_predict


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run():
    protocol = json.loads((HERE/"protocol.json").read_text())
    model = json.loads((ROOT/protocol["model_input"]).read_text())
    config = protocol["history"]
    unit = generate_unit(config["number"], config["split"], config["regime"])
    rows = []
    for case in protocol["cases"]:
        view = observe(unit, protocol["cutoff_s"])
        if case == "decimated":
            view["samples"] = view["samples"][::2]
        elif case == "irregular_clock":
            view["samples"][1]["time_s"] += 1
        elif case == "wrong_configuration":
            view["configuration"] = "unrelated-hot-section"
        elif case == "wrong_units":
            view["units"]["power_W"] = "kW"
        elif case == "wrong_sampling":
            view["sampling"]["interval_s"] = 120
        elif case == "unsupported_cutoff":
            view = observe(unit, 720)
        elif case == "missing_vibration":
            view["samples"][-1]["vibration_m_s2"] = None
        elif case != "complete":
            raise ValueError("unregistered diagnostic case")
        for arm in protocol["arms"]:
            old_view = deepcopy(view)
            old_view["schema"] = "ae05-observation-v1"
            old = legacy_predict(model, old_view, arm)
            new = predict(model, view, arm)
            if case == "complete":
                for key, value in old.items():
                    if key != "schema" and new[key] != value:
                        raise AssertionError("supported estimator semantics changed")
            elif new["status"] != "abstain" or "rul_s" in new:
                raise AssertionError("unsupported observation produced a forecast")
            rows.append({"case": case, "arm": arm, "sample_count": len(view["samples"]),
                         "legacy_result": old, "successor_result": new})
    if len(rows) != protocol["scheduled_count"]:
        raise ValueError("scheduled denominator differs")
    paths = [HERE/"protocol.json", HERE/"causal_observation.py", HERE/"diagnose.py", HERE/"check_source_export.py",
             *sorted((HERE/"tests").glob("*.py")), ROOT/protocol["model_input"],
             ROOT/"src/propulsion_durability/data.py", ROOT/"src/propulsion_durability/models.py"]
    return {"protocol_id": protocol["protocol_id"], "stage": protocol["stage"],
            "scheduled_count": len(rows), "attempted_count": len(rows),
            "legacy_status_counts": dict(Counter(r["legacy_result"]["status"] for r in rows)),
            "successor_status_counts": dict(Counter(r["successor_result"]["status"] for r in rows)),
            "source_sha256": {str(p.relative_to(ROOT)): sha(p) for p in paths},
            "rows": rows, "physical_validation": False, "model_refitted": False,
            "new_independent_units": 0, "maintenance_authority": "none"}


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--check"]):
        raise SystemExit("usage: diagnose.py [--check]")
    result = run()
    if sys.argv[1:] == ["--check"]:
        if result != json.loads((HERE/"results/diagnostic.json").read_text()):
            raise SystemExit("diagnostic differs; preserve outcome and use a successor")
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
