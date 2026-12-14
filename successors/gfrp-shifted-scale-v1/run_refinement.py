"""Certify a narrower scale enclosure over the continuous translation box."""

from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("gfrp-axial-scale-v1.0.2")
RECEIPT = OWNER / "docs/results/2026/11-28/gfrp-axial-scale-verification.json"
METHOD = ("README.md", "protocol.json", "run_refinement.py", "audit_refinement.py",
          "tests/test_refinement.py")
OUT = HERE / "results"
FREEZE = HERE / "freeze.json"

sys.path.insert(0, str(PARENT))
import run_scale as previous
from run_scale import arguments, claim, digest, encode, need, read
from scale import OBJECTIVE, dual_geometry, model_rows, shift_box, weighted_min


def bind():
    plan = read(HERE / "protocol.json")
    need(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned scale verification")
    receipt = read(RECEIPT)
    files = receipt["files_sha256"]
    need(receipt["status"] == "PASS" and
         all(digest(OWNER / path) == pin for path, pin in files.items()),
         "unchanged scale model and exact audit")
    inputs, parent_freeze = previous.bind()
    tag = PARENT.relative_to(OWNER).as_posix()
    marker = previous.admission(parent_freeze, files[f"{tag}/freeze.json"])
    prior = previous.saved_result(marker, files[f"{tag}/results/study.json"])
    _, inherited, _, _ = inputs
    name = inherited[0]["target"]
    cycles = plan["pair_cycles"]
    need(cycles == inherited[0]["checkpoints"][name][:2], "first target interval")
    pair, = (row["independent_shift"] for row in prior["intervals"]
             if row["specimen"] == name and row["cycles"] == cycles)
    freeze = {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"],
              "parent_capture_sha256": files[f"{tag}/results/study.json"],
              "files_sha256": {path: digest(HERE / path) for path in METHOD}}
    return (plan, inputs, prior, name, cycles, pair), freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned refinement")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def saved(marker, pin):
    path = OUT / "study.json"
    need(digest(path) == pin and read(OUT / "first-attempt.json") == marker,
         "externally pinned first capture")
    return read(path)


def center(box):
    return tuple((lo + hi) / 2 for lo, hi in box)


def bound(optimum, minima):
    return max(Q(0), (optimum + sum(minima)) / (1 + sum(map(abs, minima))))


def support(frames, strip, box, proof):
    dual = [(row, Q(w)) for row, w in proof["dual"]]
    radius_coefficient = sum(w for row, w in dual if row == "r:max")
    radius_coefficient -= sum(w for row, w in dual if row.startswith("s"))
    need(radius_coefficient == -1, "unit weight on the radius objective")
    constant, ordinates = dual_geometry(dual)
    minima = [offset + weighted_min(curve, strip, interval, terms)
              for curve, interval, offset, terms in zip(frames, box, constant, ordinates, strict=True)]
    return bound(Q(proof["point"]["r"]), minima), minima


def execute(context, marker, archived=None):
    plan, inputs, prior, name, cycles, pair = context
    registration, inherited, _, width = inputs
    _, _, strip, radius, _ = inherited
    frames = previous.source_frames(inherited, name, cycles)
    error = Q(registration["reading_allowance_mm"])
    model, simplex, linear = previous.kernel()
    probes = {}
    refusals = {}
    leaves = {}
    start = pair["leaves"]
    pair_prefix = f'{name}|{"/".join(map(str, cycles))}|'
    parent_probes = {key: proof for key, proof in prior["probes"].items()
                     if key.startswith(pair_prefix) and key.endswith("|independent")}
    upper = min((Q(proof["point"]["r"]), key) for key, proof in parent_probes.items())
    need(upper[0] == Q(pair["upper_radius"]), "all inherited attaining translations")
    inherited_floor = Q(pair["lower_radius"])

    def visit(path, parent_key=None):
        nonlocal upper
        box = shift_box(radius, path)
        shifts = center(box)
        key = previous.probe_id(name, cycles, shifts, False)
        if path in start:
            need(start[path]["center_probe"] == key, "starting partition center")
        elif key not in parent_probes:
            if archived is not None and key in archived["refusals"]:
                refusals[key] = archived["refusals"][key]
            else:
                names, rows = model_rows(frames, cycles, shifts, strip, width, error)
                if archived is not None:
                    basis = archived["new_probes"][key]["basis"]
                    point, dual = linear.reconstruct(model, names, rows, OBJECTIVE, basis)
                else:
                    try:
                        point, dual, history = previous.reduced_basis(
                            registration, model, simplex, linear, names, rows, strip)
                    except ValueError as failure:
                        refusals[key] = str(failure)
                    else:
                        basis = history[-1]["attempts"][-1]["basis"]
                if key not in refusals:
                    probes[key] = {"point": point, "shifts_mm": shifts, "basis": basis,
                                   "dual": [[row["row_id"], row["weight"]] for row in dual]}
                    upper = min(upper, (point["r"], key))
        candidates = {}
        for probe_key in dict.fromkeys((key, parent_key)):
            if probe_key in refusals or probe_key is None:
                continue
            proof = parent_probes[probe_key] if probe_key in parent_probes else probes[probe_key]
            candidates[probe_key] = support(frames, strip, box, proof)
        best = max(candidates, key=lambda candidate: (candidates[candidate][0], candidate))
        lower, minima = candidates[best]
        leaves[path] = {"probe": best, "scale_column_minima": minima, "lower_radius": lower}

    for path in sorted(start):
        visit(path)
    splits = 0
    for _ in range(plan["maximum_additional_rectangle_splits"]):
        path = min(leaves, key=lambda item: (leaves[item]["lower_radius"], item))
        if upper[0] - max(inherited_floor, leaves[path]["lower_radius"]) <= Q(plan["target_bracket_width"]):
            break
        winning = leaves.pop(path)["probe"]
        for side in "01":
            visit(path + side, winning)
        splits += 1
        if archived is None and splits % 20 == 0:
            print("splits", splits, "enclosure", float(min(x["lower_radius"] for x in leaves.values())),
                  float(upper[0]), flush=True)
    lower = max(inherited_floor, min(x["lower_radius"] for x in leaves.values()))
    need(lower <= upper[0], "continuous lower bound and feasible upper bound")
    joint = prior["joint"]["with_independent_shifts"]
    combined = {"lower_radius": max(lower, Q(joint["lower_radius"])),
                "upper_radius": Q(joint["upper_radius"])}
    return marker | {"status": "PASS", "specimen": name, "cycles": cycles,
                     "splits": splits, "leaves": leaves, "new_probes": probes, "refusals": refusals,
                     "lower_radius": lower, "upper_radius": upper[0], "upper_probe": upper[1],
                     "target_met": upper[0] - lower <= Q(plan["target_bracket_width"]),
                     "joint": combined}


def main():
    args = arguments(True)
    context, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "unused successor directory")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
        claim(OUT / "study.json", execute(context, marker))
    else:
        record = saved(marker, args.study_sha256)
        need(encode(record) == encode(execute(context, marker, record)), "byte-identical refinement")
    print(digest(OUT / "study.json"))


if __name__ == "__main__":
    main()
