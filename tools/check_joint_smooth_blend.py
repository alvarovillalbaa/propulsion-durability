"""Verify a lower-curvature late-frame correction after the joint smooth capture."""

import argparse
from fractions import Fraction as Q
from itertools import combinations, permutations
from pathlib import Path
import sys

STUDY = Path(__file__).resolve().parents[1] / "successors/gfrp-joint-smooth-registration-v1"
sys.path.insert(0, str(STUDY))

from run_joint import bind, digest, encode, graph, growth, need, pair_key, read, solve_offsets, source_inputs
from audit_joint import check_certificate, constraints


def simple_cycles(n):
    for size in range(2, n+1):
        for nodes in combinations(range(n), size):
            for tail in permutations(nodes[1:]):
                path = (nodes[0], *tail, nodes[0])
                yield list(zip(path, path[1:]))


def lower_blend(zero, full, n):
    start = {(i, j): weight for i, j, weight in zero}
    end = {(i, j): weight for i, j, weight in full}
    highest = Q(0), [], Q(0), Q(0)
    count = 0
    for cycle in simple_cycles(n):
        a = sum(start[key] for key in cycle)
        b = sum(end[key] for key in cycle)
        need(b >= 0, "inherited full smoothing has nonnegative cycles")
        if a < 0:
            highest = max(highest, (-a/(b-a), cycle, a, b))
        count += 1
    return highest, count


def interpolate(a, b, weight):
    return tuple((1-weight)*x+weight*y for x, y in zip(a, b, strict=True))


def compare(study_pin):
    path = STUDY / "results/study.json"
    need(digest(path) == study_pin, "pinned first joint study")
    _, _, plan, context, _, triple, method = bind()
    observed = read(path)
    need(observed["freeze_sha256"] == digest(STUDY / "freeze.json") and read(STUDY / "freeze.json") == method,
         "same frozen joint method")
    frames, cycles, strip, _, _, width, error, _ = source_inputs(plan, context, triple)
    candidate = next(c for c in observed["shift_candidates"] if c["name"] == observed["best_candidate"])
    witness = candidate["trials"][-1]
    need(witness["status"] == "attained", "attaining first joint witness")
    shifts = list(map(Q, candidate["shifts_mm"]))
    joint = witness["full_pairs"]
    ranges = {key: tuple(map(Q, r["range_mm"])) for key, r in joint.items()}
    caps = {key: Q(r["half_third_derivative_span_per_mm2"]) for key, r in joint.items()}

    last = len(cycles)-1
    previous = last-1
    raw = growth((frames[previous], frames[last]), strip, (shifts[previous], shifts[last])).y
    late = min(raw), max(raw)
    left, right = strip
    knots = {*strip, *(x-shifts[k] for k in (previous, last) for x in frames[k].positions
                       if left < x-shifts[k] < right)}
    differences = [frames[last].at(q+shifts[last])-frames[previous].at(q+shifts[previous]) for q in knots]
    need(late == (min(differences), max(differences)), "independent raw late-front extrema")

    copied = dict(ranges)
    caps_copied = dict(caps)
    for i in range(last):
        key = pair_key(i, last)
        if i == previous:
            copied[key] = late
            caps_copied[key] = Q(0)
        else:
            old_key = pair_key(i, previous)
            copied[key] = tuple(a+b for a, b in zip(late, ranges[old_key], strict=True))
            caps_copied[key] = caps[old_key]
    (weight, critical, start, end), count = lower_blend(graph(cycles, width, error, copied),
                                                       graph(cycles, width, error, ranges), len(cycles))
    combined = {k: interpolate(copied[k], ranges[k], weight) for k in ranges}
    derivative = {k: (1-weight)*caps_copied[k]+weight*caps[k] for k in ranges}
    rows = graph(cycles, width, error, combined)
    solved = solve_offsets(len(cycles), rows)
    need(0 <= weight <= 1 and
         check_certificate(solved, constraints(cycles, width, error, combined), len(cycles)) == "attained",
         "independent check of all blended offset inequalities")
    cap = max(derivative.values())
    need(Q(observed["joint_minimum_per_mm2"][0]) <= cap <= Q(witness["per_image_cap_per_mm2"]),
         "certified blended cap and prior exclusion are ordered")
    return {"status": "PASS", "phase": "post_capture_witness_refinement", "study_sha256": study_pin,
            "shift_candidate": candidate["name"], "half_width_mm": Q(witness["half_width_mm"]),
            "retained_final_smoothed_fraction": weight, "raw_late_range_mm": late,
            "raw_late_knots_checked": len(knots), "simple_cycles_checked": count,
            "critical_cycle": critical, "critical_cycle_sum_at_zero_mm": start, "critical_cycle_sum_at_one_mm": end,
            "pair_ranges_mm": combined, "pair_half_derivative_span_per_mm2": derivative,
            "per_image_cap_per_mm2": cap, **solved}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--study-sha256", required=True)
    print(encode(compare(cli.parse_args().study_sha256)).decode(), end="")
