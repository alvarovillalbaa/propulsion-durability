"""Seal, capture and replay processed-image registration evidence."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
from itertools import product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
RAW = HERE.with_name("crack-front-raw-registration-v1")
COORDINATES = HERE.with_name("benchmark-crack-front-v1")
sys.path.insert(0, str(RAW))
from run_raw import claim, digest, encode, need, read
from register import compare_line, line_ranges, match
from rgb import rgb_rows
sys.path.insert(0, str(COORDINATES))
from fronts import read as read_front

SOURCE = HERE / "source"
RECEIPTS = OWNER / "docs/results/2026/11-27"
METHOD = ("README.md", "protocol.json", "rgb.py", "register.py", "run_processed.py", "audit_processed.py", "tests/test_processed.py")
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"


def bind():
    plan = read(HERE / "protocol.json")
    receipt = HERE / "acquisition.json"
    intake = read(receipt)
    need(intake["status"] == "PASS" and digest(receipt) == plan["acquisition_sha256"]
         and digest(HERE / "acquisition-plan.json") == intake["plan_sha256"]
         and digest(SOURCE / "listing.json") == intake["listing_sha256"], "pinned processed-image acquisition")
    images = {c: SOURCE / f"CrackfrontImage{c:06}.png" for c in plan["cycles"]}
    need({p.name for p in images.values()} == set(intake["images"]), "complete processed checkpoints")
    for path in images.values():
        meta = intake["images"][path.name]
        need(digest(path) == meta["sha256"] and path.stat().st_size == meta["bytes"], "unchanged publisher overlay")
    raw_receipt = RECEIPTS / "crack-front-raw-registration-verification.json"
    need(digest(raw_receipt) == plan["raw_receipt_sha256"], "pinned raw context")
    raw_freeze = RAW / "freeze.json"
    need(digest(raw_freeze) == read(raw_receipt)["freeze_sha256"]
         and all(digest(RAW / name) == h for name, h in read(raw_freeze)["files_sha256"].items()),
         "unchanged inherited PNG predictors and runner")
    index = COORDINATES / "source/acquisition.json"
    need(digest(index) == plan["coordinate_acquisition_sha256"], "pinned publisher coordinates")
    entries = {str(COORDINATES / i["path"]): i["sha256"] for i in read(index)["files"]}
    fronts = {c: COORDINATES / "source/DEM_02" / f"CrackExtension_Cycle{c:06}.txt" for c in images}
    need(all(digest(p) == entries[str(p)] for p in fronts.values()), "unchanged same-cycle coordinate files")
    modeled = RECEIPTS / "crack-front-lateral-speed-verification.json"
    need(digest(modeled) == plan["modeled_threshold_receipt_sha256"], "pinned prior modeled threshold")
    threshold = read(modeled)["primary"]
    need(threshold["critical_pair_cycles"] == plan["critical_pair"], "same critical pair")
    freeze = {"study": plan["study"], "acquisition_sha256": plan["acquisition_sha256"],
              "files_sha256": {name: digest(HERE / name) for name in METHOD}}
    return plan, images, fronts, threshold, freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned processed-image method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    need(read(OUT / "first-attempt.json") == marker, "original processed-image capture")
    path = OUT / "study.json"
    need(digest(path) == pin, "externally pinned processed-image result")
    return read(path)


def evaluate(plan, images, fronts, threshold, pin):
    overlays, key_frames = {}, {}
    for c, file in images.items():
        rows = rgb_rows(file, *plan["image_width_height"])
        overlays[str(c)] = compare_line(read_front(fronts[c], True), line_ranges(rows)) | {
            "rgb_sha256": sha256(b"".join(rows)).hexdigest()}
        if c in plan["critical_pair"]:
            key_frames[c] = rows
    a, b = plan["critical_pair"]
    scale = overlays[str(a)]["row_scale_mm"]
    need(scale == overlays[str(b)]["row_scale_mm"] and scale > 0, "shared positive transverse plotting scale")
    grid = list(product(plan["texture_columns_px"], plan["texture_rows_px"]))
    pairs = {f"{x}/{y}": [match(key_frames[x], key_frames[y], center, offset, plan)
                          for center in grid for offset in plan["sample_offsets_xy_px"]]
             for x, y in ((a, b), (b, a))}
    return {"study": plan["study"], "freeze_sha256": pin, "overlays": overlays, "texture_pairs": pairs,
            "modeled_travel_threshold_px_on_csv_scale": [Q(m) / scale for m in threshold["minimum_total_variation_enclosure_mm"]]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    *bound, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh processed-image version")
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
        need(path.read_bytes() == encode(result), "byte-identical processed-image replay")
    print(digest(path))


if __name__ == "__main__":
    main()
