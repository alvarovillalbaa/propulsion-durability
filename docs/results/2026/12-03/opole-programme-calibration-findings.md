# How much does programme calibration widen fatigue-life intervals?

Calibrating on two complete Opole loading programmes increased
life containment from **68 to 93 of the same 105 held-out
failures**. The median multiplier on interval width was 3.45
for 7075-T651 and 7.02 for S355. Width is the ratio of upper
to lower life, so these factors describe changes in that ratio.
[Opole fatigue workbook](https://data.mendeley.com/datasets/spcvbphfdn/2)

| Material | Evaluation programmes eligible for calibration | Two-sided failures in those programmes | Lives contained before and after | Median width multiplier | Largest multiplier |
|---|---:|---:|---:|---:|---:|
| 7075-T651 | 9 of 12 | 63 of 146 total failures | 42 → 58 | 3.45× | 219.52× |
| S355 | 6 of 11 | 42 of 140 total failures | 26 → 35 | 7.02× | 27.59× |

All 25 recovered lives had exceeded the original upper
endpoint. After widening, five aluminum and seven steel
failures still fell outside their intervals. On each fold,
one complete programme was held out for evaluation, the next
two in cyclic sorted order were used for calibration, and
the other programmes supplied the fitted coefficients and
life bounds. Each calibration programme had to supply at
least one recorded failure with both bounds. Eight of 23
folds lacked that calibration support. All 14 censored
runouts were retained. None had a finite upper bound in a
fold eligible for calibration.
[Frozen method](../../../../successors/opole-programme-calibration-v1/README.md) ·
[Exact per-test results](../../../../successors/opole-programme-calibration-v1/results/study.json)

The independent audit rebuilt 23 training optima, verified
600 calibration row assignments and checked all 300 evaluation
rows from the workbook. The first outcome reproduced byte for
byte under Python 3.11 in the Gitless verification stage.
Python 3.12 ran the independent audit. Native checks also
passed for the 17 unit tests, pilot and main replay, policy
replay, analysis, Decimal accounting, FND-01 validation and
the committed source export.
[Verification](opole-programme-calibration-verification.json)

These are retrospective transfers within one test campaign
using a fixed programme assignment. Predictive coverage on
independently sampled material lots and service life of
installed components remain unverified.
