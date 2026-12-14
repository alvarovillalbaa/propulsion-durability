"""Read-only FND-01 bytes and exact AE03-to-AE05 artifact identity checks."""

from copy import deepcopy
import hashlib
import importlib.metadata
import json
from pathlib import Path

from research_contracts import validate
import research_contracts.validator as validator

AE05 = Path(__file__).resolve().parents[4]
AE03 = AE05.parent/"propulsion-architectures"


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check():
    assert Path(validator.__file__).resolve() == (AE05.parent/"research-contracts/src/research_contracts/validator.py").resolve()
    entries = [(AE03, "blade-stress-history-v1", "ae03-blade-stress-history-v1-handoff", "AE-03",
                "nominal-blade-stress-history/1.0.0"),
               (AE05, "closed-blade-cycles-v1", "ae05-closed-blade-cycles-v1-diagnostic", "AE-05",
                "closed-blade-cycle-exposure/1.0.0")]
    envelopes, tamper_rejections = [], 0
    for owner, name, identity, project, version in entries:
        path = owner/"docs/results/2026/11-16"/(name+".artifact.json")
        envelope = read(path)
        assert not validate(envelope, "artifact", root=owner)
        assert (envelope["artifact_id"], envelope["project_id"], envelope["producer_version"]) == (identity, project, version)
        assert envelope["evidence_class"] == "synthetic_fixture"
        for key, value in (("payload_sha256", "0"*64), ("payload_path", "../escape.json")):
            bad = deepcopy(envelope)
            bad[key] = value
            assert validate(bad, "artifact", root=owner)
            tamper_rejections += 1
        envelopes.append(envelope)
    handoff = read(AE03/envelopes[0]["payload_path"])
    diagnostic = read(AE05/envelopes[1]["payload_path"])
    assert handoff["producer_version"] == envelopes[0]["producer_version"]
    assert envelopes[1]["provenance"]["parent_artifact_ids"] == [envelopes[0]["artifact_id"]]
    assert diagnostic["handoff_manifest_sha256"] == envelopes[0]["payload_sha256"]
    assert len(handoff["slots"]) == len(diagnostic["slots"]) == 6
    for source, result in zip(handoff["slots"], diagnostic["slots"]):
        path = AE03/envelopes[0]["payload_path"]
        data = path.parent/source["file"]
        assert sha(data) == source["pin"]["payload_sha256"] and data.stat().st_size == source["pin"]["payload_bytes"]
        assert source["history_id"] == result["history_id"] == result["result"]["history_id"]
        assert result["result"]["schema_version"] == envelopes[1]["producer_version"]
        assert result["result"]["exchange_pin"] == source["pin"]
    return {"status": "PASS", "artifact_envelopes": 2, "linked_history_payloads": 6,
            "raw_digest_and_path_tamper_rejections": tamper_rejections,
            "exact_project_version_parent_handoff_identity": True,
            "dependencies": {name: importlib.metadata.version(name) for name in ("jsonschema", "referencing")},
            "validator_sha256": sha(AE05.parent/"research-contracts/src/research_contracts/validator.py"),
            "schema_sha256": {p.name: sha(p) for p in sorted((Path(validator.__file__).parent/"schemas").glob("*.json"))},
            "checker_sha256": sha(Path(__file__)), "new_measurements": 0,
            "physical_validation": False, "writes": 0,
            "scope": "FND01 conformance and explicit data bytes/identity; no physical or fatigue-life proof"}


if __name__ == "__main__":
    print(json.dumps(check(), sort_keys=True, allow_nan=False))
