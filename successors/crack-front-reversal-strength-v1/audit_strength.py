"""Verify the exact envelopes by independent value propagation."""

import argparse
from fractions import Fraction as Q
from itertools import combinations, pairwise

from run_strength import encode, frozen_inputs, need, recorded_study


def propagate(box, times, pivot, margin, below=False):
    history = [None] * len(box)
    history[pivot] = box[pivot][0]
    for step in (-1, 1):
        value = (history[pivot], Q(0))
        for j in range(pivot + step, -1 if step == -1 else len(box), step):
            spacing = abs(times[j] - times[j - step])
            value = max((box[j][0], Q(0)), (value[0] - margin * spacing, value[1] + below * spacing))
            if value > (box[j][1], 0):
                return None
            history[j] = value[0]
    return history


def box_at(bounds, allowance, bow):
    return [(lo - allowance * bow, hi + allowance * bow) for lo, hi in bounds]


def certify(box, times, margin, pivot):
    need(margin >= 0, "nonnegative amplitude")
    history = propagate(box, times, pivot, margin)
    need(history is not None, "feasible expected pivot")
    if margin:
        need(propagate(box, times, pivot, margin, below=True) is None, "margin admits a strict decrease")
    return history


def audit_panel(rows, times, observed, allowance, domain, anchors, parent_zero):
    bounds = [(Q(row["minimum"][0]), Q(row["maximum"][0])) for row in rows]
    has_zero = (Q(0), Q(0))
    lines = {has_zero}
    for i, (lo, _) in enumerate(bounds):
        for j, (_, hi) in enumerate(bounds):
            if i != j:
                distance = abs(times[i] - times[j])
                lines.add(((lo - hi) / distance, -2 * allowance / distance))
    pieces = [(tuple(map(Q, row["bow_mm"])), tuple(map(Q, row["line"]))) for row in observed["pieces"]]
    need(bool(pieces) and (pieces[0][0][0], pieces[-1][0][1]) == domain, "full bow range")
    for (left, right), line in pieces:
        need(left < right and line in lines, "declared affine piece")
    for ((_, b), (a, s)), ((c, _), (d, t)) in pairwise(pieces):
        need(b == c and a + b * s == d + c * t and (a, s) != (d, t), "continuous merged pieces")
    zeros = [left for (left, _), line in pieces if line == has_zero]
    need(bool(zeros) and zeros[0] == Q(observed["first_zero_bow_mm"]) == parent_zero,
         "parent and envelope zero crossing")
    need(set(observed["witnesses"]) == set(map(str, anchors)), "witness roster")

    cuts = set(domain) | set(anchors) | {x for limits, _ in pieces for x in limits}
    # Every possible active line has fixed order between consecutive cuts.
    for (a, slope), (b, other) in combinations(sorted(lines), 2):
        if slope != other:
            x = (b - a) / (slope - other)
            if domain[0] < x < domain[1]:
                cuts.add(x)
    piece_index = 0
    for bow in sorted(cuts):
        while bow > pieces[piece_index][0][1]:
            piece_index += 1
        a, slope = pieces[piece_index][1]
        margin = a + slope * bow
        box = box_at(bounds, allowance, bow)
        need(margin >= 0, "negative envelope margin")
        histories = [propagate(box, times, pivot, margin) for pivot in range(len(box))]
        viable = [pivot for pivot, history in enumerate(histories) if history is not None]
        need(bool(viable), "envelope overstates feasibility")
        if margin:
            need(all(propagate(box, times, i, margin, below=True) is None for i in viable),
                 "a smaller envelope margin is feasible")
        if bow in anchors:
            saved = observed["witnesses"][str(bow)]
            pivot = viable[0]
            path = list(map(Q, saved["contrast_history_mm2"]))
            need(Q(saved["minimum"]) == margin and saved["pivot"] == pivot and path == histories[pivot],
                 "saved lowest witness")
            changes = [(path[i+1] - path[i]) / (times[i+1] - times[i]) for i in range(len(box)-1)]
            direct = max([Q(0)] + [min(a, -b) for a, b in combinations(changes, 2)])
            need(direct == margin, "direct witness reversal")
            branch_margins = list(map(Q, saved["branch_margins"]))
            need(len(branch_margins) == len(box), "branch roster")
            for i, branch_margin in enumerate(branch_margins):
                certify(box, times, branch_margin, i)
    return len(cuts)


def audit(plan, parent, result, freeze_pin):
    scale = plan["cycle_rate_scale"]
    allowance = Q(parent["single_image_contrast_error_mm2_per_mm_bow"])
    need(result["study"] == plan["study"] and result["freeze_sha256"] == freeze_pin and
         Q(result["single_image_contrast_error_mm2_per_mm_bow"]) == allowance and
         result["cycle_rate_scale"] == scale, "study metadata")
    domain = tuple(map(Q, plan["bow_domain_mm"]))
    anchors = list(map(Q, plan["witness_bow_mm"]))
    need(set(parent["specimens"]) == set(result["specimens"]), "specimen roster")
    cuts = {}
    for name, arms in parent["specimens"].items():
        need(set(arms) == set(result["specimens"][name]), "shift-arm roster")
        for arm, source in arms.items():
            observed = result["specimens"][name][arm]
            rows = source["checkpoints"]
            cycles = [row["cycle"] for row in rows]
            need(observed["cycles"] == cycles and set(observed["metrics"]) == {"amount", "rate"},
                 "cycle and metric roster")
            zero_bow = Q(source["history_models"]["no_outer_then_center"]["selected"]["bow_mm"])
            for metric in ("amount", "rate"):
                times = [Q(i) for i in range(len(rows))] if metric == "amount" else [
                    Q(cycle - cycles[0], scale) for cycle in cycles
                ]
                cuts[f"{name}/{arm}/{metric}"] = audit_panel(
                    rows, times, observed["metrics"][metric], allowance, domain, anchors, zero_bow)
    return {"status": "PASS", "freeze_sha256": freeze_pin, "knots_per_envelope": cuts,
            "exact_knot_checks": sum(cuts.values()), "verified_envelopes": len(cuts),
            "attained_histories": len(cuts) * len(anchors),
            "exact_pivot_witness_bounds": len(cuts) * len(anchors) * 8,
            "zero_crossings": len(cuts)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    plan, parent = frozen_inputs(args.freeze_sha256)
    result = recorded_study(plan, args.freeze_sha256, args.study_sha256)
    receipt = audit(plan, parent, result, args.freeze_sha256) | {"study_sha256": args.study_sha256}
    print(encode(receipt).decode(), end="")


if __name__ == "__main__":
    main()
