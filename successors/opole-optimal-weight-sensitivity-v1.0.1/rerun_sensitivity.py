"""Repeat the pinned study with exact serialization of rational fields."""

import argparse
from fractions import Fraction
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
FAILED = HERE.with_name("opole-optimal-weight-sensitivity-v1")
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"

sys.path.insert(0, str(FAILED))
import run_optimal_sensitivity as parent
from run_optimal_sensitivity import claim, digest, need, read


def serializer(value):
    if isinstance(value, Fraction):
        return str(value)
    raise TypeError(f"Unexpected result type {type(value).__name__}")


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False, default=serializer) + "\n").encode()


def bind():
    deviation = read(HERE / "deviation.json")
    *inputs, original = parent.bind()
    need(read(parent.FREEZE) == original and digest(parent.FREEZE) == deviation["parent_freeze_sha256"]
         and digest(parent.OUT / "study.json") == deviation["failed_study_sha256"]
         and digest(parent.OUT / "first-attempt.json") == deviation["failed_first_attempt_sha256"],
         "same failed first capture and sealed method")
    frozen = {"study": deviation["study"], "parent_freeze_sha256": deviation["parent_freeze_sha256"],
              "files_sha256": {name: digest(HERE / name) for name in ("deviation.json", "README.md", "rerun_sensitivity.py")}}
    return inputs, original, frozen


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    inputs, _, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh exact rational capture")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(digest(FREEZE) == args.freeze_sha256 and read(FREEZE) == method, "pinned rational output method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, study = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        result = encoded(parent.evaluate(*inputs, marker))
        with study.open("xb") as stream:
            stream.write(result)
        print(digest(study))
        return
    need(read(first) == marker and digest(study) == args.study_sha256, "pinned rational output study")
    if args.action == "replay":
        need(encoded(parent.evaluate(*inputs, marker)) == study.read_bytes(), "byte-identical rational replay")
        print(args.study_sha256)
    else:
        from audit_optimal_sensitivity import audit
        sys.stdout.buffer.write(encoded(audit(*inputs, read(study), marker) | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
