"""Replay the frozen comparison with the corrected export presentation."""

import argparse
from contextlib import contextmanager
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PRIOR = HERE.with_name("gfrp-coupon-transfer-v1")
sys.path.insert(0, str(PRIOR))
import run_coupon as parent
from run_coupon import claim, digest, encode, need, read
from audit_coupon import audit

OUT = HERE / "results"
FREEZE = HERE / "freeze.json"
METHOD = ("README.md", "protocol.json", "run_cleaned.py", "tests/test_export.py")


def cleaned_line(line):
    logical = line.rstrip("\r\n")
    return (logical[:-1] if logical.endswith("; ") else logical) + "\n"


class PublisherText:
    def __init__(self, path):
        self.path = path

    @contextmanager
    def open(self, *, encoding, newline=None):
        with self.path.open(encoding=encoding, newline=newline) as file:
            yield (cleaned_line(line) for line in file)


def bind():
    recipe = read(HERE / "protocol.json")
    old, paths, prior = parent.bind()
    pin = recipe["prior_freeze_sha256"]
    marker = parent.admit(prior, pin)
    attempt = parent.OUT / "first-attempt.json"
    need(read(attempt) == marker and not (parent.OUT / "study.json").exists(), "retained first parse failure")
    plan = old | {"study": recipe["study"]}
    freeze = {"study": recipe["study"], "prior_freeze_sha256": pin, "prior_attempt_sha256": digest(attempt),
              "files_sha256": {p: digest(HERE / p) for p in METHOD}}
    return plan, {n: PublisherText(p) for n, p in paths.items()}, freeze


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    plan, paths, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh presentation revision")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    pin = args.freeze_sha256
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned export presentation")
    marker = {"study": plan["study"], "freeze_sha256": pin, "exclusive_first_capture": True}
    path = OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
        claim(path, parent.evaluate(plan, paths, pin))
    else:
        need(read(OUT / "first-attempt.json") == marker and digest(path) == args.study_sha256,
             "externally pinned export outcome")
        if args.action == "audit":
            report = audit(plan, paths, read(path), pin)
            print(encode(report | {"study_sha256": args.study_sha256}).decode(), end="")
            return
        need(path.read_bytes() == encode(parent.evaluate(plan, paths, pin)), "byte-identical coupon replay")
    print(digest(path))


if __name__ == "__main__":
    main()
