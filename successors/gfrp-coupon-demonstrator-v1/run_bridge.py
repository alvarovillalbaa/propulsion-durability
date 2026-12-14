"""Bind measured coupon rates and demonstrator fronts for the frozen comparison."""

import argparse
from fractions import Fraction as Q
from itertools import pairwise
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
COUPON = HERE.with_name("gfrp-coupon-transfer-v1")
CURVES = HERE.with_name("benchmark-crack-front-v1")
sys.path.insert(0, str(COUPON))
from run_coupon import claim, digest, encode, need, read
sys.path.insert(0, str(CURVES))
import fronts
from transfer import displacement_allowance, energy_sensitivity, equivalent_drive, near_drive

RECEIPT = OWNER / "docs/results/2026/11-27/gfrp-coupon-transfer-verification.json"
FRONT_RECEIPT = OWNER / "docs/results/2026/11-25/benchmark-crack-front-verification.json"
PAPER = HERE / "source/carreras-et-al-2023.pdf"
OUT = HERE / "results"
FREEZE = HERE / "freeze.json"
METHOD = ("README.md", "protocol.json", "transfer.py", "run_bridge.py", "audit_bridge.py", "tests/test_bridge.py")


def bind():
    plan = read(HERE / "protocol.json")
    need(digest(RECEIPT) == plan["coupon_receipt_sha256"] and digest(FRONT_RECEIPT) == plan["front_receipt_sha256"]
         and digest(PAPER) == plan["paper_sha256"], "pinned paper and two source receipts")
    receipt, front_receipt = read(RECEIPT), read(FRONT_RECEIPT)
    need(receipt["status"] == front_receipt["status"] == "PASS"
         and all(digest(OWNER / p) == h for p, h in receipt["files_sha256"].items()), "unaltered accepted coupon evidence")
    coupon_study = read(COUPON.with_name(COUPON.name + ".0.1") / "results/study.json")
    old = read(COUPON / "protocol.json")
    prior = read(CURVES / "protocol.json")
    marker = CURVES / "freeze.json"
    need(front_receipt["freeze_sha256"] == digest(marker) and
         all(digest(CURVES / p) == h for p, h in read(marker)["files_sha256"].items()),
         "unchanged front intake methods")
    corpus = fronts.bind(prior)
    names = {n: COUPON / "source" / f"{n}.txt" for n in old["specimens"]}
    selected = {n: {i: corpus[n][i] for i in cycles} for n, cycles in plan["specimens"].items()}
    freeze = {"study": plan["study"], "coupon_receipt_sha256": plan["coupon_receipt_sha256"],
              "front_receipt_sha256": plan["front_receipt_sha256"], "paper_sha256": plan["paper_sha256"],
              "files_sha256": {p: digest(HERE / p) for p in METHOD}}
    return plan, old, coupon_study, names, selected, freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned coupon-demonstrator method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    need(read(OUT / "first-attempt.json") == marker, "original coupon-demonstrator capture")
    path = OUT / "study.json"
    need(digest(path) == pin, "externally pinned coupon-demonstrator outcome")
    return read(path)


def tape(path, factor):
    rows = []
    with path.open(encoding="ascii") as f:
        need(next(f).strip() == "cycles;crack length [mm];dadN [mm/cycle];G (plane stress) [N/mm]",
             "literal coupon rate and energy units")
        for line in f:
            _, _, rate, release, tail = line.split(";")
            need(not tail.strip(), "original terminal separator")
            rows.append((Q(release.strip()) * factor, Q(rate.strip())))
    return rows


def evaluate(plan, earlier, study, names, selected, pin):
    factor = (1 - Q(earlier["poisson_ratio"])**2) * 1000
    tapes = {n: tape(p, factor) for n, p in names.items()}
    need(all(len(rows) == study["coupons"][n]["raw_rows"] for n, rows in tapes.items()),
         "same complete coupon tapes")
    drives = {}
    for label, query in (("reported", Q(plan["reported_unreinforced_G_J_m2"])),
                         ("equation_2_symmetric_product", energy_sensitivity(plan))):
        drives[label] = near_drive(tapes, query, Q(plan["coupon_halfwidth_J_m2"]), plan["minimum_near_drive_rows_per_coupon"])
    width = Q(earlier["energy_bin_width_J_m2"])
    edges = {i: Q(earlier["energy_min_J_m2"]) + width * (i + Q(1, 2)) for i in study["cohort_bins"]}
    rates = {n: {edges[i]: Q(study["coupons"][n]["bins"][i]["median_rate_mm_per_cycle"]) for i in edges} for n in names}
    centers = [g for g in edges.values() if all(curve[g] > 0 for curve in rates.values())]
    a, b = map(Q, plan["reinforcement_transverse_strip_mm"])
    mid = Q(plan["center_transverse_mm"])
    limit = Q(plan["reinforcement_front_extension_mm"])
    cards = {}
    for specimen, original in selected.items():
        observed = {}
        for cycle, path in original.items():
            curve = fronts.read(path, False)
            strip = fronts.crop(curve, a, b)
            observed[str(cycle)] = {"center_mm": curve.at(mid), "strip_max_mm": max(strip.extension),
                                    "source_rows": len(curve.positions)}
        comparisons = []
        for t, u in pairwise(original):
            start, end = observed[str(t)], observed[str(u)]
            span = u - t
            growth = end["center_mm"] - start["center_mm"]
            rate = growth / span
            pre = max(start["strip_max_mm"], end["strip_max_mm"]) < limit
            tests = {key: displacement_allowance(growth, span, band) if pre and band is not None else None
                     for key, drive in drives.items() for band in (drive["rate_range_mm_per_cycle"],)}
            comparisons.append({"cycles": [t, u], "elapsed_cycles": span, "center_growth_mm": growth,
                                "center_secant_mm_per_cycle": rate, "both_observed_strips_before_edge": pre,
                                "constant_drive_comparisons": tests, "equivalent_drive_J_m2": equivalent_drive(rate, rates, centers, width)})
        cards[specimen] = {"fronts": observed, "intervals": comparisons}
    return {"study": plan["study"], "freeze_sha256": pin, "driving_force_references": drives,
            "inverse_supported_bin_centers_J_m2": centers, "specimens": cards}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    *bound, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh coupon-demonstrator version")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    result = evaluate(*bound, args.freeze_sha256)
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, result)
    else:
        need(path.read_bytes() == encode(result), "byte-identical coupon-demonstrator replay")
    print(digest(path))


if __name__ == "__main__":
    main()
