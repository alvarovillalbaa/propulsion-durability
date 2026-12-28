"""Capture and replay a coverage certificate for the CM-200 donor interior."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
import importlib.util
from itertools import product
import json
from pathlib import Path

from cover import Certificate, search, split

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
CLOCK = OWNER / "successors/delamination-history-clock-v1"
CORNERS = OWNER / "successors/delamination-donor-corners-v1"
CORNERS_RESULT = OWNER / "successors/delamination-donor-corners-v1.0.1/results/study.json"
JOINT = OWNER / "successors/delamination-history-clock-joint-v1"


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encoded(data):
    return (json.dumps(data, sort_keys=True, separators=(",", ":"), default=str) + "\n").encode()


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def previous_controls(certificate, plan):
    prior = load(CORNERS_RESULT)
    assert prior["status"] == "PASS"
    fold = next(row for row in prior["folds"] if row["donors"] == [plan["donor"]])
    original_counts = Counter()
    for values in product(*(edge if edge[0] != edge[1] else edge[:1] for edge in certificate.donor)):
        fit = certificate.fit(values)
        box = tuple((value * certificate.scale, value * certificate.scale) for value in values[1:])
        explained = {}
        for m in certificate.models:
            moment = sum(x * y for x, y in zip(m.covariance, values[1:], strict=True))
            explained[m.horizon] = moment**2 / m.variance
        expected = max(explained, key=lambda H: (explained[H], -H))
        model = next(row for row in certificate.models if row.horizon == expected)
        assert expected == fit.horizon
        assert model.steady.range(box)[0] == fit.steady and model.transient.range(box)[0] == fit.transient
        original_counts[str(expected)] += 1
    assert sum(original_counts.values()) == fold["corners"] and original_counts == fold["selected_horizons"]
    reference = fold["targets"][plan["target"]]["joint_target"]["upper"]
    donor = certificate.parent.corner_ordinates([certificate.donor], reference["corner"])[0]
    fit = certificate.fit(donor)
    transfer = certificate.parent.Transfer(certificate.grid, certificate.target, 1, certificate.ratio)
    a, b = transfer.predictions(fit)
    target = list(map(Q, reference["attaining_ordinates_mm"]))
    assert all(lo <= value <= hi for value, (lo, hi) in zip(target, certificate.target, strict=True))
    z = certificate.parent.differences(target)
    achieved = sum(abs(x - t) - abs(y - t) for x, y, t in zip(a, b, z, strict=True)) / len(a)
    assert achieved == Q(reference["MAE_difference_mm"])
    assert certificate.joint.bounds(certificate.target, a, b)["upper"]["MAE_difference_mm"] == achieved
    return {
        "checked_corners": sum(original_counts.values()),
        "corner_horizons": dict(original_counts),
        "best_corner": {"donor_ordinates_mm": donor, "target_ordinates_mm": target,
                        "horizon_cycles": fit.horizon, "difference_mm": achieved},
    }


def audit_cover(certificate, tree):
    counts = Counter()
    greatest = None
    worst_cell = None

    def visit(box, node, depth):
        nonlocal greatest, worst_cell
        counts["max_depth"] = max(counts["max_depth"], depth)
        if node is None:
            counts["leaves"] += 1
            bounds = certificate.bounds(box, audit=True)
            assert bounds == certificate.bounds(box)
            counts["eligible_horizon_bounds"] += len(bounds)
            counts["discarded_horizons"] += len(certificate.models) - len(bounds)
            counts["joint_target_bounds"] += sum(kind == "joint" for _, _, kind in bounds)
            upper = max(value for _, value, _ in bounds)
            counts["above_threshold_leaves"] += upper > certificate.threshold
            if greatest is None or upper > greatest:
                greatest, worst_cell = upper, {"donor_box": box, "horizon_bounds": bounds}
            return
        counts["splits"] += 1
        axis, left, right = node
        a, b = split(box, axis)
        visit(a, left, depth + 1)
        visit(b, right, depth + 1)

    visit(certificate.root, tree, 0)
    assert counts["leaves"] == counts["splits"] + 1
    return dict(counts), greatest, worst_cell


def calculate(plan, pin):
    original = load(CLOCK / "protocol.json")
    series = load(CLOCK / "results/readings.json")["series"]
    grid = original["grid_high_cycles"]
    donor, target = (tuple(tuple(map(Q, series[plan[k]][str(n)]["mm"])) for n in grid)
                     for k in ("donor", "target"))
    assert donor[0] == target[0] == (0, 0)
    assert len(set(b - a for a, b in zip(grid, grid[1:]))) == 1
    assert all(y[0] > x[1] for box in (donor, target) for x, y in zip(box, box[1:]))
    d, t = (original["figure"]["series"][plan[k]]["nominal_high_block_cycles"]
            for k in ("donor", "target"))
    assert 0 < t < d
    horizons = [d * count for count in original["candidate_decay_donor_blocks"]]
    assert len(horizons) == 5 and horizons == sorted(horizons)
    parent = module("donor_corner_model", CORNERS / "screen.py")
    joint = module("donor_joint_target", JOINT / "joint.py")
    c = Certificate(grid, donor, target, horizons, Q(t, d), plan, parent, joint)
    controls = previous_controls(c, plan)
    tree, witness, splits = search(c)
    counts, upper, worst = audit_cover(c, tree)
    lower = controls["best_corner"]["difference_mm"]
    if witness is not None:
        lower = max(lower, witness["MAE_difference_mm"])
    assert counts.get("splits", 0) == splits and upper >= lower
    classification = "unresolved"
    if upper < 0:
        classification = "uniformly_lower"
        assert witness is None
    elif witness is not None:
        classification = "attained_nonnegative"
    return {
        "status": "PASS", "version": plan["version"], "freeze_sha256": pin,
        "classification": classification, "donor": plan["donor"], "target": plan["target"],
        "maximum_difference_bound_mm": [lower, upper],
        "audit_counts": counts, "previous_controls": controls, "nonnegative_witness": witness,
        "donor_coordinate_scale_per_mm": c.scale, "root": c.root, "split_tree": tree,
        "largest_terminal_bound": worst, "positive_coefficient_lower_bounds": c.positivity,
        "longest_feature_as_intercept_and_shorter_multiplier": c.spanning_columns,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("capture", "replay"))
    parser.add_argument("--freeze-sha256", required=True)
    args = parser.parse_args()
    pin = args.freeze_sha256
    assert digest(HERE / "freeze.json") == pin
    freeze = load(HERE / "freeze.json")
    plan = load(HERE / "protocol.json")
    assert freeze["version"] == plan["version"] and freeze["before_first_continuous_certificate"]
    for base, files in ((HERE, freeze["files_sha256"]), (OWNER, plan["input_sha256"])):
        for path, expected in files.items():
            assert digest(base / path) == expected, path
    out = HERE / "results"
    if args.action == "capture":
        out.mkdir()
        with (out / "first-attempt.json").open("xb") as marker:
            marker.write(encoded({"exclusive": True, "freeze_sha256": pin}))
    payload = calculate(plan, pin)
    data = encoded(payload)
    result = out / "study.json"
    if args.action == "capture":
        with result.open("xb") as stream:
            stream.write(data)
    else:
        assert result.read_bytes() == data
    print(json.dumps({key: payload[key] for key in ("status", "classification", "audit_counts")} | {
        "study_sha256": digest(result), "freeze_sha256": pin,
        "maximum_difference_bound_mm": list(map(str, payload["maximum_difference_bound_mm"]))}))


if __name__ == "__main__":
    main()
