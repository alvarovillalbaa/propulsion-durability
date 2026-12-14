# Bounded local deviations narrow leading-crack intervals

Allowing local deviations from a slope-limited trend reduces the
worst-case interval width for leading crack extension from **24.669 to
8.649 mm** with three fixed readings and a modeled ±0.25 mm axial error.
The fit uses the lower-moment profiles and selects a trend slope of
**0.264704 mm/mm** and a maximum local deviation of **0.876201 mm**.
The three reading sites, at 24.167, 72.500 and 120.833 mm across the
observed span, are the same as in the raw-slope comparison.
[Frozen protocol](../../../../successors/crack-front-discrepancy-v1/protocol.json) ·
[Published profiles](https://doi.org/10.17632/vbs8kbv9wt.2)

| Donor to held-out program | Raw-slope worst width (mm) | Worst width with local deviation (mm) | Complete fronts within modeled deviation | Peak covered for all modeled reading perturbations |
| --- | ---: | ---: | ---: | ---: |
| 40 to 50 N·m | 24.669 | 8.649 | 8/8 | 8/8 |
| DEM_03 to DEM_04 at 40 N·m | 24.668 | 8.649 | 4/4 | 4/4 |
| DEM_04 to DEM_03 at 40 N·m | 24.669 | 8.265 | 3/4 | 3/4 |

All eight 50 N·m fronts are compatible with the frozen fit. The
largest deviation they require is 0.148 mm at the fitted slope,
compared with the 0.876 mm allowance learned on the donors.
In the reverse 40 N·m transfer, the 475,010-cycle front requires
0.493 mm more deviation than the fit allows. Its three exact
readings are already contradictory at zero reading error. At
±0.25 mm the nominal interval exists, and some allowed
perturbations make its inputs contradictory again.
[Exact fit and target records](../../../../successors/crack-front-discrepancy-v1/results/study.json)

For each fixed slope the method computes the smallest uniform
deviation from the processed donor fronts. The optimal tradeoff is
certified over the continuous slope range in all three fits.
The 40 to 50 N·m fit uses eight exact evaluations. Its two
one-sided gradients enclose zero, establishing the width minimum.
An independent scan reconciles every fitted and held-out radius.
[Derivation](../../../../successors/crack-front-discrepancy-v1/README.md) ·
[Verification](crack-front-discrepancy-verification.json)

The local deviation is a model fitted to the processed optical
fronts. Actual sensor errors, front evolution between checkpoints
and performance on new specimens or propulsion hardware require
separate evidence.
