"""Verify a full-strip drift proposal made with continuous control constraints."""

import argparse
import importlib.util
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PRIOR = HERE.with_name("gfrp-optical-drift-spline-v1.1")
RECEIPT = OWNER/"docs/results/2026/12-02/gfrp-optical-drift-spline-local-verification.json"
FREEZE = HERE/"freeze.json"
OUT = HERE/"results"
spec = importlib.util.spec_from_file_location("local_drift_spline", PRIOR/"run_spline_drift.py")
local = importlib.util.module_from_spec(spec)
spec.loader.exec_module(local)
first = local.first


def bind():
    plan = first.read(HERE/"protocol.json")
    pin = plan["parent_receipt_sha256"]
    first.need(first.digest(RECEIPT) == pin, "pinned sample-fit verification")
    proof = first.read(RECEIPT)
    inherited, frame, prior, original = local.bind()
    first.need(proof["status"] == proof["independent_audit"]["status"] == "PASS"
               and proof["byte_identical_replay"] and proof["independent_audit"]["attaining_proposals"] == 0
               and all(first.digest(OWNER/f) == h for f,h in proof["files_sha256"].items())
               and first.digest(PRIOR/"results/study.json") == proof["study_sha256"]
               and first.digest(PRIOR/"freeze.json") == proof["freeze_sha256"]
               and first.read(PRIOR/"freeze.json") == original, "preserved off-grid witness failures")
    files = ("protocol.json","README.md","run_spline_drift.py","propose_full.py")
    freeze = {"study":plan["study"],"parent_receipt_sha256":pin,"extra_source_sha256":{},
              "files_sha256":{p:first.digest(HERE/p) for p in files}}
    return inherited | plan, frame, prior, freeze


def evaluate(plan, frame, prior, archive, mark, literal=False):
    arm, = archive
    proposal, = arm["proposals"]
    need, Q = first.need, first.Q
    shifts = frame[-1]["pair_witness_then_second_shift"]
    need(arm["name"] == "archived" and list(map(Q,arm["shifts_mm"])) == shifts, "registered archived alignment")
    verified = {"attained":False,"reason":"no_solver_proposal"}
    upper = Q(prior["independent_image_witness"]["maximum_rate_per_mm2_per_1000_cycles"])
    if proposal["solver_status"] == 0:
        trial = first.Trial(plan,frame,shifts)
        checked = [list(map(Q,v)) for v in proposal["coefficients"]]
        verified, _ = trial.scan(checked,literal)
        if verified["attained"]:
            upper = min(upper,verified["adjacent_drift_per_mm2_per_1000_cycles"])
    lo = Q(prior["certificates"][0]["lower"]["drift_per_mm2_per_1000_cycles"])
    need(lo <= upper, "necessary and sufficient pure-drift bounds ordered")
    return mark | {"pure_drift_minimum_bracket_per_mm2_per_1000_cycles":[lo,upper],
                   "continuous_certificate":verified,"shifts_mm":shifts}


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    cli.add_argument("--proposal-sha256")
    args=cli.parse_args()
    plan,frame,prior,method=bind()
    if args.action=="seal":
        first.need(not OUT.exists(),"fresh continuous proposal study")
        first.claim(FREEZE,method)
        print(first.digest(FREEZE))
        return
    first.need(first.digest(FREEZE)==args.freeze_sha256 and first.read(FREEZE)==method,"pinned continuous proposal method")
    mark={"study":plan["study"],"freeze_sha256":args.freeze_sha256}
    study,archive=OUT/"study.json",OUT/"proposals.json"
    first.need(first.read(OUT/"first-attempt.json")==mark and first.digest(study)==args.study_sha256
               and first.digest(archive)==args.proposal_sha256,"pinned first continuous proposal")
    literal=args.action=="audit"
    outcome=evaluate(plan,frame,prior,first.read(archive),mark,literal)
    first.need(study.read_bytes()==first.encode(outcome),"same independent continuous certificate")
    if literal:
        proof=outcome["continuous_certificate"]
        rows=sum(c["pieces"] for c in proof.get("pair_ranges",{}).values())
        sys.stdout.buffer.write(first.encode({"status":"PASS","study_sha256":args.study_sha256,
                                              "attaining_proposals":int(proof["attained"]),
                                              "continuous_pieces_checked":rows}))
    else:
        print(args.study_sha256)


if __name__=="__main__":
    main()
