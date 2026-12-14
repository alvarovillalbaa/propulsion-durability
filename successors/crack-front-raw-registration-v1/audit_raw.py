"""Audit checker measurements by scanline unions and affine normal equations."""

import argparse
from collections import defaultdict
from fractions import Fraction as Q
from hashlib import sha256
from itertools import groupby, pairwise

from gray_png import crop, need
from run_raw import SOURCE, admit, bind, encode, recorded


def runs_moments(rows, threshold):
    parents, runs, previous = [], [], []

    def root(i):
        while parents[i] != i:
            parents[i] = parents[parents[i]]
            i = parents[i]
        return i

    for y, pixels in enumerate(rows):
        current = []
        for dark, segment in groupby(enumerate(pixels), lambda item: item[1] <= threshold):
            if not dark:
                continue
            positions = [x for x, _ in segment]
            lo, hi = positions[0], positions[-1]
            index = len(runs)
            parents.append(index)
            runs.append((y, lo, hi))
            current.append((lo, hi, index))
            for a, b, j in previous:
                if a <= hi and lo <= b:
                    parents[root(index)] = root(j)
        previous = current
    merged = defaultdict(lambda: [0, 0, 0, False])
    for i, (y, lo, hi) in enumerate(runs):
        target = merged[root(i)]
        count = hi - lo + 1
        target[0] += count
        target[1] += (lo + hi) * count // 2
        target[2] += y * count
        target[3] |= lo == 0 or hi == len(rows[0]) - 1 or y in (0, len(rows) - 1)
    return [(n, x, y) for n, x, y, border in merged.values() if not border]


def literal_squares(rows, threshold, plan):
    xmin, ymin, _, _ = plan["crop_xyxy"]
    size_min, size_max = plan["square_component_area_px2"]
    marks = sorted((Q(y, n) + ymin, Q(x, n) + xmin, n)
                   for n, x, y in runs_moments(rows, threshold) if size_min <= n <= size_max)
    columns, rows_count = plan["checker_columns_rows"]
    half = columns // 2
    need(len(marks) == half * rows_count, "complete literal checkerboard")
    result = []
    for i in range(rows_count):
        ordered = sorted(marks[i * half:(i + 1) * half], key=lambda x: x[1])
        for j, (y, x, n) in enumerate(ordered):
            result.append({"row": i, "column": 2 * j + int(i % 2 == 0), "center_xy_px": [x, y], "pixels": n})
    return result


def verify_motion(before, after, holdout, result):
    need([(a["row"], a["column"]) for a in before] == [(a["row"], a["column"]) for a in after],
         "paired literal marker identity")
    shifts, ranges, trans, affine = [], [], [], []
    for d in (0, 1):
        calibration, test = [], []
        for a, b in zip(before, after, strict=True):
            x, y = a["center_xy_px"]
            item = (x, y, b["center_xy_px"][d] - a["center_xy_px"][d])
            (test if a["row"] in holdout else calibration).append(item)
        all_d = [v for _, _, v in calibration + test]
        ranges.append([min(all_d), max(all_d)])
        ordered = sorted(v for _, _, v in calibration)
        center = (ordered[(len(ordered) - 1) // 2] + ordered[len(ordered) // 2]) / 2
        shifts.append(center)
        intercept, dx, dy = map(Q, result["affine_displacement_xy"][d])
        residual = [v - intercept - dx * x - dy * y for x, y, v in calibration]
        # A full-rank calibration design makes these equations sufficient for OLS.
        x0, y0, _ = calibration[0]
        vectors = [(x - x0, y - y0) for x, y, _ in calibration[1:]]
        u, v = vectors[0]
        need(any(u * b - v * a != 0 for a, b in vectors), "independent affine design rank")
        need(sum(residual) == sum(x * e for (x, _, _), e in zip(calibration, residual, strict=True))
             == sum(y * e for (_, y, _), e in zip(calibration, residual, strict=True)) == 0, "affine normal equations")
        trans += [abs(shift - center) for _, _, shift in test]
        affine += [abs(shift - intercept - dx * x - dy * y) for x, y, shift in test]
    need(list(map(Q, result["shift_xy_px"])) == shifts
         and [list(map(Q, row)) for row in result["all_marker_displacement_ranges_xy_px"]] == ranges
         and result["heldout_squares"] == len(trans) // 2
         and Q(result["holdout_max_abs_translation_px"]) == max(trans)
         and Q(result["holdout_max_abs_affine_px"]) == max(affine), "exact literal displacement and heldout errors")


def audit(plan, names, study, pin):
    cycles = plan["cycles"]
    need(study["study"] == plan["study"] and study["freeze_sha256"] == pin
         and study["critical_pair"] == plan["critical_pair"] and set(study["frames"]) == set(map(str, [0, *cycles])),
         "same frozen photographic roster")
    frames, count = {}, 0
    for c, name in zip([0, *cycles], names, strict=True):
        raw = crop(SOURCE / name, plan["image_width_height"], plan["crop_xyxy"])
        squares = {str(t): literal_squares(raw, t, plan) for t in plan["gray_thresholds"]}
        frame = study["frames"][str(c)]
        need(frame["crop_sha256"] == sha256(b"".join(raw)).hexdigest() and encode(frame["squares"]) == encode(squares),
             "independent source square count and centroids")
        frames[c] = squares
        count += sum(map(len, squares.values()))
    pairs = [(0, c) for c in cycles] + list(pairwise(cycles))
    need(set(study["comparisons"]) == {f"{a}/{b}" for a, b in pairs}, "exact registered frame pairs")
    for a, b in pairs:
        for t in map(str, plan["gray_thresholds"]):
            verify_motion(frames[a][t], frames[b][t], plan["heldout_rows"], study["comparisons"][f"{a}/{b}"][t])
    return {"status": "PASS", "verified_original_frames": len(frames), "literal_square_centroids": count,
            "verified_threshold_pair_fits": len(pairs) * len(plan["gray_thresholds"]),
            "heldout_marker_comparisons": len(pairs) * len(plan["gray_thresholds"]) * len(plan["heldout_rows"])
            * plan["checker_columns_rows"][0] // 2}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    plan, names, freeze = bind()
    marker = admit(freeze, args.freeze_sha256)
    study = recorded(marker, args.study_sha256)
    print(encode(audit(plan, names, study, args.freeze_sha256) | {"study_sha256": args.study_sha256}).decode(), end="")
