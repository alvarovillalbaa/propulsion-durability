"""Freeze and replay the lateral travel and rate threshold calculation."""

import argparse
from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PARENT = HERE.with_name("crack-front-monotone-lateral-v1")
sys.path.insert(0, str(PARENT))
import run_monotone as parent
from run_monotone import CURVATURE, OWNER, claim, digest, encode, need, read
from speed import extend_extremizer, first_possible, pair_extrema, valley

RECEIPT = "docs/results/2026/11-27/crack-front-monotone-lateral-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "speed.py", "run_speed.py", "audit_speed.py", "tests/test_speed.py")


def bind():
    plan = read(HERE / "protocol.json")
    pin = plan["parent_receipt_sha256"]
    CURVATURE.check_files({RECEIPT: pin})
    receipt = read(OWNER / RECEIPT)
    need(receipt["status"] == "PASS", "accepted prior variable-rate comparison")
    files = receipt["files_sha256"]
    CURVATURE.check_files(files)
    old, scope, design, settings, geometry, _, parent_freeze = parent.bind()
    marker = parent.admit(parent_freeze, receipt["freeze_sha256"])
    previous = str((PARENT / "results/study.json").relative_to(OWNER))
    prior = parent.recorded(marker, files[previous])
    need(receipt["study"] == prior["study"] == old["study"] and plan["specimen"] == prior["specimen"]
         and old["travel_caps_mm"] == ["2", "10"] and plan["initial_pair_travel_upper_mm"] == "2",
         "same archived case and nested previous travel budgets")
    freeze = {"study": plan["study"], "before_first_rate_threshold": True, "parent_receipt_sha256": pin,
              "parent_study_sha256": files[previous], "files_sha256": {name: digest(HERE / name) for name in METHOD}}
    return plan, scope, design, settings, geometry, prior, freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned lateral rate method")
    return {"study": freeze["study"], "freeze_sha256": pin, "status": "exclusive_first_capture"}


def recorded(marker, pin):
    need(read(OUT / "first-attempt.json") == marker, "original lateral rate attempt")
    path = OUT / "study.json"
    need(digest(path) == pin, "externally pinned lateral rate outcome")
    return read(path)


def calculate(plan, scope, design, settings, geometry, prior, pin):
    radius = Q(scope["absolute_transverse_radius_mm"])
    specimen = plan["specimen"]
    source, roster = CURVATURE.source_profiles(design)
    dates = sorted(roster[specimen])
    need(dates == prior["cycles"] and len(dates) == 8, "same eight observation cycles")
    a, b = (dates.index(c) for c in plan["forced_advance_cycles"])
    i, j = (dates.index(c) for c in plan["binding_pair_cycles"])
    need(a + 1 == b == i == j - 1, "consecutive advance and fall pair")
    elapsed = dates[j] - dates[i]
    unit = plan["rate_cycle_unit"]
    bands = CURVATURE.existing_module(Path(design["parent_freeze"]).parent / "bands.py", "rate_threshold_bands")
    edges = tuple(map(Q, design["band_edges_mm"]))
    fronts = [bands.project(source.read(roster[specimen][c], specimen == "DEM_02"), edges, radius)[0] for c in dates]
    advance = pair_extrema((fronts[a], fronts[b]), radius, 2 * radius)
    need(all(r[0][0] > 0 for r in advance.values()), "strict advance over all independently bounded shifts")
    tolerance = Q(plan["pair_travel_resolution_mm"])
    cap = Q(plan["initial_pair_travel_upper_mm"])
    lo, excluded, hi, upper = first_possible(lambda w: pair_extrema((fronts[i], fronts[j]), radius, w), Q(0), cap, tolerance)
    times = list(map(Q, dates))
    witness = extend_extremizer(fronts, times, i, j, upper, unit)
    witness_source = "pair extremum extension"
    if witness is None:
        old = prior["results"][str(cap)]["decreasing"]["local_rate_arms"]["unbounded"]["witness"]
        witness = valley(fronts, times, tuple(map(Q, old["shifts_mm"])), unit)
        witness_source = "inherited unrestricted witness"
    need(witness is not None and lo < witness["absolute_variation_mm"] <= cap
         and witness["peak_rate_mm_per_cycle_unit"] > lo * unit / elapsed, "complete nonreversal path above both exclusions")
    travel_width = witness["absolute_variation_mm"] - lo
    rate_width = witness["peak_rate_mm_per_cycle_unit"] - lo * unit / elapsed
    return {"study": plan["study"], "freeze_sha256": pin, "specimen": specimen, "cycles": dates,
            "rate_cycle_unit": unit, "absolute_shift_radius_mm": radius,
            "inherited_absolute_bow_limit_mm": Q(settings["absolute_bow_limit_mm"]),
            "forced_advance": {"cycles": plan["forced_advance_cycles"], "travel_cap_mm": 2 * radius, "extrema": advance},
            "critical_pair": {"cycles": plan["binding_pair_cycles"], "first_nonnegative_travel_bracket_mm": [lo, hi],
                              "lower_cap_extrema": excluded, "upper_cap_extrema": upper},
            "minimum_total_variation_enclosure_mm": [lo, witness["absolute_variation_mm"]],
            "minimum_peak_rate_enclosure_mm_per_cycle_unit": [lo * unit / elapsed, witness["peak_rate_mm_per_cycle_unit"]],
            "meets_resolution": travel_width <= tolerance and rate_width <= tolerance * unit / elapsed,
            "witness_source": witness_source, "witness": witness}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    *inputs, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh lateral-rate threshold version")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    study = calculate(*inputs, args.freeze_sha256)
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, study)
    else:
        need(path.read_bytes() == encode(study), "byte-identical lateral rate replay")
    print(digest(path))


if __name__ == "__main__":
    main()
