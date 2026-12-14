"""Freeze and replay the coupled transverse-shift sensitivity."""

import argparse
from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
DRIFT = HERE.with_name("crack-front-bow-drift-v1")
sys.path.insert(0, str(DRIFT / "continuous-v1"))
import run_continuous as upstream
from run_drift import OWNER, claim, digest, encode, need, read
from span import Ranges, bound, clipped

CURVATURE = upstream.parent.strength.curvature
METHOD = ("README.md", "protocol.json", "span.py", "run_span.py", "audit_span.py", "tests/test_span.py")
FREEZE = HERE / "freeze.json"
RESULT = HERE / "results"
RECEIPT = "docs/results/2026/11-27/crack-front-bow-drift-verification.json"


def bind():
    plan = read(HERE / "protocol.json")
    pin = plan["parent_receipt_sha256"]
    CURVATURE.check_files({RECEIPT: pin})
    receipt = read(OWNER / RECEIPT)
    need(receipt["status"] == "PASS", "accepted axial drift parent")
    CURVATURE.check_files(receipt["files_sha256"])
    full, settings, curvature, parent, meta = upstream.bind()
    prefix = str((DRIFT / "continuous-v1").relative_to(OWNER))
    original = receipt["files_sha256"]
    attempt = upstream.admit(full, meta, original[prefix + "/freeze.json"])
    need(receipt["studies"] == [settings["study"], full["study"]]
         and read(DRIFT / "continuous-v1/results/first-attempt.json") == attempt,
         "continuous proof and original study")
    cplan = read(CURVATURE.HERE / "protocol.json")
    need(Q(plan["absolute_transverse_radius_mm"]) == Q(cplan["shift_radii_mm"]["independent"])
         and set(plan["axial_bow_drift_mm_per_100000_cycles"]) <= set(settings["maximum_drift_mm_per_cycle_scale"]),
         "matching domains and parent drift samples")
    method = {name: digest(HERE / name) for name in METHOD}
    freeze = {"study": plan["study"], "before_first_transverse_span": True,
              "files_sha256": method, "parent_receipt_sha256": pin}
    return plan, cplan, settings, curvature, parent, freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned transverse method")
    return {"study": freeze["study"], "freeze_sha256": pin, "status": "exclusive_first_capture"}


def recorded(marker, study_pin):
    path = RESULT / "study.json"
    need(read(RESULT / "first-attempt.json") == marker, "original transverse attempt")
    need(digest(path) == study_pin, "externally pinned transverse outcome")
    return read(path)


def evaluate_at(projected, positions, allowance, bow, drift, residual, radius, left, right, *, witness):
    domain = clipped(left, right, residual, radius)
    extrema = [projection.extrema(*domain) for projection in projected]
    intervals = [(low[0], high[0]) for low, high in extrema]
    result = upstream.solve_pivots(intervals, positions, allowance, bow, drift=drift)
    value = result["minimum"]
    if witness:
        pivot = result["attaining_pivot"]
        chosen = result["pivots"][pivot]
        return {"center_mm": left, "rate": value, "pivot": pivot,
                "shift_brackets_mm": [sorted((low[1], high[1])) for low, high in extrema],
                "corrected_contrast_mm2": chosen["contrast_mm2"],
                "bow_contribution_mm2": chosen["bow_contribution_mm2"]}
    return {"center_domain_mm": [left, right], "lower": value,
            "pivot_cycles": [row["cycle"] for row in result["pivots"]] if value > 0 else []}


def calculate(plan, cplan, settings, curvature, parent, pin):
    radius = Q(plan["absolute_transverse_radius_mm"])
    tolerance = Q(plan["target_rate_enclosure_mm2_per_100000_cycles"])
    bow = Q(settings["absolute_bow_limit_mm"])
    scale = settings["cycle_scale"]
    allowance = Q(curvature["single_image_contrast_error_mm2_per_mm_bow"])
    fronts, roster = CURVATURE.source_profiles(cplan)
    bands = CURVATURE.existing_module(Path(cplan["parent_freeze"]).parent / "bands.py", "span_bands")
    edges = tuple(map(Q, cplan["band_edges_mm"]))
    cohorts = {}
    for name, records in sorted(roster.items()):
        cycles = sorted(records)
        positions = [Q(c - cycles[0], scale) for c in cycles]
        projected = [Ranges(bands.project(fronts.read(records[c], name == "DEM_02"), edges, radius)[0], radius)
                     for c in cycles]
        old = parent["specimens"][name]
        arms = {}
        for drift_label in plan["axial_bow_drift_mm_per_100000_cycles"]:
            drift = None if drift_label == "independent" else Q(drift_label)
            reference = Q(old["independent"]["at_drift"][drift_label]["minimum"])
            nominal = Q(old["nominal"]["at_drift"][drift_label]["minimum"])
            arms[drift_label] = {}
            for label in plan["residual_transverse_radius_mm"]:
                residual = Q(label)

                def solve(left, right, *, witness):
                    return evaluate_at(projected, positions, allowance, bow, drift, residual,
                                       radius, left, right, witness=witness)

                card = bound(radius, tolerance, plan["maximum_bisections_per_case"], solve, reference)
                need(reference <= card["lower"] <= card["upper"] <= nominal, "prior shift-arm containment")
                need(residual != radius or card["lower"] == card["upper"] == reference,
                     "independent transverse parent parity")
                arms[drift_label][label] = card
        cohorts[name] = {"cycles": cycles, "arms": arms}
    return {"study": plan["study"], "freeze_sha256": pin, "cycle_scale": scale,
            "one_image_bow_contrast_mm2_per_mm": allowance, "specimens": cohorts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    plan, cplan, settings, curvature, parent, freeze = bind()
    if args.action == "seal":
        need(not RESULT.exists(), "transverse version already attempted")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    path = RESULT / "study.json"
    if args.action == "capture":
        RESULT.mkdir()
        claim(RESULT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    outcome = calculate(plan, cplan, settings, curvature, parent, args.freeze_sha256)
    if args.action == "capture":
        claim(path, outcome)
    else:
        need(path.read_bytes() == encode(outcome), "byte-identical transverse replay")
    print(digest(path))


if __name__ == "__main__":
    main()
