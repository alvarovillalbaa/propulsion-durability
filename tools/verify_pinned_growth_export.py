"""Verify a frozen GFRP successor from a bounded read-only source tree."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from verify_common_scale_export import OWNER, WRAPPER, digest, read, require


def verify(study, freeze_pin, study_pin, runtimes):
    require(study.parent == OWNER / "successors" and study.resolve() == study, "local successor directory")
    freeze, result = study / "freeze.json", study / "results/study.json"
    require(digest(freeze) == freeze_pin and digest(result) == study_pin, "pinned growth method and result")
    method = read(freeze)
    files = {OWNER / p: h for p,h in method["source_sha256"].items()}
    files.update({study / n: h for n,h in method["files_sha256"].items()})
    first, tool = study / "results/first-attempt.json", Path(__file__).resolve()
    wrapper = tool.with_name("verify_common_scale_export.py")
    files.update({freeze: freeze_pin, result: study_pin, first: digest(first), tool: digest(tool), wrapper: digest(wrapper)})
    runner, = (study / n for n in method["files_sha256"] if n.startswith("run_") and n.endswith(".py"))
    size = 0
    for path, want in files.items():
        require(path.resolve() == path and path.is_relative_to(OWNER) and ".git" not in path.relative_to(OWNER).parts
                and digest(path) == want, "confined pinned sources")
        size += path.stat().st_size
    require(size < 8 * 1024**2, "bounded input stage")
    with TemporaryDirectory(prefix="ae05-pinned-growth-", dir="/private/tmp") as temp:
        stage = Path(temp)
        for src, want in files.items():
            path = stage / src.relative_to(OWNER)
            path.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, path)
            require(digest(path) == want, "identical staged sources")
        require(not any(stage.rglob(".git")), "Gitless stage")

        def action(name):
            cmd = [runtimes[name], "-I", "-S", "-B", "-c", WRAPPER, str(OWNER), str(runner.relative_to(OWNER)), name,
                   "--freeze-sha256", freeze_pin, "--study-sha256", study_pin]
            result = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=240)
            require(result.returncode == 0, result.stderr)
            idx, label = (-3, "freeze") if name == "replay" else (-1, "study")
            cmd[idx] = "0" * 64
            negative = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=20)
            errors = negative.stderr.strip().splitlines()
            require(negative.returncode != 0 and errors and "pinned " in errors[-1] and errors[-1].endswith(f" {label}"),
                    "wrong pin rejected")
            return result.stdout.strip()

        with ThreadPoolExecutor(max_workers=2) as pool:
            replay, raw = pool.map(action, ("replay", "audit"))
    audit = json.loads(raw)
    require(replay == audit["study_sha256"] == study_pin and audit["status"] == "PASS", "exact replay and audit")
    require(not stage.exists() and all(digest(src) == h for src,h in files.items()), "stage removed and inputs retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "byte_identical_replay": True,
            "independent_audit": audit, "gitless": True, "wrong_pin_controls": {"replay": "freeze", "audit": "study"},
            "denial_probes_per_process": 6, "source_files": len(files), "logical_source_bytes": size, "payload_bytes_copied": 0,
            "temporary_export_removed": True, "files_sha256": {str(src.relative_to(OWNER)): h for src,h in files.items()},
            "runtimes": {k: subprocess.check_output([p, "--version"], text=True).strip() for k,p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--successor", required=True)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", required=True)
    args = cli.parse_args()
    print(json.dumps(verify(OWNER / "successors" / args.successor, args.freeze_sha256, args.study_sha256,
                            {"replay": args.replay_python, "audit": args.audit_python}), sort_keys=True, indent=2))
