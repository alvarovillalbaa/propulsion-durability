"""Cross-interpreter normalized numeric comparison; discrete fields stay exact."""

import json
import math
from study import read,compute
from policy_v2 import build


def compare(expected,actual,path="",stats=None):
    if stats is None:stats={"floats":0,"maximum_normalized_difference":0.}
    if isinstance(expected,float):
        if not isinstance(actual,(int,float)) or not math.isfinite(actual):raise ValueError(path)
        error=abs(expected-actual)/max(1.,abs(expected),abs(actual))
        if error>2e-12:raise ValueError((path,error))
        stats["floats"]+=1;stats["maximum_normalized_difference"]=max(stats["maximum_normalized_difference"],error)
    elif isinstance(expected,dict):
        if not isinstance(actual,dict) or expected.keys()!=actual.keys():raise ValueError(path)
        for k in expected:compare(expected[k],actual[k],path+"/"+k,stats)
    elif isinstance(expected,list):
        if not isinstance(actual,list) or len(expected)!=len(actual):raise ValueError(path)
        for i,(a,b) in enumerate(zip(expected,actual)):compare(a,b,path+"/"+str(i),stats)
    elif type(expected)!=type(actual) or expected!=actual:raise ValueError((path,expected,actual))
    return stats


if __name__=="__main__":
    stats={}
    for stage in ("pilot","main"):stats[stage]=compare(read(f"results/{stage}/study.json.gz"),compute(stage))
    stats["policy_v2"]=compare(read("results/main/policy-v2.json.gz"),build())
    print(json.dumps(stats,indent=2))
