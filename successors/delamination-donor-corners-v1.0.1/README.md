# Exact integer replay of donor corner transfer

The original registered scan and both transfer models are inherited.
The first rational execution was stopped during the target search.
This execution scales each target search onto one exact integer
lattice and uses the same recurrence. The output retains the
original analysis freeze in its result payload. This directory
supplies the execution freeze and resulting bytes.
[Original design](../delamination-donor-corners-v1/README.md) ·
[Interruption](../delamination-donor-corners-v1/results/reference-interruption.json) ·
[Execution protocol](protocol.json)

```sh
python3.12 -B replay.py replay --freeze-sha256 "$(shasum -a 256 freeze.json | cut -d ' ' -f 1)"
```
