"""Verify a bounded copy of the actual uncommitted successor, without Git/network."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def check():
    paths = [*sorted((ROOT/"src/propulsion_durability").glob("*.py")), ROOT/"examples/model.json",
             HERE/"causal_observation.py", HERE/"diagnose.py", HERE/"protocol.json", Path(__file__),
             *sorted((HERE/"tests").glob("*.py")), HERE/"results/diagnostic.json"]
    total = sum(p.stat().st_size for p in paths)
    if total > 2*1024*1024:
        raise ValueError("successor export exceeds explicit 2 MiB bound")
    binding = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    with tempfile.TemporaryDirectory(prefix="ae05-observation-v2-") as temporary:
        temp = Path(temporary)
        target = temp/"source"
        for path in paths:
            destination = target/path.relative_to(ROOT)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, destination)
        if (target/".git").exists():
            raise ValueError("export unexpectedly contains Git metadata")
        block = temp/"block"
        block.mkdir()
        (block/"sitecustomize.py").write_text(
            "import socket\n"
            "class DeniedSocket(socket.socket):\n"
            " def __init__(self,*a,**k): raise RuntimeError('AE05-v2 network disabled')\n"
            "def deny(*a,**k): raise RuntimeError('AE05-v2 network disabled')\n"
            "socket.socket=DeniedSocket\nsocket.create_connection=deny\nsocket.getaddrinfo=deny\n")
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1",
               "PYTHONPATH": os.pathsep.join((str(block), str(target/"src"),
                                             str(target/"successors/causal-observation-v2")))}
        commands = [["-m", "unittest", "discover", "-s", "successors/causal-observation-v2/tests"],
                    ["successors/causal-observation-v2/diagnose.py", "--check"],
                    ["-c", "import socket; socket.socket()"]]
        logs = []
        for index, command in enumerate(commands):
            result = subprocess.run([sys.executable, "-B", *command], cwd=target, env=env,
                                    capture_output=True, text=True, timeout=60)
            expected = 1 if index == len(commands)-1 else 0
            if result.returncode != expected:
                raise ValueError({"command": command, "stderr": result.stderr[-1500:]})
            if index == len(commands)-1 and "AE05-v2 network disabled" not in result.stderr:
                raise ValueError("negative probe failed for an unrelated reason")
            log = {"command": command, "exit_code": result.returncode, "expected_exit_code": expected}
            if index == 1:
                report = json.loads(result.stdout)
                log.update(diagnostic_slots=report["scheduled_count"],
                           successor_status_counts=report["successor_status_counts"])
            else:
                log["stderr_tail"] = result.stderr[-800:]
            logs.append(log)
    return {"status": "PASS", "gitless": True, "source_sha256": binding,
            "copied_files": len(paths), "source_bytes": total,
            "python": sys.version, "commands": logs, "network": "socket subclass and DNS denied",
            "temporary_resources_removed": not temp.exists(), "fresh_installation": False,
            "scope": "New causal observation successor, its tests and diagnostic; not a re-export of all old studies"}


if __name__ == "__main__":
    print(json.dumps(check(), sort_keys=True, indent=2, allow_nan=False))
