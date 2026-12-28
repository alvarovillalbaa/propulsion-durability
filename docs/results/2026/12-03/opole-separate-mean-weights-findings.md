# Separate axial and shear mean-stress weights in fatigue holdouts

Separate axial and shear weights improve the minimum training-life
discrepancy in three of 23 whole-programme holdouts. The multiplicative
life factor drops by 4.84% and 5.11% in the two 7075-T651 bending folds,
and by 3.76% in the S355 combined-load fold. In the other 20 folds the
archived common coefficient still attains the optimum and is retained.
[Opole fatigue workbook](https://data.mendeley.com/datasets/spcvbphfdn/2)

| Material and fit | Withheld failures with two-sided bounds | Observed lives inside those bounds | Recorded stops beyond an upper bound |
|---|---:|---:|---:|
| 7075-T651, common weight | 113 | 75 | 1 of 9 |
| 7075-T651, separate weights | 113 | 76 | 2 of 9 |
| S355, common weight | 102 | 79 | 0 of 5 |
| S355, separate weights | 100 | 78 | 0 of 5 |

Among the 112 aluminum failures with two-sided bounds under both fits,
75 observed lives fall inside each set of bounds. Seventeen intervals
narrow, three widen and 92 retain their width. Among 100 paired S355
failures, 78 lives fall inside each set of bounds. Four intervals widen
and 96 retain their width. The largest widening is 19.77 times under the
upper-to-lower life ratio. In that case the selected weights change both
training anchors, including a shift from 444,310 to 3,105,012 cycles in
the upper anchor, despite the smaller training discrepancy factor.

The audit checks the full coefficient square with exact arithmetic,
including coincident stress coordinates and censored lower anchors. It
rebuilds the 23 training optima and 600 forecasts from independent
worksheet parsing and compares the widths on 212 common two-sided cases.
The native unit tests, pilot and main replays, analysis reproduction,
Decimal accounting, contract validation and Gitless source export passed.

These are retrospective results at the workbook's 20% stiffness-loss
endpoint under the tested bending and torsion programmes. Independent
lots and the transfer of the weights to components remain open.

[Frozen method](../../../../successors/opole-separate-mean-weights-v1/README.md) ·
[Exact fold results](../../../../successors/opole-separate-mean-weights-v1/results/study.json) ·
[Verification](opole-separate-mean-weights-verification.json)

From the AE-05 repository root, reproduce the Gitless replay and audit.

```sh
python3.12 -B successors/opole-separate-mean-weights-v1/verify_export.py \
  --freeze-sha256 f9f26c7eb0bbcf0caac104ccb3d2ce7aae52f448416f03373ad5d90bf92cd2b8 \
  --study-sha256 0b5bafaa1da30ed1241e84a50fd84544cb6e12ef9affa7b20bf66a5874f09c49 \
  --replay-python "$(command -v python3.11)" --audit-python "$(command -v python3.12)"
```
