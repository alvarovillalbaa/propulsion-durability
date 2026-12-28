# Mean-stress weight transfer between S355 and 7075-T651

Borrowing the mean-stress coefficient from the other metal
increases the recipient's fitted life discrepancy in **all 23
withheld programmes**. The increase in the multiplicative
life factor ranges from **1.77× to 2.83×** in 7075-T651 and
**1.61× to 2.20×** in S355. Each prediction uses life anchors
from the recipient material's remaining programmes.
[Study method](../../../../successors/opole-cross-material-weight-v1/README.md) ·
[Opole fatigue workbook](https://data.mendeley.com/datasets/spcvbphfdn/2)

| Fit | 7075-T651 two-sided | Lives inside | S355 two-sided | Lives inside |
|---|---:|---:|---:|---:|
| Amplitudes | 92 | 64 | 69 | 50 |
| Recipient-trained mean weight | 113 | 75 | 102 | 79 |
| Weight transferred from the other metal | 103 | 92 | 96 | 41 |

For **7075-T651**, 94 failures have two-sided bounds under both
mean-weight fits. The S355 coefficient covers **83** observed
lives, compared with **63** for the recipient fit, and widens
**84** of those intervals. The median ratio of the two interval
widths is 5.16, using upper life divided by lower life as the
width. The transferred coefficient excludes six of the nine
recorded aluminum stops, compared with one under the local fit.

For **S355**, 73 failures have two-sided bounds under both fits.
The 7075-T651 coefficient covers **31** observed lives, compared
with **58** for the recipient fit. It widens 48 of the shared
intervals. Of the 58 lives contained under the recipient fit,
19 lie below the transferred interval and 10 lie above it.
[Exact fold results](../../../../successors/opole-cross-material-weight-v1/results/study.json)

The same nominal programme was present and withheld on the
donor side in 22 of 23 comparisons. S355 has no matching
zero-pulsating torsion programme for the remaining aluminum fold.
All 300 tests were scored and all 14 runouts contributed only
lower bounds on life. The independent audit checked both
training optima in each fold, 900 forecasts, and all 167 paired
interval width comparisons. Python 3.11 reproduced the frozen
study byte for byte and Python 3.12 audited it without network
access in a Gitless stage. The native tests, frozen replays,
analysis checks, Decimal accounting, FND-01 validation and native
source export also passed.
[Verification receipt](opole-cross-material-weight-verification.json)

These are retrospective bounds on the archive's 20% stiffness-loss
endpoint under in-phase bending and torsion. Specimen lots outside
the archive and installed propulsion components need independent
observations.

## Reproduce the verification

```sh
python3.12 -B tools/verify_opole_cross_material_export.py \
  --freeze-sha256 8239f4087a8810818f7cea1a521187a8e60c19a57b13b17149c54ff4b958b08a \
  --study-sha256 6e760ec0e490317725662cb47d4152223565f39208994ee7af459aecbb99ed14 \
  --replay-python python3.11 --audit-python python3.12
```
