# Forecasting crack-front advance between recorded checkpoints

Use the two GFRP wind-energy demonstrators with the same nominal
40 then 60 N·m load schedule. Treat one specimen's complete record as
the archived donor. Predict the other specimen's next designated
checkpoint from its observed prefix, and reverse the roles. Use the
same ordinal checkpoint match as the earlier benchmark, with strictly
increasing source cycle counts and a recorded cycle offset between
nominal matches. The experiment conditions on these checkpoint labels.
[Source profiles](https://doi.org/10.17632/vbs8kbv9wt.2) ·
[Benchmark paper](https://doi.org/10.1016/j.compositesb.2023.110529)

All arms start from the latest available full target profile.
Persistence holds it fixed. The uniform donor adds the donor's
width-mean advance to that profile. The spatial donor adds the
donor's local advance at each transverse coordinate. These two arms
predict the same width-mean advance. A second pair multiplies both
forms of the donor advance by the ratio of observed target to donor
width-mean progress since the first checkpoint in the current load
phase. The multiplier is one before two target profiles in the phase
are available and on the interval crossing the load change. A
target-only secant projects the last observed local rate over the
requested cycle interval when two earlier target profiles are
available. Its 12 supported cases remain paired with all other arms.
No arm takes a reading from the new target profile.

Score on the shared 145 mm transverse coordinate. Merge all affine
piece boundaries and integrate absolute error with directed rounding.
Recompute the ordinate values using the independent weighted
interpolator and verify the zero-crossing integrals. Record the
signed error of the maximum predicted extension and the largest
underprediction anywhere along the width. The old monotonicity
study supplies a check on the archive and forecasts.

Report both transfer directions, the two steady load phases and their
transition. The archive contains two nominal repeats with correlated
checkpoints. Predictions for either specimen assume the donor record
is already available, plus the specified target checkpoint label.
The comparison leaves new materials, live checkpoint timing,
between-checkpoint evolution and optical measurement accuracy open.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <digest-from-verification>
```
