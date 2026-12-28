"""Recompute the transverse comparison with single-frame radius bounds."""

import argparse
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.with_name("gfrp-transverse-robustness-v1")
sys.path.insert(0, str(PREVIOUS))
import run_robust as original
from run_robust import claim, digest, encode, need, read
import shared

FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("README.md", "protocol.json", "run_edge_corrected.py", "audit_edge_corrected.py", "tests/test_edge.py")
inherited_region = shared.region


def closed_region(lower, upper, groups):
    result = inherited_region(lower, upper, groups)
    if result is not None:
        _, radius_lines, _ = result
        radius_lines.update((-c, -c) for chain in groups.values() for c in chain.clearances)
    return result


def bind():
    plan = read(HERE / "protocol.json")
    inputs, old = original.bind()
    marker = original.admit(old, plan["original_freeze_sha256"])
    attempt = PREVIOUS / "results/first-attempt.json"
    failure = PREVIOUS / "results/audit-failure.json"
    rejected = read(failure)
    need(digest(attempt) == plan["original_first_attempt_sha256"]
         and rejected["status"] == "FAILED_EDGE_CERTIFICATE"
         and rejected["first_attempt_sha256"] == plan["original_first_attempt_sha256"]
         and rejected["study_sha256"] == plan["original_study_sha256"]
         and rejected["freeze_sha256"] == plan["original_freeze_sha256"], "original rejected audit lineage")
    original.recorded(marker, plan["original_study_sha256"])
    freeze = {k: plan[k] for k in ("study", "original_freeze_sha256", "original_first_attempt_sha256", "original_study_sha256")}
    freeze |= {"audit_failure_sha256": digest(failure), "files_sha256": {p: digest(HERE / p) for p in FILES}}
    return inputs, freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned corrected transverse study")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    need(read(OUT / "first-attempt.json") == marker and digest(path) == pin, "externally pinned corrected transverse outcome")
    return read(path)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    inputs, freeze = bind()
    if args.action == "seal":
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    with patch.object(shared, "region", closed_region):
        result = original.compute(inputs, marker)
    if args.action == "capture":
        claim(OUT / "study.json", result)
    else:
        need((OUT / "study.json").read_bytes() == encode(result), "byte-identical corrected transverse replay")
    print(digest(OUT / "study.json"))


if __name__ == "__main__":
    main()
