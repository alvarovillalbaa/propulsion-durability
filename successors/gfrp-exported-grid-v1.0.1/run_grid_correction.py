"""Replay the preserved GFRP calculation and run its corrected audit."""

import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("gfrp-exported-grid-v1")
FREEZE = HERE / "freeze.json"
STUDY = HERE / "results/study.json"

sys.path.insert(0,str(PARENT))
import run_grid as prior
from run_grid import claim,digest,encoded,load,require
from audit_grid_corrected import audit


def bind():
    plan = load(HERE/"protocol.json")
    *inputs,earlier = prior.bind()
    freeze_pin,study_pin = (plan[f"original_{kind}_sha256"] for kind in ("freeze","study"))
    require(load(prior.FREEZE) == earlier and digest(prior.FREEZE) == freeze_pin
            and digest(prior.STUDY) == study_pin,"pinned initial calculation")
    first = prior.STUDY.with_name("first-attempt.json")
    failure = prior.STUDY.with_name("first-audit-failure.json")
    outcome = load(prior.STUDY)
    require(load(first) == {"study": earlier["study"],"freeze_sha256": freeze_pin}
            and load(failure)["study_sha256"] == study_pin and load(failure)["status"] == "audit_import_failed",
            "retained original attempt and audit failure")
    sources = earlier["source_sha256"] | {str((PARENT/n).relative_to(OWNER)): h
                                        for n,h in earlier["files_sha256"].items()}
    sources.update({str(p.relative_to(OWNER)):digest(p) for p in (prior.FREEZE,prior.STUDY,first,failure)})
    original_audit = (PARENT/"audit_grid.py").read_text()
    needle = "zip(pairwise(seq),maxima,strict=True),\n"
    require(original_audit.count(needle) == 1
            and original_audit.replace(needle,"zip(pairwise(seq),maxima,strict=True)),\n")
            == (HERE/"audit_grid_corrected.py").read_text(),"only audit syntax corrected")
    method = {"study": plan["study"],"source_sha256": sources,
              "files_sha256": {name:digest(HERE/name) for name in
                               ("README.md","protocol.json","run_grid_correction.py","audit_grid_corrected.py")}}
    return inputs,outcome,method


def build(inputs,outcome,marker):
    original = {key:outcome[key] for key in ("study","freeze_sha256")}
    require(encoded(prior.calculate(*inputs,original)) == prior.STUDY.read_bytes(),"original calculation reproduced exactly")
    return marker | {"original_study_sha256": digest(prior.STUDY),"independent_audit": audit(*inputs,outcome,original)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    inputs,outcome,method = bind()
    if args.action == "seal":
        require(not STUDY.parent.exists(),"fresh exported grid audit successor")
        claim(FREEZE,method)
        print(digest(FREEZE))
        return
    require(load(FREEZE) == method and digest(FREEZE) == args.freeze_sha256,"pinned exported grid correction freeze")
    marker = {"study": method["study"],"freeze_sha256": args.freeze_sha256}
    first = STUDY.with_name("first-attempt.json")
    if args.action == "capture":
        STUDY.parent.mkdir()
        claim(first,marker)
        claim(STUDY,build(inputs,outcome,marker))
        print(digest(STUDY))
        return
    require(load(first) == marker and digest(STUDY) == args.study_sha256,"pinned exported grid correction result")
    verified = build(inputs,outcome,marker)
    require(encoded(verified) == STUDY.read_bytes(),"byte-identical audit correction replay")
    if args.action == "replay":
        print(digest(STUDY))
    else:
        sys.stdout.buffer.write(encoded(verified["independent_audit"] | {"study_sha256": digest(STUDY)}))


if __name__ == "__main__":
    main()
