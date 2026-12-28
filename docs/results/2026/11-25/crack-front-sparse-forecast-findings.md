# Three readings retain the benefit of transferred local crack advance

Correcting an archived donor front with three target readings gives a
mean next-checkpoint profile error of **1.145 mm** in each direction
between two nominal-repeat GFRP demonstrators. Using only the center
gives 1.546 mm, and giving the method the full preceding target
profile gives 1.096 mm. The mean error with three corrected readings
is 0.050 mm above the full-profile reference.
[Published Appendix B profiles](https://doi.org/10.17632/vbs8kbv9wt.2) ·
[Frozen method](../../../../successors/crack-front-sparse-forecast-v1/README.md)

| Starting profile | Local advance, DEM_03 → DEM_04 | Local advance, DEM_04 → DEM_03 |
| --- | ---: | ---: |
| Donor aligned at the target center | 1.546 mm | 1.546 mm |
| Linear interpolation of three target readings | 1.467 mm | 1.684 mm |
| Donor corrected at three target sites | 1.145 mm | 1.145 mm |
| Full previous target profile | 1.096 mm | 1.096 mm |

The entries are mean absolute errors over the common 145 mm span,
averaged over seven next-checkpoint forecasts per direction. The
three readings are at 36.25, 72.5 and 108.75 mm. For the
three-reading correction, the mean absolute error of the predicted
leading extension is 1.203 mm and 1.125 mm in the two directions.
The reciprocal local-advance residuals with a corrected donor share
the same two specimen sequences and change sign upon reversal. Their matching
width errors follow from this symmetry.

The local and uniform arms use the same starting estimate and
width-mean advance. When each of the three starting readings can
vary independently by ±0.25 mm, the pooled local-minus-uniform
MAE stays below zero in both directions. The respective enclosures
are **[−0.662, −0.383] mm** and **[−0.560, −0.262] mm** after
rounding outward. The direction of improvement is certified
on 11 of 14 individual forecasts. Three cases have enclosures that
contain zero. With the interpolated three readings alone, two
checkpoints in DEM_03 → DEM_04 have opposite rankings at different
tested perturbation corners.
[Exact profile errors and enclosures](../../../../successors/crack-front-sparse-forecast-v1/results/study.json)

The archive provides the donor's complete sequence and the target's
query checkpoint labels. The modeled perturbation changes the
target's sparse axial readings at fixed transverse positions and
holds the donor and scoring profiles fixed. This comparison uses
two wind-energy demonstrators and leaves calibrated sensor error,
prospective checkpoint selection, new specimens and other laminates
open.
[Jensen et al. benchmark](https://doi.org/10.1016/j.compositesb.2023.110529) ·
[Verification](crack-front-sparse-forecast-verification.json)
