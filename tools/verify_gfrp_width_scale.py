"""Verify the frozen nominal-width conversion without network, writes or Git."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_common_scale_export import OWNER,WRAPPER,digest,read,require

STUDY = OWNER/"successors/gfrp-width-scale-v1"
FIDUCIAL_PROOF = OWNER/"docs/results/2026/12-03/gfrp-fiducial-transfer-verification.json"
DECODER = OWNER/"successors/crack-front-raw-registration-v1"


def verify(freeze_pin,study_pin,runtimes):
    freeze,result = STUDY/"freeze.json",STUDY/"results/study.json"
    first = result.with_name("first-attempt.json")
    require(digest(freeze) == freeze_pin and digest(result) == study_pin,"pinned width-scale inputs")
    method = read(freeze)
    paths = {OWNER / name:pin for name,pin in method["source_sha256"].items()}
    paths.update({STUDY / name:pin for name,pin in method["files_sha256"].items()})
    require(digest(FIDUCIAL_PROOF) == paths[FIDUCIAL_PROOF],"same pinned sources for inherited imports")
    inherited = read(FIDUCIAL_PROOF)["files_sha256"]
    for name in ("run_raw.py","gray_png.py","markers.py"):
        src = DECODER/name
        paths[src] = inherited[str(src.relative_to(OWNER))]
    here = Path(__file__).resolve()
    paths.update({p:digest(p) for p in (first,here,here.with_name("verify_common_scale_export.py"))})
    paths.update({freeze:freeze_pin,result:study_pin})
    size = sum(path.stat().st_size for path in paths)
    require(size < 6*1024**2,"bounded linked source stage")
    entry = str((STUDY/"run_width.py").relative_to(OWNER))
    with TemporaryDirectory(prefix="ae05-width-scale-",dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src,pin in paths.items():
            path = src.relative_to(OWNER)
            require(src.resolve() == src and ".git" not in path.parts and digest(src) == pin,"confined original bytes")
            dst = stage/path
            dst.parent.mkdir(parents=True,exist_ok=True)
            os.link(src,dst)
            require(digest(dst) == pin,"matching staged bytes")
        require(not any(stage.rglob(".git")),"Gitless stage")

        def action(name):
            cmd = [runtimes[name],"-I","-S","-B","-c",WRAPPER,str(OWNER),entry,name,
                   "--freeze-sha256",freeze_pin,"--study-sha256",study_pin]
            got = subprocess.run(cmd,cwd=stage,text=True,capture_output=True,timeout=60)
            require(got.returncode == 0,got.stderr)
            cmd[-3 if name == "replay" else -1] = "0"*64
            bad = subprocess.run(cmd,cwd=stage,text=True,capture_output=True,timeout=20)
            require(bad.returncode != 0 and "pinned width-scale" in bad.stderr,"incorrect input pin refused")
            return got.stdout.strip()

        with ThreadPoolExecutor(max_workers=2) as pool:
            replay,raw = pool.map(action,("replay","audit"))
    audit = json.loads(raw)
    require(replay == audit["study_sha256"] == study_pin and audit["status"] == "PASS","same exact study and audit")
    require(not stage.exists() and all(digest(src) == pin for src,pin in paths.items()),"stage removed and inputs retained")
    return {"status":"PASS","freeze_sha256":freeze_pin,"study_sha256":study_pin,"byte_identical_replay":True,
            "independent_audit":audit,"gitless":True,"source_files":len(paths),"logical_source_bytes":size,
            "payload_bytes_copied":0,"temporary_export_removed":True,"denial_probes_per_process":6,
            "wrong_pin_controls":{"replay":"freeze","audit":"study"},
            "files_sha256":{str(src.relative_to(OWNER)):pin for src,pin in paths.items()},
            "runtimes":{k:subprocess.check_output([p,"--version"],text=True).strip() for k,p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256",required=True)
    cli.add_argument("--study-sha256",required=True)
    cli.add_argument("--replay-python",required=True)
    cli.add_argument("--audit-python",default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256,args.study_sha256,
                            {"replay":args.replay_python,"audit":args.audit_python}),sort_keys=True,indent=2))
