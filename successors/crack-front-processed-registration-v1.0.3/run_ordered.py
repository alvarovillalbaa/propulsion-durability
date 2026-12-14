"""Preserve the first axis failure and replay the four comparisons in order."""

import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PRIOR = HERE.with_name("crack-front-processed-registration-v1.0.2")
sys.path.insert(0, str(PRIOR))
import run_axes as parent
from run_axes import claim, digest, encode, need, read
from audit_axes import verify

FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "run_ordered.py")


def bind():
    recipe = read(HERE / "protocol.json")
    original, *inputs, prior_freeze = parent.bind()
    pin = recipe["prior_axis_freeze_sha256"]
    first_marker = parent.admit(prior_freeze, pin)
    attempt = parent.OUT / "first-attempt.json"
    order = recipe["axis_traversal"]
    need(read(attempt) == first_marker and not (parent.OUT / "study.json").exists()
         and sorted(order) == sorted(original["axis_conventions"]), "same four axes and preserved first failure")
    plan = original | {"study": recipe["study"], "axis_conventions": order}
    freeze = {"study": recipe["study"], "prior_axis_freeze_sha256": pin,
              "prior_axis_attempt_sha256": digest(attempt),
              "files_sha256": {p: digest(HERE / p) for p in METHOD}}
    return plan, inputs, freeze


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    plan, inputs, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh axis-order study")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    pin = args.freeze_sha256
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned axis-order method")
    marker = {"study": plan["study"], "freeze_sha256": pin, "exclusive_first_capture": True}
    path = OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
        claim(path, parent.evaluate(plan, *inputs, pin))
    else:
        need(read(OUT / "first-attempt.json") == marker and digest(path) == args.study_sha256,
             "externally pinned axis-order outcome")
        if args.action == "audit":
            report = verify(plan, *inputs, read(path), pin)
            print(encode(report | {"study_sha256": args.study_sha256}).decode(), end="")
            return
        need(path.read_bytes() == encode(parent.evaluate(plan, *inputs, pin)), "byte-identical axis-order replay")
    print(digest(path))


if __name__ == "__main__":
    main()
