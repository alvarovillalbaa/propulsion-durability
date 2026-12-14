"""Bind GFRP evidence and capture exact equivalent-drive ranges."""

import argparse
from fractions import Fraction as Q
from pathlib import Path
import sys

from drive import compare, envelope_cells


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("gfrp-spatial-growth-v1")
METHOD = ("README.md", "protocol.json", "drive.py", "run_drive.py", "audit_drive.py", "tests/test_drive.py")
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"

sys.path.insert(0, str(PARENT))
import run_spatial as spatial
from run_spatial import claim, digest, encode, need, read


def bind():
    plan = read(HERE / "protocol.json")
    receipt_path = OWNER / "docs/results/2026/11-27/gfrp-spatial-growth-verification.json"
    need(digest(receipt_path) == plan["spatial_receipt_sha256"]
         and digest(spatial.RECEIPT) == plan["bridge_receipt_sha256"], "pinned spatial and bridge evidence")
    receipt = read(receipt_path)
    need(receipt["status"] == "PASS" and all(digest(OWNER / f) == h for f, h in receipt["files_sha256"].items()),
         "unchanged parent measurements")
    _, bridge, fronts, prior, frozen = spatial.bind()
    evidence = spatial.recorded(spatial.admit(frozen, receipt["freeze_sha256"]),
                                receipt["files_sha256"][str((PARENT / "results/study.json").relative_to(OWNER))])
    _, coupon_plan, coupon, tapes, _, _ = spatial.parent.bind()
    width = Q(coupon_plan["energy_bin_width_J_m2"])
    offset = Q(coupon_plan["energy_min_J_m2"])
    rates = {}
    for name in tapes:
        records = coupon["coupons"][name]["bins"]
        rates[name] = {offset + (i + Q(1, 2))*width: Q(records[i]["median_rate_mm_per_cycle"])
                       for i in coupon["cohort_bins"] if records[i]["median_rate_mm_per_cycle"] is not None}
    centers = tuple(map(Q, prior["inverse_supported_bin_centers_J_m2"]))
    need(len(rates) == 5 and centers == tuple(sorted(g for g in next(iter(rates.values()))
                                                    if all(track.get(g, 0) > 0 for track in rates.values()))),
         "inherited positive measured support")
    freeze = {"study": plan["study"], "spatial_receipt_sha256": plan["spatial_receipt_sha256"],
              "bridge_receipt_sha256": plan["bridge_receipt_sha256"],
              "files_sha256": {p: digest(HERE / p) for p in METHOD}}
    source = {"plan": coupon_plan, "coupon": coupon, "tapes": tapes, "width": width, "rates": rates, "centers": centers}
    return plan, bridge, source, fronts, prior, evidence, freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned strip-drive freeze")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    need(read(OUT / "first-attempt.json") == marker, "exclusive strip-drive capture")
    need(digest(path) == pin, "externally pinned strip-drive result")
    return read(path)


def compute(plan, bridge, source, _fronts, prior, evidence, pin):
    cells = list(envelope_cells(source["centers"], source["rates"], source["width"]))
    result = {}
    admitted = 0
    pooled = {}
    for name, specimen in evidence["specimens"].items():
        cards, eligible = [], []
        for row, earlier in zip(specimen["intervals"], prior["specimens"][name]["intervals"], strict=True):
            intervals = row["cycles"]
            start, end = intervals
            need(intervals == earlier["cycles"], "matched observed cycles")
            growth = row["growth_mm"]["strip"]
            bounds = tuple(Q(growth[side]) / (end-start) for side in ("minimum", "maximum"))
            supported = earlier["both_observed_strips_before_edge"]
            card = {"cycles": intervals, "observed_rate_range_mm_per_cycle": bounds,
                    "both_observed_strips_before_edge": supported,
                    "center_drive_J_m2": earlier["equivalent_drive_J_m2"] if supported else None,
                    "strip_comparison": compare(cells, bounds) if supported else None}
            if supported:
                eligible.append(card)
                admitted += 1
            cards.append(card)
        if len(eligible) > 1:
            bounds = (min(row["observed_rate_range_mm_per_cycle"][0] for row in eligible),
                      max(row["observed_rate_range_mm_per_cycle"][1] for row in eligible))
            pooled[name] = {"cycles": [card["cycles"] for card in eligible],
                            "observed_rate_range_mm_per_cycle": bounds, **compare(cells, bounds)}
        result[name] = cards
    need(admitted == 3 and set(pooled) == {"DEM_04"}, "complete pre-edge and joint cohort")
    return {"study": plan["study"], "freeze_sha256": pin,
            "coupon_centers_J_m2": source["centers"], "nominal_strip_mm": bridge["reinforcement_transverse_strip_mm"],
            "specimens": result, "joint_pre_edge": pooled}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    *inputs, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh strip-drive protocol")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    result = compute(*inputs, args.freeze_sha256)
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, result)
    else:
        need(path.read_bytes() == encode(result), "byte-identical strip-drive replay")
    print(digest(path))


if __name__ == "__main__":
    main()
