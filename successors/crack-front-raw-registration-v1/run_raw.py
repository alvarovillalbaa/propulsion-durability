"""Verify original photographic evidence and replay pixel registration."""

import argparse
from hashlib import sha256
from itertools import pairwise
import json
from pathlib import Path

from gray_png import crop, need
from markers import measure, pair_motion

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
SOURCE = HERE / "source"
MODEL = OWNER / "docs/results/2026/11-27/crack-front-lateral-speed-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "gray_png.py", "markers.py", "run_raw.py", "audit_raw.py", "tests/test_raw.py")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def encode(record):
    return (json.dumps(record, sort_keys=True, separators=(",", ":"), default=str, allow_nan=False) + "\n").encode()


def claim(path, record):
    with path.open("xb") as file:
        file.write(encode(record))


def bind():
    plan = read(HERE / "protocol.json")
    receipt = HERE / "acquisition.json"
    intake, transport, listing = read(receipt), HERE / "acquisition-plan.json", SOURCE / "listing.json"
    need(digest(receipt) == plan["acquisition_sha256"] and intake["status"] == "PASS"
         and digest(transport) == intake["plan_sha256"] and digest(listing) == intake["listing_sha256"],
         "pinned publisher acquisition and listing")
    model_pin = plan["modeled_threshold_receipt_sha256"]
    need(digest(MODEL) == model_pin, "pinned processed-coordinate context")
    previous = read(MODEL)
    need(previous["status"] == "PASS" and previous["primary"]["critical_pair_cycles"] == plan["critical_pair"],
         "same critical frame pair")
    filenames = ["0000000_REF.png", *(f"{c:07}.png" for c in plan["cycles"])]
    need(set(filenames) == set(intake["images"]) and sorted(filenames) == sorted(r["filename"] for r in read(listing)),
         "one raw image per registered checkpoint plus reference")
    for name in filenames:
        path = SOURCE / name
        info = intake["images"][name]
        need(digest(path) == info["sha256"] and path.stat().st_size == info["bytes"], "unchanged source PNG")
    freeze = {"study": plan["study"], "acquisition_sha256": plan["acquisition_sha256"],
              "modeled_threshold_receipt_sha256": model_pin,
              "files_sha256": {name: digest(HERE / name) for name in METHOD}}
    return plan, filenames, freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned raw-image method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    need(read(OUT / "first-attempt.json") == marker, "original raw-image capture")
    path = OUT / "study.json"
    need(digest(path) == pin, "externally pinned raw-image result")
    return read(path)


def evaluate(plan, filenames, pin):
    cycles = plan["cycles"]
    frames = {str(c): measure(crop(SOURCE / name, plan["image_width_height"], plan["crop_xyxy"]), plan)
              for c, name in zip([0, *cycles], filenames, strict=True)}
    pairs = [(0, c) for c in cycles] + list(pairwise(cycles))
    comparisons = {}
    for a, b in pairs:
        comparisons[f"{a}/{b}"] = {str(t): pair_motion(frames[str(a)]["squares"][str(t)], frames[str(b)]["squares"][str(t)],
                                                       plan["heldout_rows"]) for t in plan["gray_thresholds"]}
    return {"study": plan["study"], "freeze_sha256": pin, "critical_pair": plan["critical_pair"],
            "frames": frames, "comparisons": comparisons}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    plan, filenames, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh raw-image study")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    result = evaluate(plan, filenames, args.freeze_sha256)
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, result)
    else:
        need(path.read_bytes() == encode(result), "byte-identical raw-image replay")
    print(digest(path))


if __name__ == "__main__":
    main()
