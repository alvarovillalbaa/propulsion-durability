"""Post-capture in-place isolation check, not a source export or new experiment.

Run from any directory with an existing interpreter:
  python3.12 -I -B /path/to/check_blade_exchange_isolated.py

Only the consumer directory is added to the isolated Python path. Socket/DNS
APIs refuse use. The exact first diagnostic must replay without importing the
producer's mechanics modules. No files, copied source or environments are made.
This is an API-denial check of trusted code, not a kernel network sandbox.
"""

import hashlib
import json
import os
from pathlib import Path
import runpy
import socket
import sys
import tempfile


SOURCE_SHA256 = "872c15bcd01bcbe7bbc3b9c007a8063fbadee6bd649a6af0a5c6e6b9cbf06eef"
FREEZE_SHA256 = "0635bf1015e7079cdc32b47f5a102424f82699a420845ab54febd39b10f5dcd8"
DIAGNOSTIC_SHA256 = "40c63a5732281d1308837cd66d8419037b994402f9d9679d1e57bc7a76cae50f"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def deny(*args, **kwargs):
    raise RuntimeError("socket/DNS APIs denied for in-place replay")


def main():
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        raise RuntimeError("Run without -O and with -I -B")
    owner = Path(__file__).resolve().parents[4]
    consumer = owner / "successors/closed-blade-cycles-v1"
    assert sha(consumer / "closed_blade_cycles.py") == SOURCE_SHA256
    assert sha(consumer / "freeze.json") == FREEZE_SHA256
    assert sha(consumer / "results/diagnostic.json") == DIAGNOSTIC_SHA256
    for name in ("socket", "create_connection", "getaddrinfo", "gethostbyname",
                 "gethostbyname_ex", "gethostbyaddr"):
        setattr(socket, name, deny)
    os.chdir(tempfile.gettempdir())
    sys.path.insert(0, str(consumer))
    sys.argv = [str(consumer / "study.py"), "check"]
    runpy.run_path(str(consumer / "study.py"), run_name="__main__")
    forbidden = ("blade_stress_history", "spanwise_blade", "nasa6061_reference",
                 "propeller_materials", "propulsion_architectures")
    assert not any(part in name for name in sys.modules for part in forbidden)
    result = json.loads((consumer / "results/diagnostic.json").read_bytes())
    assert len(result["slots"]) == 6 and all(row["status"] == "counted" for row in result["slots"])
    assert len(result["fixture_invariants"]) == 12 and all(result["fixture_invariants"].values())
    assert all(result[key] is None for key in ("qualified_fatigue_curve", "physical_Miner_damage", "remaining_life"))
    assert sha(consumer / "results/diagnostic.json") == DIAGNOSTIC_SHA256
    print(json.dumps({"status": "PASS_IN_PLACE_ISOLATION", "slots": 6, "invariants": 12,
                      "AE03_modules_imported": False, "socket_DNS_APIs_denied": True,
                      "source_files_copied": 0, "new_environment": False,
                      "diagnostic_sha256": DIAGNOSTIC_SHA256}, sort_keys=True))


if __name__ == "__main__":
    main()
