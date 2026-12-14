"""Adapt sealed rational JSON into the registered directional calculation."""

import argparse
from fractions import Fraction as Q
from itertools import chain
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("opole-directional-calibration-v1")
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"

sys.path.insert(0, str(PARENT))
import run_directional as parent
from run_directional import claim, digest, encode, need, read
from audit_directional import audit


def bind():
    source, method = parent.bind()
    deviation = read(HERE / "deviation.json")
    previous_pin = deviation["predecessor_freeze_sha256"]
    need(digest(parent.FREEZE) == previous_pin and read(parent.FREEZE) == method, "sealed failed predecessor")
    attempt = parent.OUT / "first-attempt.json"
    failure = parent.OUT / "capture-failure.json"
    need(read(attempt)["freeze_sha256"] == previous_pin and read(failure)["freeze_sha256"] == previous_pin
         and read(failure)["status"] == "FAILED_BEFORE_RESULT" and not (parent.OUT / "study.json").exists(),
         "preserved first capture and failure")
    freeze = {"study": deviation["study"], "symmetric_study_sha256": method["symmetric_study_sha256"],
              "symmetric_receipt_sha256": method["symmetric_receipt_sha256"],
              "predecessor_files_sha256": {str(p.relative_to(OWNER)): digest(p) for p in (parent.FREEZE, attempt, failure)}
              | {str((PARENT / name).relative_to(OWNER)): pin for name, pin in method["files_sha256"].items()},
              "files_sha256": {p: digest(HERE / p) for p in ("README.md", "deviation.json", "run_normalized.py")}}
    return source, freeze


def normalize(source):
    """Keep row metadata and decode only exact measured cycle quantities."""
    for programmes in source["folds"].values():
        for fold in programmes.values():
            groups = (p["observations"] for p in fold["calibration"].values())
            for record in chain(fold["evaluation"], *groups):
                record["cycles"] = Q(record["cycles"])
                record["anchors"] = [[Q(cycles) if cycles is not None else None, identity]
                                     for cycles, identity in record["anchors"]]
    return source


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    source, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh exact-decoding successor")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    need(read(FREEZE) == freeze and digest(FREEZE) == args.freeze_sha256, "pinned directional decoding method")
    source = normalize(source)
    marker = {"study": freeze["study"], "freeze_sha256": args.freeze_sha256,
              "symmetric_study_sha256": freeze["symmetric_study_sha256"]}
    first, study = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(study, parent.evaluate(source, marker))
        print(digest(study))
        return
    need(read(first) == marker and digest(study) == args.study_sha256, "pinned directional decoding outcome")
    if args.action == "replay":
        need(study.read_bytes() == encode(parent.evaluate(source, marker)), "byte-identical normalized replay")
        print(args.study_sha256)
    else:
        sys.stdout.buffer.write(encode(audit(source, read(study), marker) | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
