"""Seal, capture and replay the archived crack-front curvature study."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
import importlib.util
from itertools import combinations
import json
from pathlib import Path

from curvature import history_bound, pair_record


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
FREEZE = HERE / "freeze.json"
ATTEMPT = HERE / "results/first-attempt.json"
STUDY = HERE / "results/study.json"
METHOD = ("README.md", "protocol.json", "curvature.py", "run.py", "audit.py", "tests/test_curvature.py")


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def encode(record):
    return (json.dumps(record, default=str, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def claim(path, record):
    with path.open("xb") as stream:
        stream.write(encode(record))


def check_files(pins):
    for name, pin in pins.items():
        need(digest(OWNER / name) == pin, f"input pin {name}")


def bindings(plan):
    owner_receipt = plan["parent_receipt"]
    receipt_pin = plan["parent_receipt_sha256"]
    check_files({owner_receipt: receipt_pin})
    receipt = read(OWNER / owner_receipt)
    need(receipt["status"] == "PASS", "parent evidence status")
    bench = Path(plan["benchmark_freeze"]).parent
    intake = str(bench / "source/acquisition.json")
    pins = receipt["files_sha256"] | {owner_receipt: receipt_pin,
                                     plan["benchmark_freeze"]: receipt["source"]["benchmark_freeze_sha256"],
                                     intake: receipt["source"]["source_acquisition_sha256"]}
    check_files(pins)
    for key in ("parent_freeze", "benchmark_freeze"):
        card = Path(plan[key])
        pins.update({str(card.parent / path): pin for path, pin in read(OWNER / card)["files_sha256"].items()})
    acquisition = read(OWNER / intake)
    pins.update({str(bench / key): pin for key, pin in acquisition["metadata_sha256"].items()})
    pins.update({str(bench / row["path"]): row["sha256"] for row in acquisition["files"]})
    check_files(pins)
    return pins


def freeze_record(plan):
    return {"study": plan["study"], "before_first_curvature_threshold": True,
            "files_sha256": {name: digest(HERE / name) for name in METHOD}, "owner_inputs_sha256": bindings(plan)}


def verify_freeze(plan, freeze_pin):
    need(digest(FREEZE) == freeze_pin, "freeze pin")
    need(read(FREEZE) == freeze_record(plan), "frozen method and inputs")


def existing_module(path, name):
    spec = importlib.util.spec_from_file_location(name, OWNER / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def source_profiles(plan):
    source = Path(plan["benchmark_freeze"]).parent
    program = read(OWNER / source / "protocol.json")
    fronts = existing_module(source / "fronts.py", "curvature_fronts")
    roster = fronts.bind(program)
    need(sorted(roster) == plan["specimens"] and
         all(len(cycles) == plan["expected_checkpoints_each"] for cycles in roster.values()),
         "registered chronological cohort")
    return fronts, roster


def solve(plan, freeze_pin):
    fronts, roster = source_profiles(plan)
    bands = existing_module(Path(plan["parent_freeze"]).parent / "bands.py", "curvature_band_projection")
    parent = read(OWNER / plan["parent_result"])
    edges = tuple(map(Q, plan["band_edges_mm"]))
    span = edges[-1] - edges[0]
    need([edges[1]-edges[0], edges[2]-edges[1], edges[3]-edges[2]] == [span/4, span/2, span/4] and
         span > 0, "equal outer quarters and centered middle half")
    radii = {tag: Q(radius) for tag, radius in plan["shift_radii_mm"].items()}
    budgets = list(map(Q, plan["illustrative_bow_budgets_mm"]))
    maximum_radius = max(radii.values())
    result = {}
    count = 0
    for name, records in sorted(roster.items()):
        cycles = sorted(records)
        projections = []
        for cycle in cycles:
            curve = fronts.read(records[cycle], name == "DEM_02")
            count += len(curve.positions)
            projection, _ = bands.project(curve, edges, maximum_radius)
            projections.append(projection)
        roles = {}
        for tag, radius in radii.items():
            extrema = []
            for projection in projections:
                options = [(projection.at(x), x) for x in projection.candidates(-radius, radius)]
                extrema.append((min(options), max(options)))
            pairs = [pair_record(cycles, extrema, i, j, span, budgets)
                     for i, j in combinations(range(len(cycles)), 2)]
            intervals = {tuple(pair["cycles"]): pair["budgets"]["0"]["interval_mm2"] for pair in pairs}
            for row in parent["specimens"][name]["pairs"]:
                arm = row["shift_arms"][tag]
                need(intervals[tuple(row["cycles"])] == [Q(arm["lower"][0]), Q(arm["upper"][0])],
                     "zero-bow parent parity")
            roles[tag] = {"checkpoints": [{"cycle": c, "minimum": lo, "maximum": hi}
                                         for c, (lo, hi) in zip(cycles, extrema, strict=True)],
                          "pairs": pairs,
                          "history_models": {key: history_bound(cycles, extrema, key, span)
                                             for key in plan["history_models"]}}
        result[name] = roles
    need(count == plan["expected_coordinate_rows"], "frozen measured-coordinate denominator")
    return {"study": plan["study"], "freeze_sha256": freeze_pin, "coordinate_rows": count,
            "interior_span_mm": span, "curvature_kernel_integral_mm3": span**3/32,
            "single_image_contrast_error_mm2_per_mm_bow": span/4,
            "specimens": result}


def attempt_record(plan, freeze_pin):
    return {"study": plan["study"], "freeze_sha256": freeze_pin, "status": "exclusive_first_capture"}


def replay_input(plan, freeze_pin, study_pin):
    verify_freeze(plan, freeze_pin)
    need(ATTEMPT.read_bytes() == encode(attempt_record(plan, freeze_pin)), "first attempt")
    need(digest(STUDY) == study_pin, "study pin")
    return read(STUDY)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    if args.action == "seal":
        need(not ATTEMPT.exists() and not STUDY.exists(), "study version already claimed")
        claim(FREEZE, freeze_record(plan))
        print(digest(FREEZE))
    elif args.action == "capture":
        verify_freeze(plan, args.freeze_sha256)
        need(not STUDY.exists(), "study version already captured")
        ATTEMPT.parent.mkdir(exist_ok=True)
        claim(ATTEMPT, attempt_record(plan, args.freeze_sha256))
        claim(STUDY, solve(plan, args.freeze_sha256))
        print(digest(STUDY))
    else:
        replay_input(plan, args.freeze_sha256, args.study_sha256)
        need(STUDY.read_bytes() == encode(solve(plan, args.freeze_sha256)), "byte-identical replay")
        print(args.study_sha256)


if __name__ == "__main__":
    main()
