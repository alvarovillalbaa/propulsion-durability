"""FND-01 payload handoffs and standalone model/observation examples."""

import argparse
from study import ROOT,ARMS,read,write,sha,encoded,digest,check_freeze
from propulsion_durability.data import observe
from propulsion_durability.models import predict
from propulsion_durability.policy import envelope

LIMITS=["Authored synthetic proxy, not physical service life or approved limits",
        "Intervals not established calibrated under regime shift; catastrophic modes unbounded",
        "Policy-v2 correction is descriptive; no empirical or certification evidence"]


def build():
    freeze=check_freeze("main");p=read("experiments/main-protocol.json");s=read("results/main/study.json.gz")
    units=read("data/main/histories.json.gz");docs={}
    def content_sha(path):return digest(encoded(docs[path])) if path in docs else sha(path)
    def ref(name,path,scope="payload"):return {"artifact_id":"ae05-"+name,"locator":path,"sha256":content_sha(path),"hash_scope":scope}
    u=next(u for u in units if u["split"]=="evaluation")
    docs["examples/model.json"]=s["model"];docs["examples/observation.json"]=observe(u,1800)
    health=predict(s["model"],observe(u,1800),"hybrid")
    docs["examples/health.json"]=health
    docs["examples/envelopes.json"]={"schema":"ae05-envelopes-v1","unit_id":u["unit_id"],"observation_cutoff_s":1800,
        "health":ref("health","examples/health.json"),"regions":[envelope(health,330,.8),envelope(health,395,.8),envelope(health,330,1.7)],"limitations":LIMITS}
    paths={"histories":"data/main/histories.json.gz","splits":"splits/main.json","model":"examples/model.json",
           "health":"examples/health.json","envelopes":"examples/envelopes.json","policies":"results/main/policy-v2.json.gz",
           "analysis":"reports/main/analysis-v2.json","figure":"reports/main/error.svg"}
    for name,path in paths.items():
        docs[f"results/contracts/{name}.artifact.json"]={"schema_version":"0.1.0","artifact_id":"ae05-"+name,"project_id":"AE-05",
            "artifact_type":"prognostics-"+name,"producer_version":"0.1.0","payload_path":path,"payload_sha256":content_sha(path),
            "payload_schema":"urn:ae05:"+name+":v1","evidence_class":"synthetic_fixture",
            "units":{"time_s":"s","temperature_K":"K","power_W":"W","energy_J":"J","proxy":"1"},
            "provenance":{"source_refs":["docs/sources/AE-05-propulsion-durability.md","data_cards/toy-v1.json"],
                          "created_at":freeze["frozen_at"],"producer_revision":freeze["code_revision"],"parent_artifact_ids":[]},"limitations":LIMITS}
    dataset={"schema_version":"0.1.0","dataset_id":"ae05-units-v1","project_id":"AE-05","payload":ref("histories",paths["histories"]),
        "source_url":"urn:ae05:authored:toy-v1","source_version":"1","accessed_on":"2026-11-05","evidence_class":"synthetic_fixture",
        "rights":{"status":"permission_confirmed","basis":"Authored fixtures under user-authorized private research","allowed_uses":["private research","offline reproduction"],"redistribution":"requires_review"},
        "sensitivity":"synthetic_only","row_count":len(units),
        "splits":[{"name":split,"record_ids":ids} for split,ids in read("splits/main.json").items()],
        "split_policy":{"grouping_key":"complete component unit","time_policy":"causal prefix at 600/1800/3600 s; future labels excluded",
                        "deduplication_policy":"disjoint stable unit IDs across pilot/train/calibration/evaluation",
                        "holdout_access_policy":"no fitting or retuning on evaluation; transfer regime absent from training/calibration"},
        "parent_dataset_ids":[],"limitations":LIMITS}
    docs["results/contracts/dataset.json"]=dataset
    evaluation=[u for u in units if u["split"]=="evaluation"]
    experiment={"schema_version":"0.1.0","experiment_id":"ae05-main-v1","project_id":"AE-05","study_stage":"fixture",
        "protocol_id":p["protocol_id"],"protocol_sha256":sha("experiments/main-protocol.json"),"code_revision":freeze["code_revision"],
        "dependency_lock_sha256":sha("environment.json"),"input_artifacts":[ref("histories",paths["histories"]),ref("splits",paths["splits"])],
        "input_manifests":[ref("dataset-manifest","results/contracts/dataset.json","manifest")],
        "arms":[{"arm_id":arm,"kind":"classical","configuration_ref":"experiments/main-protocol.json","configuration_sha256":sha("experiments/main-protocol.json"),
                 "budget":{"max_model_calls":0,"max_tool_calls":0,"max_input_tokens":0,"max_output_tokens":0,"max_wall_time_ms":120000,"max_spend":{"amount":0,"currency":"EUR"}}} for arm in ARMS],
        "scenario_ids":[u["unit_id"] for u in evaluation],"seed_policy":"710000 plus stable unit number","repetitions_per_scenario":1,
        "independent_unit":"synthetic component unit","split_policy":p["split_policy"],
        "metrics":[{"metric_id":"transfer-rul-mae","definition":"Early transfer-regime RUL absolute error, known uncensored unit pairs only; retain unscored labels in counts","unit":"s","direction":"minimize","denominator":"known uncensored transfer units at 600 s cutoff","aggregation":"mean"}],
        "primary_metric_id":"transfer-rul-mae","failure_policy":p["failure_policy"],"analysis_plan":p["analysis"],"stopping_rule":p["stopping"],"limitations":LIMITS}
    docs["results/contracts/experiment.json"]=experiment
    from statistics import mean
    for arm in ARMS:
        rows=[r for r in s["forecasts"] if r["arm"]==arm and r["cutoff_s"]==600 and r["regime"]=="transfer" and r["fault"]=="none"]
        scored=[r for r in rows if r.get("absolute_error_s") is not None]
        docs[f"results/contracts/{arm}.result.json"]={"schema_version":"0.1.0","result_id":"ae05-"+arm,"project_id":"AE-05",
            "experiment_id":experiment["experiment_id"],"arm_id":arm,"metric_id":"transfer-rul-mae","evidence_class":"synthetic_fixture",
            "scheduled_count":len(rows),"attempted_count":len(rows),"unattempted_count":0,"unattempted_reasons":[],
            "valid_count":len(scored),"failed_count":len(rows)-len(scored),"independent_unit_count":len(scored),
            "estimate":{"status":"reported","value":mean(r["absolute_error_s"] for r in scored),"unit":"s","method":"Per-unit early transfer MAE; primary paired contrast and bootstrap in analysis"},
            "failures":[{"type":"unknown_or_censored_label_unscored","count":len(rows)-len(scored)}] if len(rows)!=len(scored) else [],
            "analysis_artifact":ref("analysis",paths["analysis"]),"limitations":LIMITS}
    docs["results/contracts/bundle.json"]={"dataset":dataset,"experiment":experiment,"result":docs["results/contracts/hybrid.result.json"],
        "bindings":{"protocol":{"locator":"experiments/main-protocol.json","sha256":sha("experiments/main-protocol.json")},
                    "dependency_lock":{"locator":"environment.json","sha256":sha("environment.json")}}}
    return docs


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--check",action="store_true");a=p.parse_args()
    for path,obj in build().items():
        if a.check:
            if (ROOT/path).read_bytes()!=encoded(obj):raise ValueError("handoff differs: "+path)
        else:write(path,obj)
    print("FND-01 handoffs reproduced")
