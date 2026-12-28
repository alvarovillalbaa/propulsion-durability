# Equal-training fatigue fits give different withheld life forecasts

For S355 steel, pairs of axial and shear mean-stress weights with
the same minimum training discrepancy give **25 to 103** withheld
failures whose observed lives lie inside two-sided bounds. The
archived selected pairs give 78. For 7075-T651 aluminum the range is
**52 to 89**, with 76 at the archived selection. Each programme uses
one pair for all its withheld tests. The material extrema sum the
separate programme extrema.
[Opole fatigue workbook](https://data.mendeley.com/datasets/spcvbphfdn/2) ·
[Single-pair comparison](opole-separate-mean-weights-findings.md)

| Material | Observed failures | Two-sided bounds, min / chosen / max | Observed lives inside two-sided bounds, min / chosen / max | Same failure has two-sided bounds at every optimum | Same failure lies inside two-sided bounds at every optimum |
|---|---:|---:|---:|---:|---:|
| 7075-T651 | 146 | 102 / 113 / 122 | 52 / 76 / 89 | 99 | 44 |
| S355 | 140 | 54 / 100 / 112 | 25 / 78 / 103 | 42 | 21 |

The range for each column is optimized independently. In S355
fully reversed torsion, for example, the number of contained
two-sided life forecasts ranges from zero to 16. The selected
pair gives 15. In fully reversed aluminum torsion it ranges
from one to 13, with 11 at the selected pair.

The same two aluminum runouts have upper bounds below their
recorded stops at every optimum. The other seven aluminum
runouts and all five S355 runouts have no upper bounds
throughout the optimum set. Stops contribute lower anchors when
used for fitting. The results preserve all 300 tests.

The independent audit rebuilt the 23 training optima and checked
222,128 admissible coefficient cells, including exact boundary
strata, and 230 attaining weight pairs. The Python 3.11 replay
reproduced the Python 3.12 capture byte for byte without network
access. The 17 native unit tests, pilot and main replay, analysis,
Decimal accounting and 15 FND-01 envelope checks passed.
[Exact fold results](../../../../successors/opole-optimal-weight-sensitivity-v1.0.1/results/study.json) ·
[Verification](opole-optimal-weight-sensitivity-verification.json)

The first capture stopped before emitting any result when the
JSON encoder encountered a rational coefficient. Version 1.0.1
records exact fractions as strings and reuses the frozen geometry
and scoring. The failed capture and deviation remain available.
[Deviation](../../../../successors/opole-optimal-weight-sensitivity-v1.0.1/deviation.json)

The intervals describe the workbook's 20% stiffness-loss endpoint.
The extremal counts assess retrospective sensitivity to the
coefficient choice. They leave predictive coverage on independent
material lots and installed components unverified.

## Reproduce the corrected audit

```sh
python3.12 -B successors/opole-optimal-weight-sensitivity-v1.0.1/rerun_sensitivity.py audit \
  --freeze-sha256 142bab79d00323d784c88a18a04378bfa5a2d91d6fa7b187f138dcf32d04819b \
  --study-sha256 a2c171a034665793d2b44840d86592e7c31080420a6fa95dd84636d6c7439b76
```
