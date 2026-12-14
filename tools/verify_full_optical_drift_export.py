"""Verify the frozen proposal constrained over every literal image interval."""

import argparse
import json
from pathlib import Path
import sys

import verify_optical_drift_spline_export as stage


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256",required=True)
    cli.add_argument("--study-sha256",required=True)
    cli.add_argument("--proposal-sha256",required=True)
    cli.add_argument("--replay-python",required=True)
    cli.add_argument("--audit-python",default=sys.executable)
    args=cli.parse_args()
    stage.STUDY=stage.OWNER/"successors/gfrp-optical-drift-spline-v1.2"
    stage.RECEIPT=stage.OWNER/"docs/results/2026/12-02/gfrp-optical-drift-spline-local-verification.json"
    proof=stage.verify(args.freeze_sha256,args.study_sha256,args.proposal_sha256,
                       {"replay":args.replay_python,"audit":args.audit_python})
    tool=Path(__file__).resolve()
    proof["files_sha256"][str(tool.relative_to(stage.OWNER))]=stage.digest(tool)
    print(json.dumps(proof,sort_keys=True,indent=2))
