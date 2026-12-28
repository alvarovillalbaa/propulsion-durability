"""Verify the original photographs and extract just the plate-edge crops."""

import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
FIDUCIALS = HERE.with_name("gfrp-fiducial-transfer-v1")
sys.path.insert(0,str(HERE.with_name("crack-front-raw-registration-v1")))
from gray_png import crop,need


def read(path):
    return json.loads(path.read_bytes())


def crop_window(plan,frame,side):
    lo,hi = plan["edge_search_x"][frame][side]
    hpad = max(plan["contrast_widths_px"])
    vpad = plan["vertical_radius_px"]
    first,last = plan["scan_rows"][0],plan["scan_rows"][-1]
    return lo-hpad,first-vpad,hi+hpad,last+vpad+1


def extract(at,output):
    plan = read(HERE/"protocol.json")
    pinned = read(FIDUCIALS/"source/crop-verification.json")
    need(pinned["status"] == "PASS","existing publisher-verified photo identifiers")
    for label,check in pinned["frames"].items():
        src = at/f"{label}.png"
        image_sha = sha256(src.read_bytes()).hexdigest()
        need(src.stat().st_size == check["publisher_bytes"] and image_sha == check["publisher_sha256"],
             "same native publisher bytes")
        for side in ("left","right"):
            box = crop_window(plan,label,side)
            a,b,c,d = box
            pixels = b"".join(crop(src,plan["image_dimensions"],box))
            pgm = f"P5\n{c-a} {d-b}\n255\n".encode()+pixels
            with (output/f"{label}-{side}.pgm.gz").open("xb") as stream:
                stream.write(gzip.compress(pgm,mtime=0))
            print(label,side,image_sha,sha256(pixels).hexdigest())


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("original_dir",type=Path)
    cli.add_argument("output_dir",type=Path)
    args = cli.parse_args()
    extract(args.original_dir,args.output_dir)
