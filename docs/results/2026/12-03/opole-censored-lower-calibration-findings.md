# Runouts leave the Opole lower life endpoints unchanged

The **14 tests stopped without failure** cannot change the
calibrated lower fatigue-life endpoint in any of the **23**
Opole programme holdouts. Under every allowed completion of
the 28 calibration runout assignments, the expansion stays
equal to the failure-only value in all 22 supported folds.
Both calibration programmes lack lower anchors in the
remaining fold, the S355 combined half-ratio programme at
`R=-1`.
[Frozen method](../../../../successors/opole-censored-lower-calibration-v1/README.md) ·
[Failure-only baseline](opole-directional-calibration-findings.md)

| Material | Failures with a lower endpoint | Failed below it | Failures without an anchor | Runouts observed through the endpoint |
|---|---:|---:|---:|---:|
| 7075-T651 | 104 | 2 | 42 | 9 |
| S355 | 92 | 13 | 48 | 5 |
| Total | 196 | 15 | 90 | 14 |

As a diagnostic, compare each calibration runout's stop
with its lower endpoint under the failure-only factor of
the receiving fold. The closest case is S355 workbook row
35 in the torsion programme at `R=-1`, when calibrating
the combined half-ratio programme at `R=0`. The bound is
about **2.24 million cycles** and the stop is **6.50 million
cycles**. Even this lower endpoint is only **34.48%** of
the observed stop. The corresponding maximum ratio is
**9.72%** in 7075-T651.

The exact audit checks 46 calibration certificates, 600
calibration assignments and all 300 withheld outcomes.
It rejects altered factors, failure counts and verdicts.
This result concerns lower endpoints under the fixed fits
and loading-programme roles in one campaign. The 15 misses
remain evidence of transfer error. Population coverage and
transfer to new lots remain open.
[Exact results](../../../../successors/opole-censored-lower-calibration-v1/results/study.json) ·
[Replay and audit](opole-censored-lower-calibration-verification.json)

To reproduce the receipt from the repository root, run
`python3.12 -B tools/verify_opole_censored_lower.py` with
`--replay-python` pointing to an existing Python 3.11 executable
and `--freeze-sha256` and `--study-sha256` set to the receipt pins.
