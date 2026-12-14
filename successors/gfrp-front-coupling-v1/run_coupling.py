"""Freeze and reproduce the GFRP shared-clock comparison."""

import argparse
from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PREVIOUS = HERE.with_name("gfrp-front-retiming-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/gfrp-front-retiming-verification.json"
FREEZE = HERE / "freeze.json"
RESULT = HERE / "results/study.json"

sys.path.insert(0, str(PREVIOUS))
import run_retiming
from run_retiming import admit, claim, crop, digest, encoded, load, read, require

from coupling import phase_ticks
from geometry import analyze, direction_rows, endpoints


def bind():
    plan = load(HERE / "protocol.json")
    receipt = load(RECEIPT)
    pin = plan["directional_retiming_receipt_sha256"]
    require(pin == digest(RECEIPT) and receipt["byte_identical_replay"] and receipt["gitless"]
            and receipt["status"] == receipt["independent_audit"]["status"] == "PASS",
            "accepted directional retiming predecessor")
    paths = receipt["files_sha256"] | {str(RECEIPT.relative_to(OWNER)): pin}
    for name, want in paths.items():
        src = OWNER / name
        require(src.is_relative_to(OWNER) and src.resolve() == src and digest(src) == want,
                "confined exact input")
    settings, old, science, frames, history, prev = run_retiming.bind()
    require(load(run_retiming.FREEZE) == prev and digest(run_retiming.FREEZE) == receipt["freeze_sha256"]
            and digest(run_retiming.RESULT) == receipt["study_sha256"], "same frozen retiming study")
    prior = load(run_retiming.RESULT)
    require(prior["frames"] == frames, "same source checkpoints")
    names = ("README.md", "protocol.json", "run_coupling.py", "coupling.py", "geometry.py", "audit_coupling.py")
    method = {"study": plan["study"], "source_sha256": paths,
              "files_sha256": {name: digest(HERE / name) for name in names}}
    return settings, old, science, frames, history, prior, method


def build(settings, old, science, frames, history, prior, marker):
    slots = admit(science)
    profiles = [read(slots[old["specimens"][index]][cycle], False) for index, cycle, _ in frames]
    windows = {}
    for name, limits in old["shape_windows_mm"].items():
        left, right = map(Q, limits)
        cuts = [crop(p, left, right) for p in profiles]
        phases = {}
        for phase, (first, last) in old["phases"].items():
            directions = direction_rows(prior, name, phase)
            paired = endpoints(history, name, first, last)
            ticks = phase_ticks(frames, first, last)
            phases[phase] = analyze(settings, directions, cuts, paired, ticks)
        windows[name] = phases
    return marker | {"frames": frames, "windows": windows}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        require(not RESULT.parent.exists(), "fresh GFRP coupling study")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    require(load(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned GFRP coupling method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first = RESULT.with_name("first-attempt.json")
    if args.action == "capture":
        RESULT.parent.mkdir()
        claim(first, marker)
        claim(RESULT, build(*inputs, marker))
        print(digest(RESULT))
        return
    require(load(first) == marker and digest(RESULT) == args.study_sha256, "pinned GFRP coupling outcome")
    if args.action == "replay":
        require(encoded(build(*inputs, marker)) == RESULT.read_bytes(), "byte-identical coupling replay")
        print(digest(RESULT))
    else:
        from audit_coupling import audit
        source = run_retiming.prior.BENCHMARK
        result = audit(source, *inputs, load(RESULT), marker) | {"study_sha256": digest(RESULT)}
        sys.stdout.buffer.write(encoded(result))


if __name__ == "__main__":
    main()
