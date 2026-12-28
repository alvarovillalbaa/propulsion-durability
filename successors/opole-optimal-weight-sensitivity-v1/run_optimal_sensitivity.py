"""Enumerate held-out fatigue outcomes over the entire optimal weight set."""

import argparse
from bisect import bisect_left
from collections import Counter, defaultdict
from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("opole-separate-mean-weights-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/opole-separate-mean-weights-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("protocol.json", "README.md", "run_optimal_sensitivity.py", "audit_optimal_sensitivity.py", "verify_export.py")
METRICS = ("two_sided_failures", "contained_two_sided_failures", "excluded_failures", "bounded_runouts", "excluded_runouts")

sys.path.insert(0, str(PARENT))
import run_separate_weights as parent
from run_separate_weights import claim, digest, encode, lines, need, programme, read, read_tests, rectangles, risks


def bind():
    plan = read(HERE / "protocol.json")
    receipt = read(RECEIPT)
    pin = plan["separate_weight_receipt_sha256"]
    need(digest(RECEIPT) == pin and receipt["byte_identical_replay"]
         and receipt["status"] == receipt["independent_audit"]["status"] == "PASS", "pinned separate-weight proof")
    for path, expected in receipt["files_sha256"].items():
        src = OWNER / path
        need(src.is_relative_to(OWNER) and src.resolve() == src and digest(src) == expected, "confined pinned input")
    (prior, original, source, _), method = parent.bind()
    before = PARENT / "results/study.json"
    need(digest(parent.FREEZE) == receipt["freeze_sha256"] and read(parent.FREEZE) == method
         and digest(before) == receipt["study_sha256"] and read(PARENT / "results/first-attempt.json") == {
             "study": method["study"], "freeze_sha256": receipt["freeze_sha256"]}, "same separate-weight first capture")
    freeze = {"study": plan["study"], "separate_weight_receipt_sha256": pin,
              "files_sha256": {name: digest(HERE / name) for name in FILES}}
    return prior, original, source, read(before), freeze


def axis(edges):
    knots = tuple(sorted({Q(0), Q(1), *edges}))
    ranks = {k: 2 * i for i, k in enumerate(knots)}
    representatives = tuple((knots[j//2] + knots[(j+1)//2]) / 2 for j in range(2 * len(knots) - 1))
    return knots, ranks, representatives


def all_axes(boxes):
    return [axis(edge for rectangle in boxes for edge in rectangle[i]) for i in range(2)]


def interval_bitmask(lo, hi):
    return ((1 << (hi - lo + 1)) - 1) << lo


def stamp(boxes, xrank, yrank, size):
    hits = [0] * size
    for (a, b), (c, d) in set(boxes):
        y = interval_bitmask(yrank[c], yrank[d])
        for i in range(xrank[a], xrank[b] + 1):
            hits[i] |= y
    return hits


def query_rectangles(held, train, spans, factor):
    out = []
    for i, _, observed, failure in held:
        lower, upper, contradicts = [], [], []
        for j, _, life, event in train:
            if failure and (box := spans.get((j, i))) is not None:
                lower.append(box)
                if life**2 > factor * observed**2:
                    contradicts.append(box)
            if event and (box := spans.get((i, j))) is not None:
                upper.append(box)
                if observed**2 > factor * life**2:
                    contradicts.append(box)
        out.append((lower, upper, contradicts))
    return out


def outcome(event, lower, upper, excluded):
    if not event:
        return "bounded_excluded" if excluded else "bounded_compatible" if upper else "no_upper"
    if lower and upper:
        return "two_sided_excluded" if excluded else "two_sided_contained"
    if lower or upper:
        return "one_sided_excluded" if excluded else "one_sided_compatible"
    return "unbounded"


def counts(statuses):
    membership = Counter(statuses)
    contained = membership["two_sided_contained"]
    two = contained + membership["two_sided_excluded"]
    excluded = membership["two_sided_excluded"] + membership["one_sided_excluded"]
    bounded = membership["bounded_excluded"] + membership["bounded_compatible"]
    return two, contained, excluded, bounded, membership["bounded_excluded"]


def index_at(knots, point):
    j = bisect_left(knots, point)
    return 2*j if j < len(knots) and knots[j] == point else 2*j-1


def archived_state(row):
    excluded = row["raw_status"] in ("above_upper", "below_lower")
    return outcome(row["event"], row["lower_anchor"] is not None, row["upper_anchor"] is not None, excluded)


def evaluate_fold(held, train, spans, entry):
    chosen = tuple(map(Q, entry["weights"]))
    card = entry["roles"]["separate"]
    factor = Q(card["factor_squared"])
    adverse = {box for box, ratio in risks(train, spans).items() if ratio > factor}
    queries = query_rectangles(held, train, spans, factor)
    boxes = adverse | {box for groups in queries for group in groups for box in group}
    (xknots, xrank, xs), (yknots, yrank, ys) = all_axes(boxes)
    full = (1 << len(ys)) - 1
    valid = [full ^ blocked for blocked in stamp(adverse, xrank, yrank, len(xs))]
    masks = [tuple(stamp(group, xrank, yrank, len(xs)) for group in groups) for groups in queries]
    chosen_index = tuple(index_at(knots, point) for knots, point in zip((xknots, yknots), chosen, strict=True))
    need(valid[chosen_index[0]] & (1 << chosen_index[1]), "archived weights attain the same training factor")

    def at(x, bit):
        return [outcome(row[3], lo[x] & bit, hi[x] & bit, miss[x] & bit)
                for row, (lo, hi, miss) in zip(held, masks, strict=True)]

    chosen_status = at(chosen_index[0], 1 << chosen_index[1])
    need(chosen_status == [archived_state(row) for row in card["heldouts"]], "same archived forecasts at the selected optimum")
    extremes = [{"chosen": n, "min": len(held) + 1, "max": -1} for n in counts(chosen_status)]
    seen = [set() for _ in held]
    cell_count = 0
    for i, bits in enumerate(valid):
        while bits:
            lowest = bits & -bits
            j = lowest.bit_length() - 1
            bits ^= lowest
            cell_count += 1
            statuses = at(i, lowest)
            for dest, updated in zip(seen, statuses, strict=True):
                dest.add(updated)
            for record, value in zip(extremes, counts(statuses), strict=True):
                if value < record["min"]:
                    record.update(min=value, min_weight=[xs[i], ys[j]])
                if value > record["max"]:
                    record.update(max=value, max_weight=[xs[i], ys[j]])
    need(cell_count > 0, "training-optimal square is nonempty")
    return {"factor_squared": factor, "coefficient_cells": cell_count,
            "metrics": dict(zip(METRICS, extremes, strict=True)),
            "tests": [{"row": row[0], "event": row[3], "chosen": state, "possible": sorted(options)}
                      for row, state, options in zip(held, chosen_status, seen, strict=True)]}


def summarize(folds):
    result = {}
    for material, programs in folds.items():
        tests = [t for fold in programs.values() for t in fold["tests"]]
        failures = [t for t in tests if t["event"]]
        runouts = [t for t in tests if not t["event"]]
        result[material] = {
            "failure_count": len(failures), "runout_count": len(runouts), "programme_count": len(programs),
            "failures_two_sided_every_optimum": sum(all(s.startswith("two_sided") for s in t["possible"]) for t in failures),
            "failures_contained_two_sided_every_optimum": sum(t["possible"] == ["two_sided_contained"] for t in failures),
            "failures_contained_two_sided_some_optimum": sum("two_sided_contained" in t["possible"] for t in failures),
            "failures_with_multiple_outcomes": sum(len(t["possible"]) > 1 for t in failures),
            "runouts_excluded_every_optimum": sum(t["possible"] == ["bounded_excluded"] for t in runouts),
            "runouts_excluded_some_optimum": sum("bounded_excluded" in t["possible"] for t in runouts),
            "metrics": {key: {k: sum(f["metrics"][key][k] for f in programs.values()) for k in ("min", "chosen", "max")}
                        for key in METRICS},
        }
    return result


def evaluate(prior, original, source, past, marker):
    zero = Q(original["axial_zero_band_MPa"])
    folds = {}
    for material, rows in read_tests(source, original["sheets"]):
        spans = rectangles({i: lines(stress, zero) for i, stress, _, _ in rows})
        grouped = defaultdict(list)
        for row in rows:
            grouped[programme(prior, row[1], zero)].append(row)
        need(grouped.keys() == past["folds"][material].keys(), "complete archived loading programmes")
        folds[material] = {}
        for name, held in sorted(grouped.items()):
            train = [row for key, group in grouped.items() if key != name for row in group]
            folds[material][name] = evaluate_fold(held, train, spans, past["folds"][material][name])
    return marker | {"folds": folds, "summary": summarize(folds)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh optimal-weight sensitivity")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(digest(FREEZE) == args.freeze_sha256 and read(FREEZE) == method, "pinned optimal-weight method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, study = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(study, evaluate(*inputs, marker))
        print(digest(study))
        return
    need(read(first) == marker and digest(study) == args.study_sha256, "pinned optimal-weight result")
    if args.action == "replay":
        need(encode(evaluate(*inputs, marker)) == study.read_bytes(), "byte-identical optimal-weight replay")
        print(args.study_sha256)
    else:
        from audit_optimal_sensitivity import audit
        sys.stdout.buffer.write(encode(audit(*inputs, read(study), marker) | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
