"""Source-bound six-block data-only diagnostic; never a fatigue-life experiment."""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path

import closed_blade_cycles as model

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False)+"\n").encode()


def inventory():
    names = ["README.md", "protocol.json", "study.py", "closed_blade_cycles.py", "tests/test_cycles.py",
             "tests/authored-unit-history.json", "tests/authored-unit-pin.json",
             "tests/authored-material-unit-history.json", "tests/authored-material-unit-pin.json"]
    return {name: sha(HERE/name) for name in names}


def freeze():
    with (HERE/"freeze.json").open("xb") as stream:
        stream.write(encoded({"schema_version": "closed-cycle-source-freeze/1.0.0", "files": inventory(),
                              "evidence_class": "authored_software_fixtures", "copied_source_bytes": 0}))


def validate_freeze():
    model.require(read(HERE/"freeze.json")["files"] == inventory(), "frozen consumer source/protocol changed")


def generate(manifest_path, expected_manifest_sha256):
    validate_freeze()
    model.sha(expected_manifest_sha256)
    model.require(sha(manifest_path) == expected_manifest_sha256, "explicit handoff manifest byte pin differs")
    manifest, protocol = read(manifest_path), read(HERE/"protocol.json")
    model.require(manifest["schema_version"] == "blade-history-handoff/1.0.0" and
                  manifest["producer_version"] == model.PRODUCER_VERSION and
                  manifest["producer_source_sha256"] == protocol["producer_source_sha256"] and
                  manifest["matrix_sha256"] == protocol["authored_matrix_sha256"] and
                  [s["history_id"] for s in manifest["slots"]] == protocol["case_ids"], "registered handoff binding differs")
    rows, histories = [], {}
    for index, slot in enumerate(manifest["slots"]):
        row = {"history_id": slot["history_id"], "request_sha256": slot["request_sha256"],
               "request_locator": slot["request_locator"]}
        try:
            model.require(slot["request_sha256"] == protocol["request_sha256"][slot["history_id"]] and
                          slot["request_locator"] == "matrix.json#/"+str(index), "registered authored request differs")
            model.require(slot["status"] == "produced", "producer refused or failed registered slot")
            model.require(slot["pin"]["source_sha256"] == {**model.FROZEN_SOURCES,
                          model.PRODUCER_SOURCE: protocol["producer_source_sha256"]}, "registered producer source differs")
            # Only simple relative data filenames from this explicitly pinned
            # handoff are supported. No imports or executable paths are consumed.
            model.require(Path(slot["file"]).name == slot["file"], "unsupported handoff data locator")
            path = manifest_path.parent/slot["file"]
            result = model.consume_file(path, slot["pin"])
            history = read(path)
            model.require(history["input_sha256"] == slot["request_sha256"], "payload/registered request binding differs")
            row.update(status="counted", result=result)
            histories[slot["history_id"]] = history
        except Exception as exc:
            row.update(status="error", error_type=type(exc).__name__, reason=str(exc))
        rows.append(row)
    invariants = None
    if all(row["status"] == "counted" for row in rows):
        results = {row["history_id"]: row["result"] for row in rows}
        counts = {key: result["cycle_exposure"]["full_cycle_count"] for key, result in results.items()}

        def histogram(key):
            return sorted((c["range_Pa"], c["mean_stress_Pa"]) for c in results[key]["cycle_exposure"]["cycles"])

        def same(left, right):
            return len(left) == len(right) and all(math.isclose(a, b, rel_tol=2e-12, abs_tol=0.)
                for x, y in zip(left, right) for a, b in zip(x, y))

        def scale_integral(key):
            knots = histories[key]["samples"]
            return math.fsum((b["time_s"]-a["time_s"])*(a["flap_load_scale"]+b["flap_load_scale"])/2
                             for a, b in zip(knots, knots[1:]))

        simple_stress = [r["normal_stress_Pa"] for r in histories["simple"]["samples"]]
        nested_stress = [r["normal_stress_Pa"] for r in histories["nested"]["samples"]]
        nested_ranges = sorted(c[0] for c in histogram("nested"))
        invariants = {"expected_full_cycle_counts": counts == protocol["expected_full_cycle_counts"],
                      "constant_has_zero_variation": results["constant"]["cycle_exposure"]["total_variation_Pa"] == 0,
                      "same_fixed_configuration_and_point": len({r["configuration_sha256"] for r in results.values()}) == 1 and
                          len({model.digest(r["material_point"]) for r in results.values()}) == 1,
                      "simple_nested_equal_stress_extrema": (min(simple_stress), max(simple_stress)) == (min(nested_stress), max(nested_stress)),
                      "simple_nested_equal_duration": results["simple"]["period_s"] == results["nested"]["period_s"] == 40,
                      "simple_nested_equal_scale_integral": scale_integral("simple") == scale_integral("nested") == 20,
                      "nested_added_half_range": len(nested_ranges) == 2 and math.isclose(nested_ranges[0]*2, nested_ranges[1], rel_tol=2e-12),
                      "plateau_histogram_invariant": same(histogram("nested"), histogram("plateau")),
                      "phase_histogram_invariant": same(histogram("simple"), histogram("phase")),
                      "repeated_histogram_doubles": same(sorted(histogram("simple")*2), histogram("repeated")),
                      "repeated_duration_doubles": results["repeated"]["period_s"] == 2*results["simple"]["period_s"],
                      "bottom_surface_crosses_zero": min(simple_stress) < 0 < max(simple_stress)}
    return {"schema_version": "closed-blade-cycle-diagnostic/1.0.0", "evidence_class": "authored_software_sensitivity",
            "consumer_freeze_sha256": sha(HERE/"freeze.json"), "handoff_manifest_sha256": expected_manifest_sha256,
            "handoff_manifest_locator": os.path.relpath(manifest_path, ROOT),
            "slots": rows, "fixture_invariants": invariants,
            "status": "authored_invariants_satisfied" if invariants and all(invariants.values()) else "diagnostic_not_satisfied",
            "qualified_fatigue_curve": None, "physical_Miner_damage": None, "remaining_life": None,
            "new_measurements": 0, "physical_validation": False,
            "interpretation": "Equal nominal peaks do not determine closed-block cycle exposure; no damage, life, empirical accuracy or dynamics claim."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "record", "check"))
    parser.add_argument("--handoff", type=Path)
    parser.add_argument("--handoff-sha256")
    args = parser.parse_args()
    destination = HERE/"results"/"diagnostic.json"
    if args.action == "freeze":
        freeze()
        result = {"status": "source_and_protocol_hashes_frozen"}
    elif args.action == "record":
        model.require(args.handoff is not None and args.handoff_sha256 is not None, "explicit handoff path and raw pin required")
        result = generate(args.handoff.resolve(), args.handoff_sha256)
        destination.parent.mkdir(exist_ok=True)
        with destination.open("xb") as stream:
            stream.write(encoded(result))
    else:
        previous = read(destination)
        result = generate((ROOT/previous["handoff_manifest_locator"]).resolve(), previous["handoff_manifest_sha256"])
        model.require(destination.read_bytes() == encoded(result), "first diagnostic byte replay differs")
        result = {"status": "exact_byte_replay_passed", "slots": len(result["slots"])}
    print(json.dumps(result, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
