"""Verify the higher-resolution local-polynomial proposal archive."""

import argparse
import importlib.util
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PRIOR = HERE.with_name("gfrp-optical-drift-spline-v1")
RECEIPT = OWNER/"docs/results/2026/12-02/gfrp-optical-drift-spline-first-verification.json"
FREEZE = HERE/"freeze.json"
OUT = HERE/"results"
spec = importlib.util.spec_from_file_location("first_drift_spline", PRIOR/"run_spline_drift.py")
first = importlib.util.module_from_spec(spec)
spec.loader.exec_module(first)


def bind():
    plan = first.read(HERE/"protocol.json")
    pin = plan["parent_receipt_sha256"]
    first.need(first.digest(RECEIPT) == pin, "pinned first spline verification")
    proof = first.read(RECEIPT)
    inherited, frame, prior, original = first.bind()
    first.need(proof["status"] == proof["independent_audit"]["status"] == "PASS"
               and proof["byte_identical_replay"] and proof["independent_audit"]["attaining_proposals"] == 0
               and all(first.digest(OWNER/f) == h for f,h in proof["files_sha256"].items())
               and first.digest(PRIOR/"results/study.json") == proof["study_sha256"]
               and first.load_method(proof["freeze_sha256"]) == original, "preserved first numerical failures")
    files = ("protocol.json", "README.md", "run_spline_drift.py", "propose_local.py")
    freeze = {"study": plan["study"], "parent_receipt_sha256": pin, "extra_source_sha256": {},
              "files_sha256": {p:first.digest(HERE/p) for p in files}}
    return inherited | plan, frame, prior, freeze


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    cli.add_argument("--proposal-sha256")
    args = cli.parse_args()
    plan,frame,prior,method = bind()
    if args.action == "seal":
        first.need(not OUT.exists(), "fresh local spline study")
        first.claim(FREEZE,method)
        print(first.digest(FREEZE))
        return
    first.need(first.digest(FREEZE) == args.freeze_sha256 and first.read(FREEZE) == method, "pinned local spline method")
    mark={"study":plan["study"],"freeze_sha256":args.freeze_sha256}
    study,archive=OUT/"study.json",OUT/"proposals.json"
    first.need(first.read(OUT/"first-attempt.json")==mark and first.digest(study)==args.study_sha256
               and first.digest(archive)==args.proposal_sha256,"pinned first local result and proposals")
    literal=args.action=="audit"
    value=first.result(plan,frame,prior,first.read(archive),mark,literal)
    first.need(study.read_bytes()==first.encode(value),"same complete continuous witness proofs")
    if literal:
        rows=[v for t in value["templates"] for v in t["certificates"]]
        sys.stdout.buffer.write(first.encode({"status":"PASS","study_sha256":args.study_sha256,
                                              "attaining_proposals":sum(v["attained"] for v in rows),
                                              "continuous_pieces_checked":sum(c["pieces"] for v in rows for c in v.get("pair_ranges",{}).values())}))
    else:
        print(args.study_sha256)


if __name__=="__main__":
    main()
