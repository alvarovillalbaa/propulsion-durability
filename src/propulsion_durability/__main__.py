"""File-based health estimate and conditional envelope CLI."""

import argparse
import gzip
import json
from pathlib import Path
from .models import predict, ARMS
from .policy import envelope


def main():
    p=argparse.ArgumentParser(description="AE-05 synthetic health and envelope; no physical life claim")
    p.add_argument("command",choices=["predict","envelope"]);p.add_argument("model",type=Path);p.add_argument("observation",type=Path)
    p.add_argument("--arm",choices=ARMS,default="hybrid");args=p.parse_args()
    def load(path): return json.loads(gzip.decompress(path.read_bytes()) if path.suffix==".gz" else path.read_bytes())
    model=load(args.model);view=load(args.observation);health=predict(model,view,args.arm)
    result=health if args.command=="predict" else envelope(health,view["samples"][-1]["temperature_K"],view["samples"][-1]["load"])
    print(json.dumps(result,indent=2,allow_nan=False))


if __name__=="__main__":main()
