"""Serialize the original mean-weight calculation using exact rational strings."""

import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ORIGINAL = HERE.with_name("opole-mean-weight-transfer-v1")
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"

sys.path.insert(0, str(ORIGINAL))
import run_mean_weight as original
from run_mean_weight import claim, digest, encode, need, read


def bind():
    plan = read(HERE / "protocol.json")
    *inputs, method = original.bind()
    source_freeze = ORIGINAL / "freeze.json"
    first = ORIGINAL / "results/first-attempt.json"
    failure = ORIGINAL / "results/capture-failure.json"
    empty = ORIGINAL / "results/study.json"
    failed = read(failure)
    need(failed["status"] == "FAILED" and failed["error"].startswith("TypeError:")
         and digest(source_freeze) == plan["first_freeze_sha256"] == failed["freeze_sha256"]
         and digest(first) == failed["first_attempt_sha256"]
         and digest(empty) == failed["empty_result_sha256"] and not empty.stat().st_size
         and read(source_freeze) == method and method["parent_receipt_sha256"] == plan["parent_receipt_sha256"],
         "pinned first capture and unchanged scientific method")
    files = {path: digest(path) for path in (source_freeze, first, failure, empty)}
    files.update({ORIGINAL / name: pin for name, pin in method["files_sha256"].items()})
    return inputs, {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"],
                    "preserved_first_capture_sha256": {str(path.relative_to(OWNER)): pin for path, pin in files.items()},
                    "files_sha256": {p: digest(HERE / p) for p in ("README.md", "protocol.json", "recapture.py")}}


def compute(inputs, marker):
    value = original.evaluate(*inputs, marker)
    for programmes in value["folds"].values():
        for roles in programmes.values():
            for role in roles.values():
                for key in ("mean_weight", "training_zero_weight_factor_squared"):
                    role[key] = str(role[key])
                role["optimal_regions"] = [[str(lo), str(hi), left_closed, right_closed]
                                           for lo, hi, left_closed, right_closed in role["optimal_regions"]]
    return value


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    inputs, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh exact-string outcome")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(digest(FREEZE) == args.freeze_sha256 and read(FREEZE) == method, "pinned exact-string adapter")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(result, compute(inputs, marker))
        print(digest(result))
        return
    need(digest(result) == args.study_sha256 and read(first) == marker, "pinned first exact-string result")
    if args.action == "replay":
        need(result.read_bytes() == encode(compute(inputs, marker)), "byte-identical exact-string replay")
        print(args.study_sha256)
    else:
        from audit_mean_weight import audit
        proof = audit(*inputs, read(result), marker)
        sys.stdout.buffer.write(encode(proof | marker | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
