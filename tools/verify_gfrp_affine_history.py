"""Verify continuous affine history certificates in a bounded Gitless stage."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_common_scale_export import OWNER, WRAPPER, digest, read, require

STUDY = OWNER/"successors/gfrp-front-affine-history-v1"


def verify(freeze_pin,study_pin,runtimes):
    freeze,result = STUDY/"freeze.json",STUDY/"results/study.json"
    require(digest(freeze) == freeze_pin and digest(result) == study_pin,"pinned GFRP affine history inputs")
    method = read(freeze)
    sources = {OWNER / name:pin for name,pin in method["source_sha256"].items()}
    sources.update({STUDY / name:pin for name,pin in method["files_sha256"].items()})
    here = Path(__file__).resolve()
    sources.update({path:digest(path) for path in (result.with_name("first-attempt.json"),here,here.with_name("verify_common_scale_export.py"))})
    sources.update({freeze:freeze_pin,result:study_pin})
    total = sum(path.stat().st_size for path in sources)
    require(total < 4*1024**2,"bounded export")
    entry = str((STUDY/"run_history.py").relative_to(OWNER))
    with TemporaryDirectory(prefix="ae05-affine-history-proof-",dir="/private/tmp") as directory:
        stage = Path(directory)
        for path,pin in sources.items():
            relative = path.relative_to(OWNER)
            require(path.resolve() == path and ".git" not in relative.parts and digest(path) == pin,"confined exact input")
            target = stage/relative
            target.parent.mkdir(parents=True,exist_ok=True)
            os.link(path,target)
            require(digest(target) == pin,"matching linked bytes")
        require(not any(stage.rglob(".git")),"Gitless export")

        def action(name):
            command = [runtimes[name],"-I","-S","-B","-c",WRAPPER,str(OWNER),entry,name,
                       "--freeze-sha256",freeze_pin,"--study-sha256",study_pin]
            got = subprocess.run(command,cwd=stage,text=True,capture_output=True,timeout=120)
            require(got.returncode == 0,got.stderr)
            command[-3 if name == "replay" else -1] = "0" * 64
            bad = subprocess.run(command,cwd=stage,text=True,capture_output=True,timeout=20)
            require(bad.returncode != 0 and "pinned GFRP affine history" in bad.stderr,"incorrect pin refused")
            return got.stdout.strip()

        with ThreadPoolExecutor(max_workers=2) as pool:
            replay,raw = pool.map(action,("replay","audit"))
    audit = json.loads(raw)
    require(audit["status"] == "PASS" and replay == audit["study_sha256"] == study_pin,"verified exact outcome and audit")
    require(not stage.exists() and all(digest(src) == pin for src,pin in sources.items()),"export removed and inputs retained")
    return {"status":"PASS","freeze_sha256":freeze_pin,"study_sha256":study_pin,"byte_identical_replay":True,
            "independent_audit":audit,"gitless":True,"source_files":len(sources),"logical_source_bytes":total,
            "payload_bytes_copied":0,"temporary_export_removed":True,"denial_probes_per_process":6,
            "wrong_pin_controls":{"replay":"freeze","audit":"study"},
            "files_sha256":{str(src.relative_to(OWNER)):pin for src,pin in sources.items()},
            "runtimes":{name:subprocess.check_output([p,"--version"],text=True).strip() for name,p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256",required=True)
    cli.add_argument("--study-sha256",required=True)
    cli.add_argument("--replay-python",required=True)
    cli.add_argument("--audit-python",default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256,args.study_sha256,
                            {"replay":args.replay_python,"audit":args.audit_python}),sort_keys=True,indent=2))
