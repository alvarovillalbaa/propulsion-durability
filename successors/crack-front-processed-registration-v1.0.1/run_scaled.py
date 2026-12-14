"""Replay the processed-image comparison with each image's own row scale."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PRIOR = HERE.with_name("crack-front-processed-registration-v1")
sys.path.insert(0, str(PRIOR))
import run_processed as old
from run_processed import claim, compare_line, digest, encode, line_ranges, match, need, read, read_front, rgb_rows

FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "first-failure.json", "run_scaled.py", "audit_scaled.py", "tests/test_scaled.py")


def bind():
    recipe = read(HERE / "protocol.json")
    plan, imgs, fronts, threshold, freeze_old = old.bind()
    failure = read(HERE / "first-failure.json")
    pin = recipe["predecessor_freeze_sha256"]
    marker = old.admit(freeze_old, pin)
    need(failure["first_freeze_sha256"] == pin and failure["status"] == "ERROR"
         and read(PRIOR / "results/first-attempt.json") == marker and not (old.OUT / "study.json").exists(),
         "first capture preserved without an outcome")
    frozen = {"study": recipe["study"], "parent_freeze_sha256": pin,
              "parent_first_attempt_sha256": digest(old.OUT / "first-attempt.json"),
              "files_sha256": {p: digest(HERE / p) for p in METHOD}}
    return recipe, plan, imgs, fronts, threshold, frozen


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned frame-specific scale method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    need(read(OUT / "first-attempt.json") == marker, "original frame-specific scale capture")
    path = OUT / "study.json"
    need(digest(path) == pin, "externally pinned frame-specific scale outcome")
    return read(path)


def scaled_support(candidates, sample_rows, before, after):
    if not candidates:
        return None
    a, b = min(sample_rows), max(sample_rows)
    displacement = [y * (after - before) + dy * after for _, dy in candidates for y in (a, b)]
    return [min(displacement), max(displacement)]


def evaluate(recipe, plan, images, fronts, threshold, pin):
    overlays, key = {}, {}
    for c, path in images.items():
        rows = rgb_rows(path, *plan["image_width_height"])
        overlays[str(c)] = compare_line(read_front(fronts[c], True), line_ranges(rows)) | {
            "rgb_sha256": sha256(b"".join(rows)).hexdigest()}
        if c in plan["critical_pair"]:
            key[c] = rows
    a, b = plan["critical_pair"]
    scales = {c: overlays[str(c)]["row_scale_mm"] for c in (a, b)}
    need(all(s > 0 for s in scales.values()), "positive literal plotting scales")
    pair_results = {}
    for u, v in ((a, b), (b, a)):
        records = []
        for x, y, off in product(plan["texture_columns_px"], plan["texture_rows_px"], plan["sample_offsets_xy_px"]):
            case = match(key[u], key[v], (x, y), off, plan)
            radius, step = plan["sample_radius_px"], plan["sample_step_px"]
            ys = range(y + off[1] - radius, y + off[1] + radius + 1, step)
            case["transverse_support_mm"] = scaled_support(case["retained_xy_px"], ys, scales[u], scales[v])
            records.append(case)
        pair_results[f"{u}/{v}"] = records
    thresholds = {str(c): [Q(m) / scale for m in threshold["minimum_total_variation_enclosure_mm"]]
                  for c, scale in scales.items()}
    return {"study": recipe["study"], "freeze_sha256": pin, "overlays": overlays, "texture_pairs": pair_results,
            "modeled_travel_threshold_px_by_frame": thresholds}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    *bound, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh per-frame scale study")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    result = evaluate(*bound, args.freeze_sha256)
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, result)
    else:
        need(path.read_bytes() == encode(result), "byte-identical frame-specific scale replay")
    print(digest(path))


if __name__ == "__main__":
    main()
