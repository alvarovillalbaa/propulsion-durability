"""Verify the frozen GFRP coupling certificates in a confined source stage."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from verify_common_scale_export import OWNER, WRAPPER, digest, read, require

STUDY = OWNER / "successors/gfrp-front-coupling-v1"


def verify(freeze_pin, study_pin, runtimes):
    freeze, result = STUDY / "freeze.json", STUDY / "results/study.json"
    require(digest(freeze) == freeze_pin and digest(result) == study_pin, "pinned GFRP coupling inputs")
    method = read(freeze)
    paths = {OWNER / name: pin for name, pin in method["source_sha256"].items()}
    paths.update({STUDY / name: pin for name, pin in method["files_sha256"].items()})
    here = Path(__file__).resolve()
    paths.update({p: digest(p) for p in (here, result.with_name("first-attempt.json"))})
    paths.update({freeze: freeze_pin, result: study_pin})
    size = sum(path.stat().st_size for path in paths)
    require(size < 4 * 1024**2, "bounded export")
    entry = str((STUDY / "run_coupling.py").relative_to(OWNER))

    with TemporaryDirectory(prefix="ae05-coupling-proof-", dir="/private/tmp") as directory:
        stage = Path(directory)
        for src, pin in paths.items():
            path = src.relative_to(OWNER)
            require(src.resolve() == src and ".git" not in path.parts and digest(src) == pin, "confined exact input")
            dst = stage / path
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, dst)
            require(digest(dst) == pin, "matching staged bytes")
        require(not any(stage.rglob(".git")), "Gitless export")

        def action(name, freeze_arg=freeze_pin, study_arg=study_pin):
            command = [runtimes[name], "-I", "-S", "-B", "-c", WRAPPER, str(OWNER), entry, name,
                       "--freeze-sha256", freeze_arg, "--study-sha256", study_arg]
            return subprocess.run(command, cwd=stage, text=True, capture_output=True, timeout=120)

        with ThreadPoolExecutor(max_workers=2) as pool:
            replay, raw = pool.map(action, ("replay", "audit"))
        require(replay.returncode == raw.returncode == 0, replay.stderr + raw.stderr)
        audit = json.loads(raw.stdout)
        require(audit["status"] == "PASS" and
                all(case["status"] == "exact" for w in audit["summary"].values() for case in w.values()) and
                replay.stdout.strip() == audit["study_sha256"] == study_pin, "same exact coupling outcome")
        bad_freeze = action("replay", freeze_arg="0" * 64)
        bad_study = action("audit", study_arg="0" * 64)
        require(bad_freeze.returncode != 0 and "pinned GFRP coupling method" in bad_freeze.stderr
                and bad_study.returncode != 0 and "pinned GFRP coupling outcome" in bad_study.stderr,
                "incorrect pins refused")

        staged = stage / result.relative_to(OWNER)
        changed = read(staged)
        changed["windows"]["full"]["40_Nm"]["clock"]["rate_upper"] = "2"
        staged.unlink()
        staged.write_text(json.dumps(changed), encoding="utf-8")
        changed_pin = digest(staged)
        false_rate = action("audit", study_arg=changed_pin)
        require(changed_pin != study_pin and false_rate.returncode != 0
                and "same exact minimum reciprocal rate" in false_rate.stderr,
                "changed rate rejected even with a matching digest")
    require(not stage.exists() and all(digest(src) == pin for src, pin in paths.items()), "export removed and inputs retained")
    return {"status": "PASS", "freeze_sha256": freeze_pin, "study_sha256": study_pin, "byte_identical_replay": True,
            "independent_audit": audit, "gitless": True, "source_files": len(paths), "logical_source_bytes": size,
            "temporary_export_removed": True, "denial_probes_per_process": 6,
            "negative_controls": {"wrong_freeze_and_study_pins": 2, "rehashed_false_rate": 1},
            "files_sha256": {str(src.relative_to(OWNER)): pin for src, pin in paths.items()},
            "runtimes": {name: subprocess.check_output([p, "--version"], text=True).strip()
                         for name, p in runtimes.items()}}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    cli.add_argument("--replay-python", required=True)
    cli.add_argument("--audit-python", default=sys.executable)
    args = cli.parse_args()
    print(json.dumps(verify(args.freeze_sha256, args.study_sha256,
                            {"replay": args.replay_python, "audit": args.audit_python}), sort_keys=True, indent=2))
