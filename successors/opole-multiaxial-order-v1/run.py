"""Reproduce the exact fatigue-order analysis from the frozen source workbook."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path

from ordering import physical_mode, screen
from workbook import need, read_tests

HERE = Path(__file__).resolve().parent
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def claim(path, value):
    with path.open("xb") as file:
        file.write(encode(value))


def bind():
    plan = read(HERE / "protocol.json")
    filename = "source/" + plan["source_file"]
    source = HERE / filename
    expected = plan["publisher_sha256"]
    need(source.stat().st_size == plan["publisher_bytes"] and digest(source) == expected, "pinned publisher workbook")
    method = {
        "study": plan["study"],
        "files_sha256": {name: digest(HERE / name) for name in (
            "protocol.json", "README.md", "ordering.py", "workbook.py", "run.py", "audit.py",
        )} | {filename: expected},
    }
    return plan, source, method


def compute(plan, source, marker):
    zero = Q(plan["axial_zero_band_MPa"])
    scenarios = []
    for material, rows in read_tests(source, plan["sheets"]):
        for cohort in plan["cohorts"]:
            group = [row for row in rows if cohort == "all" or physical_mode(row[1], zero) == cohort]
            for rule in plan["orderings"]:
                scenarios.append({
                    "material": material, "cohort": cohort, "rule": rule, "near_zero": "snap",
                    **screen(group, rule, zero, plan["fixed_discrepancy_factors"]),
                })
        for rule in plan["orderings"]:
            scenarios.append({
                "material": material, "cohort": "all", "rule": rule, "near_zero": "magnitude",
                **screen(rows, rule, Q(0), plan["fixed_discrepancy_factors"]),
            })
        reversed_rows = [row for row in rows if row[1][:2] == (0, 0)]
        scenarios.append({
            "material": material, "cohort": "fully_reversed", "rule": "component_amplitudes", "near_zero": "snap",
            **screen(reversed_rows, "component_amplitudes", zero, plan["fixed_discrepancy_factors"]),
        })
    return marker | {"outcomes": scenarios}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan, source, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh ordering study")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(digest(FREEZE) == args.freeze_sha256 and read(FREEZE) == method, "pinned ordering method")
    marker = {"study": plan["study"], "freeze_sha256": args.freeze_sha256}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
    else:
        need(read(first) == marker and digest(result) == args.study_sha256, "pinned first ordering outcome")
    if args.action == "audit":
        from audit import audit
        out = audit(plan, source, marker, read(result))
        print(encode(out | {"study_sha256": args.study_sha256}).decode(), end="")
        return
    output = compute(plan, source, marker)
    if args.action == "capture":
        claim(result, output)
    else:
        need(result.read_bytes() == encode(output), "byte-identical fatigue-order replay")
    print(digest(result))


if __name__ == "__main__":
    main()
