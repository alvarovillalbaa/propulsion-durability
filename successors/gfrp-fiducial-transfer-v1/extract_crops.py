"""Verify the four publisher originals and retain lossless bounded crops."""

import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.with_name("crack-front-raw-registration-v1")))
from gray_png import crop,need


def read(path):
    return json.loads(path.read_bytes())


def extract(at,output):
    plan = read(HERE/"protocol.json")
    listing = {specimen:read(HERE/"source"/f"{specimen}.json") for specimen in plan["publisher_folder_ids"]}
    selected = {}
    for label,frame in plan["frames"].items():
        specimen,fname = frame["specimen"],frame["name"]
        row, = (r for r in listing[specimen] if r["filename"] == fname)
        need(row["folder_id"] == plan["publisher_folder_ids"][specimen],"expected versioned folder")
        selected[label] = row["content_details"]
    need(sum(c["size"] for c in selected.values()) < plan["maximum_publisher_bytes"],"bounded originals")
    for label,frame in plan["frames"].items():
        source = at/frame["specimen"]/frame["name"]
        pub = selected[label]
        need(pub["content_type"] == "image/png" and source.stat().st_size == pub["size"]
             and sha256(source.read_bytes()).hexdigest() == pub["sha256_hash"],"publisher native bytes verified")
        x0,y0,x1,y1 = frame["crop_xyxy"]
        rows = crop(source,plan["image_width_height"],frame["crop_xyxy"])
        pgm = f"P5\n{x1-x0} {y1-y0}\n255\n".encode()+b"".join(rows)
        with (output/f"{label}.pgm.gz").open("xb") as stream:
            stream.write(gzip.compress(pgm,mtime=0))
        print(label,pub["sha256_hash"],sha256(b"".join(rows)).hexdigest())


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("original_dir",type=Path)
    cli.add_argument("output_dir",type=Path)
    args = cli.parse_args()
    extract(args.original_dir,args.output_dir)
