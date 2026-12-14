"""Independently check red-line support and every registered texture score."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
from itertools import product

from run_processed import admit, bind, encode, need, recorded, rgb_rows


def audit_line(rows, coordinates, saved):
    data = coordinates.read_text(encoding="ascii").splitlines()
    need(data[0] == "Crack Extension [mm],Y-coordinate [mm]" and len(data) == len(rows) + 1,
         "literal CSV header and row assignment")
    x, y = zip(*(tuple(map(Q, line.split(","))) for line in data[1:]), strict=True)
    scale = (y[-1] - y[0]) / (len(rows) - 1)
    need(scale == Q(saved["row_scale_mm"]) and
         max(abs(value - y[0] - i * scale) for i, value in enumerate(y)) == Q(saved["worst_transverse_grid_residual_mm"]),
         "literal transverse grid and row scale")
    positions, runs = [], saved["red_runs_px"]
    need(len(runs) == len(rows), "complete red contour rows")
    for row, (left, right) in zip(rows, runs, strict=True):
        hits = [offset // 3 for offset in range(0, len(row), 3) if row[offset:offset + 3] == b"\xff\0\0"]
        need(hits == list(range(left, right + 1)) and hits, "literal red run")
        positions.append((left + right) * scale / 2)
    for key, values in (("forward", x), ("reverse", reversed(x))):
        residual = sorted(p - v for p, v in zip(positions, values, strict=True))
        count = len(residual)
        center = (residual[(count - 1) // 2] + residual[count // 2]) / 2
        need(center == Q(saved[key]["median_origin_mm"]) and
             max(center - residual[0], residual[-1] - center) == Q(saved[key]["worst_axial_residual_mm"]),
             "literal axis orientation and intercept")


def audit_window(before, after, center, lattice, plan, saved):
    dxmax, dymax = plan["search_radius_xy_px"]
    x0, y0 = center
    half = plan["sample_radius_px"]
    step = plan["sample_step_px"]
    pixels = [(i, j) for i in range(x0 - half + lattice[0], x0 + half + lattice[0] + 1, step)
              for j in range(y0 - half + lattice[1], y0 + half + lattice[1] + 1, step)]
    n = len(pixels)

    def centered(raster, dx, dy):
        values = [raster[j + dy][(i + dx) * 3] for i, j in pixels]
        s = sum(values)
        return [n * value - s for value in values]

    a = centered(before, 0, 0)
    aa = sum(x*x for x in a)
    best = Q(saved["maximum_correlation_squared"])
    floor = max(Q(plan["minimum_positive_correlation_squared"]), best - Q(plan["near_best_correlation_squared_gap"]))
    maxima, retain = [], []
    for dx in range(-dxmax, dxmax + 1):
        for dy in range(-dymax, dymax + 1):
            b = centered(after, dx, dy)
            dot = sum(x*y for x, y in zip(a, b, strict=True))
            squared = Q(dot**2, aa * sum(y*y for y in b)) if dot > 0 else Q(0)
            need(squared <= best, "full shift search upper witness")
            if squared == best:
                maxima.append([dx, dy])
            if squared >= floor:
                retain.append([dx, dy])
    need(maxima and maxima == saved["maximizers_xy_px"] and retain == saved["retained_xy_px"],
         "literal complete retained displacement support")


def audit(plan, images, fronts, threshold, study, pin):
    need(study["study"] == plan["study"] and study["freeze_sha256"] == pin and
         set(study["overlays"]) == set(map(str, plan["cycles"])), "same frozen overlay roster")
    key = {}
    for cycle, path in images.items():
        pixels = rgb_rows(path, *plan["image_width_height"])
        row = study["overlays"][str(cycle)]
        need(row["rgb_sha256"] == sha256(b"".join(pixels)).hexdigest(), "literal RGB raster identity")
        audit_line(pixels, fronts[cycle], row)
        if cycle in plan["critical_pair"]:
            key[cycle] = pixels
    a, b = plan["critical_pair"]
    unit = Q(study["overlays"][str(a)]["row_scale_mm"])
    need(unit == Q(study["overlays"][str(b)]["row_scale_mm"]) and
         [Q(x) * unit for x in study["modeled_travel_threshold_px_on_csv_scale"]] ==
         list(map(Q, threshold["minimum_total_variation_enclosure_mm"])), "conditional modeled threshold in raster rows")
    need(set(study["texture_pairs"]) == {f"{a}/{b}", f"{b}/{a}"}, "both directions retained")
    count = 0
    for u, v in ((a, b), (b, a)):
        cases = study["texture_pairs"][f"{u}/{v}"]
        grid = product(plan["texture_columns_px"], plan["texture_rows_px"], plan["sample_offsets_xy_px"])
        for (x, y, offset), saved in zip(grid, cases, strict=True):
            need(saved["center_xy_px"] == [x, y] and saved["lattice_offset_xy_px"] == offset, "same registered patch")
            audit_window(key[u], key[v], (x, y), offset, plan, saved)
            count += 1
    _, height = plan["image_width_height"]
    dx, dy = plan["search_radius_xy_px"]
    return {"status": "PASS", "decoded_images": len(images), "literal_red_rows": len(images) * height,
            "texture_cases": count, "integer_translation_scores_checked": count * (2 * dx + 1) * (2 * dy + 1)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    *bound, freeze = bind()
    marker = admit(freeze, args.freeze_sha256)
    study = recorded(marker, args.study_sha256)
    result = audit(*bound, study, args.freeze_sha256)
    print(encode(result | {"study_sha256": args.study_sha256}).decode(), end="")
