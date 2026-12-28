"""Apply the independently frozen graph audit to the corrected outcome."""

import argparse

from run_edge_corrected import admit, bind, encode, recorded
from audit_robust import audit


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    args = cli.parse_args()
    inputs, freeze = bind()
    marker = admit(freeze, args.freeze_sha256)
    result = audit(inputs, marker, recorded(marker, args.study_sha256))
    print(encode(result | {"study_sha256": args.study_sha256}).decode(), end="")


if __name__ == "__main__":
    main()
