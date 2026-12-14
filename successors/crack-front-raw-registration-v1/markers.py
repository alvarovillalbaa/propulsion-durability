"""Extract dark checker squares and describe raw image-plane motion."""

from fractions import Fraction as Q
from hashlib import sha256
from itertools import pairwise
from statistics import median

from gray_png import need


def component_moments(rows, cutoff):
    width, height = len(rows[0]), len(rows)
    active = {y * width + x for y, row in enumerate(rows) for x, value in enumerate(row) if value <= cutoff}
    while active:
        start = active.pop()
        todo, n, x_sum, y_sum, border = [start], 0, 0, 0, False
        while todo:
            at = todo.pop()
            y, x = divmod(at, width)
            n += 1
            x_sum += x
            y_sum += y
            border |= x in (0, width - 1) or y in (0, height - 1)
            for target, inside in ((at - 1, x > 0), (at + 1, x + 1 < width),
                                   (at - width, y > 0), (at + width, y + 1 < height)):
                if inside and target in active:
                    active.remove(target)
                    todo.append(target)
        if not border:
            yield n, x_sum, y_sum


def register(moments, plan):
    xmin, ymin, _, _ = plan["crop_xyxy"]
    small, large = plan["square_component_area_px2"]
    width, height = plan["checker_columns_rows"]
    row_length = width // 2
    candidates = [(Q(x, n) + xmin, Q(y, n) + ymin, n) for n, x, y in moments if small <= n <= large]
    need(len(candidates) == row_length * height, "complete isolated squares")
    ordered = sorted(candidates, key=lambda z: z[1])
    output = []
    for row in range(height):
        group = sorted(ordered[row * row_length:(row + 1) * row_length])
        for index, (x, y, n) in enumerate(group):
            output.append({"row": row, "column": 2 * index + (row + 1) % 2, "center_xy_px": [x, y], "pixels": n})
    # Check that the row grouping describes the admitted checkerboard geometry.
    pitch_min, pitch_max = plan["approximate_pitch_bounds_px"]
    for a, b in pairwise(output):
        if a["row"] == b["row"]:
            need(2 * pitch_min <= b["center_xy_px"][0] - a["center_xy_px"][0] <= 2 * pitch_max
                 and abs(b["center_xy_px"][1] - a["center_xy_px"][1]) < pitch_min / 2, "checker row geometry")
    for i in range(row_length, len(output), row_length):
        dy = output[i]["center_xy_px"][1] - output[i - row_length]["center_xy_px"][1]
        need(pitch_min <= dy <= pitch_max, "adjacent checker rows")
    return output


def plane(points, values):
    """Least-squares affine fit by centered 2 × 2 covariance."""
    n = len(points)
    u, v = zip(*points, strict=True)
    averages = [sum(series) / n for series in (u, v, values)]
    uc, vc, zc = ([x - mean for x in series] for series, mean in zip((u, v, values), averages, strict=True))
    uu, uv, vv, uz, vz = (sum(x * y for x, y in zip(a, b, strict=True))
                          for a, b in ((uc, uc), (uc, vc), (vc, vc), (uc, zc), (vc, zc)))
    determinant = uu * vv - uv * uv
    need(determinant > 0, "noncollinear calibration features")
    r, s = (uz * vv - vz * uv) / determinant, (vz * uu - uz * uv) / determinant
    return [averages[2] - r * averages[0] - s * averages[1], r, s]


def predict(coefficients, point):
    return coefficients[0] + coefficients[1] * point[0] + coefficients[2] * point[1]


def pair_motion(before, after, heldout_rows):
    points = [tuple(map(Q, v["center_xy_px"])) for v in before]
    offsets = [tuple(Q(v) - Q(w) for v, w in zip(b["center_xy_px"], a["center_xy_px"], strict=True))
               for a, b in zip(before, after, strict=True)]
    training = [i for i, v in enumerate(before) if v["row"] not in heldout_rows]
    testing = [i for i, v in enumerate(before) if v["row"] in heldout_rows]
    shift = [median([offsets[i][axis] for i in training]) for axis in (0, 1)]
    model = [plane([points[i] for i in training], [offsets[i][axis] for i in training]) for axis in (0, 1)]
    errors = [max(abs(offsets[i][k] - estimate(i, k)) for i in testing for k in (0, 1))
              for estimate in (lambda i, k: shift[k], lambda i, k: predict(model[k], points[i]))]
    axes = list(zip(*offsets, strict=True))
    return {"shift_xy_px": shift, "all_marker_displacement_ranges_xy_px": [[min(a), max(a)] for a in axes],
            "affine_displacement_xy": model, "heldout_squares": len(testing),
            "holdout_max_abs_translation_px": errors[0], "holdout_max_abs_affine_px": errors[1]}


def measure(rows, plan):
    return {"crop_sha256": sha256(b"".join(rows)).hexdigest(), "squares": {
        str(t): register(component_moments(rows, t), plan) for t in plan["gray_thresholds"]}}
