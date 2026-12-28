"""Verify three-role programme calibration in a confined Gitless stage."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_common_scale_export import OWNER, WRAPPER, digest, read, require

STUDY = OWNER/"successors/opole-programme-calibration-v1"
RECEIPT = OWNER/"docs/results/2026/12-03/opole-separate-mean-weights-verification.json"


def verify(freeze_pin,study_pin,runtimes):
    freeze = STUDY/"freeze.json"
    require(digest(freeze) == freeze_pin,"pinned programme calibration method")
    method = read(freeze)
    pin = method["separate_weight_verification_sha256"]
    require(digest(RECEIPT) == pin,"pinned parent fit")
    paths = {OWNER/p:h for p,h in read(RECEIPT)["files_sha256"].items()}
    first = STUDY/"results/first-attempt.json"
    paths.update({RECEIPT:pin,freeze:freeze_pin,STUDY/"results/study.json":study_pin,first:digest(first)})
    paths.update({STUDY/name:h for name,h in method["files_sha256"].items()})
    for path in (Path(__file__).resolve(),Path(__file__).resolve().with_name("verify_common_scale_export.py")):
        paths[path] = digest(path)
    for src,expected in paths.items():
        require(src.resolve() == src and src.is_relative_to(OWNER) and ".git" not in src.relative_to(OWNER).parts
                and digest(src) == expected,"confined verified inputs")
    size = sum(path.stat().st_size for path in paths)
    with TemporaryDirectory(prefix="ae05-opole-programme-calibration-",dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src,expected in paths.items():
            path = stage/src.relative_to(OWNER)
            path.parent.mkdir(parents=True,exist_ok=True)
            os.link(src,path)
            require(digest(path) == expected,"identical source bytes")
        require(not any(stage.rglob(".git")),"Gitless stage")

        def verify_action(action):
            entry = str((STUDY/"run_programme_calibration.py").relative_to(OWNER))
            cmd = [runtimes[action],"-I","-S","-B","-c",WRAPPER,str(OWNER),entry,action,
                   "--freeze-sha256",freeze_pin,"--study-sha256",study_pin]
            got = subprocess.run(cmd,cwd=stage,text=True,capture_output=True,timeout=600)
            require(got.returncode == 0,got.stderr)
            evidence = None
            if action == "audit":
                evidence = json.loads(got.stdout)
                require(evidence["status"] == "PASS" and evidence["study_sha256"] == study_pin,"pinned independent audit")
                index = -1
            else:
                require(got.stdout.strip() == study_pin,"byte-identical outcome")
                index = -3
            cmd[index] = "0"*64
            bad = subprocess.run(cmd,cwd=stage,text=True,capture_output=True,timeout=30)
            require(bad.returncode != 0 and "pinned" in bad.stderr,"incorrect pin rejected")
            return evidence

        with ThreadPoolExecutor(max_workers=2) as pool:
            replay,audit = pool.map(verify_action,("replay","audit"))
    require(replay is None and audit is not None and not stage.exists() and all(digest(src) == h for src,h in paths.items()),
            "stage removed and inputs retained")
    return {"status":"PASS","freeze_sha256":freeze_pin,"study_sha256":study_pin,"byte_identical_replay":True,
            "independent_audit":audit,"wrong_pin_controls":{"replay":"freeze","audit":"study"},
            "source_files":len(paths),"logical_bytes":size,"payload_bytes_copied":0,"gitless":True,
            "temporary_export_removed":True,"denial_probes_per_process":6,
            "files_sha256":{str(src.relative_to(OWNER)):h for src,h in paths.items()},
            "runtimes":{k:subprocess.check_output([p,"--version"],text=True).strip() for k,p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256",required=True)
    cli.add_argument("--study-sha256",required=True)
    cli.add_argument("--replay-python",required=True)
    cli.add_argument("--audit-python",default=sys.executable)
    args = cli.parse_args()
    result = verify(args.freeze_sha256,args.study_sha256,{"replay":args.replay_python,"audit":args.audit_python})
    print(json.dumps(result,sort_keys=True,indent=2))
