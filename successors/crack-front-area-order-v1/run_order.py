"""Freeze and replay pointwise-order area bounds on the placement study roster."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
from itertools import pairwise
import json
from pathlib import Path
import sys

from ordered_area import aggregate, fixed

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("crack-front-area-placement-v1")
PLACEMENT = OWNER / "docs/results/2026/11-26/crack-front-area-placement-verification.json"
ORDER = OWNER / "docs/results/2026/11-25/crack-front-order-verification.json"
FILES = ("README.md", "protocol.json", "ordered_area.py", "run_order.py", "audit_order.py", "tests/test_order.py")

sys.path.insert(0, str(PARENT))
import run_placement as parent
from placement_area import score_group
from run_placement import digest, encode, need, read
sys.path.pop(0)


def bind(plan):
    need(digest(PLACEMENT) == plan["placement_receipt_sha256"] and digest(ORDER) == plan["order_receipt_sha256"],
         "pinned placement and pointwise-order receipts")
    old, source_order = read(PLACEMENT), read(ORDER)
    need(old["status"] == source_order["status"] == "PASS" and
         old["source"]["dataset_doi"] == source_order["dataset_doi"] == plan["dataset_doi"], "same GFRP archive")
    for name, pin in old["files_sha256"].items():
        need(digest(OWNER / name) == pin, f"unchanged placement result {name}")
    for name, pin in read(PARENT / "freeze.json")["files_sha256"].items():
        need(digest(PARENT / name) == pin, f"unchanged placement method {name}")
    for name in ("freeze", "first_attempt", "result"):
        row = source_order[name]
        need(digest(OWNER / row["path"]) == row["sha256"], f"unchanged source order {name}")
    design = read(PARENT / "protocol.json")
    return design, parent.bind(design), read(PARENT / "results/study.json")


def project(sites, width, fit, noise, before, after, points):
    from area import area_interval

    result = {}
    for tag in ("known_positions", "shared"):
        if tag not in points:
            continue
        cards = [fixed(tuple(x + u for x in sites), before, tuple(x + v for x in sites), after,
                       width, fit, noise, area_interval) for u, v in points[tag]]
        result[tag] = aggregate(cards)
    return result


def counts(rows, target, arms):
    output = {}
    for label in arms:
        cases = [row["intervals_mm2"][label] for row in rows if label in row["intervals_mm2"]]
        statuses = Counter(card["status"] for card in cases)
        old = [card["uncoupled"] for card in cases if card["uncoupled"] is not None]
        clipped = [(max(Q(0), a), b) for a, b in old if b >= 0]
        ordered = [card for card in cases if card["ordered"] is not None]
        new = [card["ordered"] for card in ordered]
        gains = [card["ordered"][0] - max(Q(0), card["uncoupled"][0]) for card in ordered]
        covers = lambda intervals: sum(a <= target <= b for a, b in intervals)
        output[label] = {"admitted": len(cases), "nonadmitted": len(rows) - len(cases), "statuses": statuses,
            "uncoupled_bounded": len(old), "uncoupled_covered": covers(old),
            "uncoupled_width_sum_mm2": sum(b - a for a, b in old), "total_nonnegative_bounded": len(clipped),
            "total_nonnegative_covered": covers(clipped), "ordered_covered": covers(new),
            "ordered_width_sum_mm2": sum(b - a for a, b in new),
            "ordered_positive_lower": sum(a > 0 for a, _ in new),
            "matched_total_positive_lower": sum(card["uncoupled"][0] > 0 for card in ordered),
            "strict_lower_lifts": sum(g > 0 for g in gains), "lower_lift_sum_mm2": sum(gains)}
    return output


def primary(folds, radius, arms):
    rows = folds["40_to_50_Nm"]["adjacent"]
    cards = {}
    for arm in arms:
        groups = [row["radii_mm"][radius]["arms"][arm] for row in rows]
        count = sum(g["admitted"] for g in groups)
        valid = sum(g["statuses"].get("bounded", 0) for g in groups)
        covered = sum(g["ordered_covered"] for g in groups)
        cards[arm] = {"admitted": count, "bounded": valid, "covered": covered,
            "mean_lower_lift_mm2": Q(sum(g["lower_lift_sum_mm2"] for g in groups)) / valid if valid else None,
            "strict_lower_lifts": sum(g["strict_lower_lifts"] for g in groups),
            "positive_total_only": sum(g["matched_total_positive_lower"] for g in groups),
            "positive_pointwise_order": sum(g["ordered_positive_lower"] for g in groups)}
    passed = (all(c["admitted"] == c["covered"] > 0 for c in cards.values()) and cards["shared"]["mean_lower_lift_mm2"] > 0)
    return {"radius_mm": radius, "arms": cards, "criterion_met": passed}


def analyze(plan, source, pin):
    design, ((api, (protocol, benchmark, _), area), pairing), prior = source
    width = Q(design["span_mm"])
    frames, n = api.read_archive(protocol, benchmark, width)
    output = {}
    for name, fold in area["folds"].items():
        layout = fold["designs"]["area_fit_center_sites"]
        sites, fit = (tuple(map(Q, layout[k])) for k in ("sites_mm", "fit_rise_fall_diameter"))
        ids = [tuple(x["target"]) for x in layout["by_axial_error"][design["axial_error_mm"]]["cases"]]
        old, paired = prior["folds"][name], pairing["folds"][name]
        rows = []
        for (a, b), base, compat in zip([*pairwise(ids), (ids[0], ids[-1])],
                [*old["adjacent"], old["first_to_last"]], [*paired["adjacent"], paired["first_to_last"]], strict=True):
            before, after = frames[a][0], frames[b][0]
            controls = sorted(set(before.positions) | set(after.positions))
            min_advance = min(after.at(x) - before.at(x) for x in controls)
            truth = frames[b][1] - frames[a][1]
            need(base["earlier"] == list(a) and base["later"] == list(b) and truth == Q(base["true_change_mm2"]) and
                 min_advance > 0, "same ordered source pair and projected source area")
            radii = {}
            for radius in design["radii_mm"]:
                group = score_group((before, after), sites, width, fit, radius, design, project)
                rolls = counts(group["rows"], truth, plan["arms"])
                nominal = group["nominal"]["intervals_mm2"]
                for label, card in rolls.items():
                    prior_case = base["radii_mm"][radius]
                    v = prior_case["nominal_intervals_mm2"][label]
                    prior_stats = prior_case["summary"][label]
                    need(nominal[label]["uncoupled"] == (None if v is None else tuple(map(Q, v))) and
                         card["admitted"] == prior_stats["admitted"] and card["uncoupled_bounded"] == prior_stats["bounded"] and
                         card["uncoupled_covered"] == prior_stats["covered"] and card["uncoupled_width_sum_mm2"] == Q(prior_stats["width_sum_mm2"]),
                         "exact uncoupled parity with placement")
                    if all(compat["front_members"]):
                        need(card["ordered_covered"] == card["admitted"], "shape-compatible ordered source remains covered")
                radii[radius] = {"arms": rolls, "nominal": nominal, "scenarios": len(group["rows"]),
                                "scenarios_sha256": sha256(encode(group["rows"])).hexdigest()}
            rows.append({"earlier": a, "later": b, "front_members": compat["front_members"],
                         "source_minimum_advance_mm": min_advance, "true_change_mm2": truth, "radii_mm": radii})
        output[name] = {"adjacent": rows[:-1], "first_to_last": rows[-1]}
    return {"version": plan["version"], "freeze_sha256": pin, "source_rows": n, "folds": output,
            "primary": primary(output, design["primary_radius_mm"], plan["arms"])}


def manifest(plan):
    return {"version": plan["version"], "before_first_ordered_area_scores": True,
            "files_sha256": {name: digest(HERE / name) for name in FILES}}


def frozen(plan, pin):
    path = HERE / "freeze.json"
    need(pin == digest(path) and read(path) == manifest(plan), "external pin and unchanged ordered area method")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    source = bind(plan)

    def save(path, value):
        body = encode(value)
        if args.action == "replay":
            need(path.read_bytes() == body, f"exact replay {path.name}")
        else:
            with path.open("xb") as file:
                file.write(body)

    if args.action == "freeze":
        save(HERE / "freeze.json", manifest(plan))
        print(digest(HERE / "freeze.json"))
        return
    pin = args.freeze_sha256
    frozen(plan, pin)
    path = HERE / "results"
    if args.action == "capture":
        path.mkdir()
    save(path / "first-attempt.json", {"exclusive": True, "freeze_sha256": pin})
    payload = analyze(plan, source, pin)
    save(path / "study.json", payload)
    print(json.dumps({"status": "PASS", "criterion_met": payload["primary"]["criterion_met"], "study_sha256": digest(path / "study.json")}))


if __name__ == "__main__":
    main()
