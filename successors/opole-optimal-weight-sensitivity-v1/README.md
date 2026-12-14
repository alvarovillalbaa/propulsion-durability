# Fatigue forecast sensitivity across all training-optimal weights

The [separate axial and shear fit](../opole-separate-mean-weights-v1/README.md)
retains a single training-optimal pair in each Opole programme holdout.
This successor examines the whole set of equally good training fits.
It preserves the same specimen outcomes and censoring in the
[Opole workbook](https://data.mendeley.com/datasets/spcvbphfdn/2).

Let the squared training factor be K. A lower life anchor excludes a
failed specimen with observed life n when its life L satisfies
L² > K n². An upper anchor excludes a failure or a recorded stop
when n² > K U². A failure is two-sided only when both kinds of
anchor exist at the same weight pair. A runout contributes a lower
anchor during training and is evaluated only against an upper bound.

All relevant dominance predicates are closed rectangles in the
two-dimensional coefficient domain. Each axis is split into closed
point strata and open intervals. Rectangle membership is constant on
their products. The study counts the outcomes throughout the admissible
training cells and retains exact weights for each minimum and maximum
across the whole held-out programme. The outcome sets also retain
tests that lose an anchor without violating an available bound.
Programme extrema use a common pair for all tests in that programme.
Material totals sum the separate programme extrema.

```sh
python3.12 -B successors/opole-optimal-weight-sensitivity-v1/run_optimal_sensitivity.py seal
python3.12 -B successors/opole-optimal-weight-sensitivity-v1/run_optimal_sensitivity.py capture --freeze-sha256 FREEZE_PIN
python3.12 -B successors/opole-optimal-weight-sensitivity-v1/verify_export.py --freeze-sha256 FREEZE_PIN --study-sha256 STUDY_PIN --replay-python PYTHON_311 --audit-python PYTHON_312
```
