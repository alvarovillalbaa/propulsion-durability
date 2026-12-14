"""Bind the earlier literal red runs and check each axis and motion certificate."""

import argparse
from fractions import Fraction as Q

from run_axes import admit, bind, encode, need, recorded


def check_axes(red, extension, scale, cards, tolerance):
    n = len(extension)
    size = len(red)
    need(size == n and size > 0, "complete overlay shape")
    passing = []
    for label, record in cards.items():
        direction, sign = label.split("_")
        differences = []
        for i, (x0, x1) in enumerate(red):
            observed = (x0 + x1) * scale / 2
            axial = extension[n - i - 1] if direction == "reverse" else extension[i]
            differences.append(observed + axial if sign == "negative" else observed - axial)
        differences.sort()
        fitted = (differences[(n - 1) // 2] + differences[n // 2]) / 2
        worst = max(fitted - differences[0], differences[-1] - fitted)
        need(fitted == Q(record["median_origin_mm"]) and worst == Q(record["worst_residual_mm"]),
             "literal four-axis residuals")
        if worst <= tolerance:
            passing.append(label)
    return passing


def verify(plan, earlier, fronts, threshold, prior, study, pin):
    need(study["study"] == plan["study"] and study["freeze_sha256"] == pin
         and set(study["orientation_by_cycle"]) == set(map(str, fronts))
         and study["prior_modeled_threshold_mm"] == threshold["minimum_total_variation_enclosure_mm"],
         "same pinned trajectories and scope")
    possible = set(plan["axis_conventions"])
    observations = 0
    for c, file in fronts.items():
        raw = file.read_text(encoding="ascii").splitlines()
        extension = [Q(line.split(",")[0]) for line in raw[1:]]
        old = prior["overlays"][str(c)]
        cards = study["orientation_by_cycle"][str(c)]
        need(set(cards) == set(plan["axis_conventions"]), "all four registered axis combinations")
        possible.intersection_update(check_axes(old["red_runs_px"], extension, Q(old["row_scale_mm"]),
                                                cards, Q(plan["maximum_axial_rounding_residual_mm"])))
        observations += len(extension)
    need(sorted(possible) == study["orientations_within_rounding_tolerance"], "exact common orientation")
    support = study["table_transverse_ranges_mm"]
    checks = 0
    if possible == {"reverse_negative"}:
        need(set(support) == set(prior["texture_pairs"]), "all pair directions after remapping")
        last = earlier["image_width_height"][1] - 1
        half, step = earlier["sample_radius_px"], earlier["sample_step_px"]
        for name, cases in prior["texture_pairs"].items():
            a, b = name.split("/")
            before = Q(prior["overlays"][a]["row_scale_mm"])
            after = Q(prior["overlays"][b]["row_scale_mm"])
            for case, row in zip(cases, support[name], strict=True):
                begin = case["center_xy_px"][1] + case["lattice_offset_xy_px"][1] - half
                mapped = [(last - y - dy) * after - (last - y) * before
                          for _, dy in case["retained_xy_px"] for y in range(begin, begin + 2 * half + 1, step)]
                expected = [min(mapped), max(mapped)] if mapped else None
                need((list(map(Q, row)) if row is not None else None) == expected, "literal reversed transverse support")
                checks += 1
    else:
        need(not support, "physical orientation remains unresolved")
    return {"status": "PASS", "literal_coordinate_rows": observations, "orientation_comparisons": len(fronts) * len(plan["axis_conventions"]),
            "texture_support_ranges_checked": checks, "common_orientation": sorted(possible)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    *args_bound, freeze = bind()
    marker = admit(freeze, args.freeze_sha256)
    study = recorded(marker, args.study_sha256)
    report = verify(*args_bound, study, args.freeze_sha256)
    print(encode(report | {"study_sha256": args.study_sha256}).decode(), end="")
