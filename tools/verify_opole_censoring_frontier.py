"""Replay and independently audit the continuous fatigue frontier offline."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_common_scale_export import OWNER, WRAPPER, digest, read, require

STUDY = OWNER / "successors/opole-censoring-frontier-v1"


def verify(freeze_pin, study_pin, runtimes):
    freeze = STUDY / "freeze.json"
    require(digest(freeze) == freeze_pin, "pinned fatigue-frontier method")
    method = read(freeze)
    paths = {OWNER / p:h for p,h in method["source_sha256"].items()}
    paths.update({STUDY / n:h for n,h in method["files_sha256"].items()})
    first = STUDY / "results/first-attempt.json"
    paths.update({freeze:freeze_pin, STUDY/"results/study.json":study_pin, first:digest(first)})
    verifier = Path(__file__).resolve()
    wrapper = verifier.with_name("verify_common_scale_export.py")
    paths.update({verifier:digest(verifier), wrapper:digest(wrapper)})
    size = sum(path.stat().st_size for path in paths)
    require(size < 4*1024**2, "bounded workbook and exact subset certificates")
    with TemporaryDirectory(prefix="ae05-opole-frontier-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src, pin in paths.items():
            require(src.resolve() == src and src.is_relative_to(OWNER) and
                    ".git" not in src.relative_to(OWNER).parts and digest(src) == pin, "confined verified payload")
            dest = stage / src.relative_to(OWNER)
            dest.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, dest)
            require(digest(dest) == pin, "same staged input")
        require(not any(stage.rglob(".git")), "Gitless source stage")
        entry = str((STUDY/"run_frontier.py").relative_to(OWNER))

        def verify_action(action):
            command = [runtimes[action],"-I","-S","-B","-c",WRAPPER,str(OWNER),entry,action,
                       "--freeze-sha256",freeze_pin,"--study-sha256",study_pin]
            got = subprocess.run(command, cwd=stage, text=True, capture_output=True, timeout=240)
            require(got.returncode == 0, got.stderr)
            command[-3 if action == "replay" else -1] = "0" * 64
            bad = subprocess.run(command, cwd=stage, text=True, capture_output=True, timeout=20)
            require(bad.returncode != 0 and "pinned fatigue-frontier" in bad.stderr, "incorrect pin rejected")
            return got.stdout.strip()

        with ThreadPoolExecutor(max_workers=2) as pool:
            replay, independent = pool.map(verify_action, ("replay","audit"))
    audit = json.loads(independent)
    require(replay == study_pin and audit["status"] == "PASS" and audit["study_sha256"] == study_pin,
            "exact replay and independent coverage")
    require(not stage.exists() and all(digest(src) == h for src,h in paths.items()), "removed stage and retained inputs")
    return {"status":"PASS", "freeze_sha256":freeze_pin, "study_sha256":study_pin, "exact_replay":True,
            "independent_audit":audit, "wrong_pin_controls":{"replay":"freeze", "audit":"study"},
            "source_files":len(paths), "logical_bytes":size, "payload_bytes_copied":0, "gitless":True,
            "temporary_export_removed":True, "denial_probes_per_process":6,
            "files_sha256":{str(src.relative_to(OWNER)):h for src,h in paths.items()},
            "runtimes":{k:subprocess.check_output([p,"--version"],text=True).strip() for k,p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256,args.study_sha256,
                            {"replay":args.replay_python,"audit":args.audit_python}),sort_keys=True,indent=2))
