"""Seal, capture and replay the grouped coupon transfer study."""

import argparse
from decimal import localcontext
from hashlib import sha256
import json
from pathlib import Path

from coupon import compare, need, parse

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "source"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "coupon.py", "run_coupon.py", "audit_coupon.py", "tests/test_coupon.py")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def encode(record):
    return (json.dumps(record, sort_keys=True, separators=(",", ":"), default=str, allow_nan=False) + "\n").encode()


def claim(path, data):
    with path.open("xb") as f:
        f.write(encode(data))


def bind():
    plan = read(HERE / "protocol.json")
    path = HERE / "acquisition.json"
    receipt, transport = read(path), HERE / "acquisition-plan.json"
    need(digest(path) == plan["acquisition_sha256"] and receipt["status"] == "PASS"
         and digest(transport) == receipt["plan_sha256"], "pinned five-specimen source intake")
    contract = read(transport)
    need(receipt["doi"] == contract["doi"] and contract["license"] == "CC BY 4.0"
         and set(receipt["listing_sha256"]) == set(contract["listings"]), "same publisher and licence")
    need(all(digest(SOURCE / n) == h for n, h in receipt["listing_sha256"].items()), "original publisher listings")
    names = {specimen: SOURCE / f"{specimen}.txt" for specimen in plan["specimens"]}
    need(set(receipt["files"]) == {p.name for p in names.values()} | set(contract["publisher_method"]),
         "complete specimen and method roster")
    need(all(digest(SOURCE / name) == md["sha256"] and (SOURCE / name).stat().st_size == md["bytes"]
             for name, md in receipt["files"].items()), "unchanged publisher source bodies")
    freeze = {"study": plan["study"], "acquisition_sha256": plan["acquisition_sha256"],
              "files_sha256": {p: digest(HERE / p) for p in METHOD}}
    return plan, names, freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned coupon method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    need(read(OUT / "first-attempt.json") == marker, "original coupon capture")
    path = OUT / "study.json"
    need(digest(path) == pin, "externally pinned coupon outcome")
    return read(path)


def evaluate(plan, paths, pin):
    with localcontext() as ctx:
        ctx.prec = 50
        coupons = {name: parse(path, plan) for name, path in paths.items()}
        result = compare(coupons, plan)
    return {"study": plan["study"], "freeze_sha256": pin, "coupons": coupons, **result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    plan, paths, frozen = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh coupon study")
        claim(FREEZE, frozen)
        print(digest(FREEZE))
        return
    marker = admit(frozen, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    result = evaluate(plan, paths, args.freeze_sha256)
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, result)
    else:
        need(path.read_bytes() == encode(result), "byte-identical coupon replay")
    print(digest(path))


if __name__ == "__main__":
    main()
