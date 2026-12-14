"""Verify the comparisons using literal source rows and both frame scales."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
from itertools import product

from run_scaled import admit, bind, encode, need, recorded, rgb_rows
from audit_processed import audit_line, audit_window


def check_scaled(plan, case, row, offset, original, target):
    half = plan["sample_radius_px"]
    displacement = [
        (y + dy) * target - y * original
        for y in range(row + offset - half, row + offset + half + 1, plan["sample_step_px"])
        for _, dy in case["retained_xy_px"]
    ]
    card = case["transverse_support_mm"]
    need((displacement and card is not None and list(map(Q, card)) == [min(displacement), max(displacement)])
         or (not displacement and card is None), "literal frame-dependent displacement bounds")


def audit(recipe, plan, images, fronts, threshold, study, pin):
    need(study["study"] == recipe["study"] and study["freeze_sha256"] == pin and
         set(study["overlays"]) == set(map(str, plan["cycles"])), "same frozen overlay roster")
    key, scales = {}, {}
    for c, path in images.items():
        rows = rgb_rows(path, *plan["image_width_height"])
        card = study["overlays"][str(c)]
        need(card["rgb_sha256"] == sha256(b"".join(rows)).hexdigest(), "literal RGB raster identity")
        audit_line(rows, fronts[c], card)
        if c in plan["critical_pair"]:
            key[c] = rows
            scales[c] = Q(card["row_scale_mm"])
            need([Q(x) * scales[c] for x in study["modeled_travel_threshold_px_by_frame"][str(c)]] ==
                 list(map(Q, threshold["minimum_total_variation_enclosure_mm"])), "per-frame threshold conversion")
    a, b = plan["critical_pair"]
    need(set(study["texture_pairs"]) == {f"{a}/{b}", f"{b}/{a}"}, "both directions retained")
    match_count, fitted = 0, 0
    for u, v in ((a, b), (b, a)):
        grid = product(plan["texture_columns_px"], plan["texture_rows_px"], plan["sample_offsets_xy_px"])
        for (x, y, off), case in zip(grid, study["texture_pairs"][f"{u}/{v}"], strict=True):
            need(case["center_xy_px"] == [x, y] and case["lattice_offset_xy_px"] == off, "same registered patch")
            audit_window(key[u], key[v], (x, y), off, plan, case)
            check_scaled(plan, case, y, off[1], scales[u], scales[v])
            match_count += 1
            fitted += case["transverse_support_mm"] is not None
    dx, dy = plan["search_radius_xy_px"]
    return {"status": "PASS", "image_count": len(images),
            "red_rows": len(images) * plan["image_width_height"][1], "texture_cases": match_count,
            "nonempty_texture_cases": fitted, "integer_scores_compared": match_count * (2 * dx + 1) * (2 * dy + 1)}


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
