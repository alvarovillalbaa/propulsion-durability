# Transverse registration and GFRP coupon compatibility

Use the five archived pre-edge frames, three growth intervals and
50–100 mm transverse strip from the shared-coordinate study.
Retain the same reinforcement edge and 27 supported coupon
centers. Examine shifts bounded by 0, 0.5, 1, 2, 5 and 10 mm
in two models. Each specimen can have one common transverse shift
for all its frames, or its frames can shift independently. Select
the coupon coordinate and the axial offsets once for all shifts
in the given model. Retain a single axial offset for the middle
DEM_04 frame that participates in both growth intervals.
[Published benchmark](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

For a common shift, the uncorrected rate ranges over the union of
the translated strips. Its extrema occur at strip boundaries or
knots of either profile. For independent shifts at a given nominal
coordinate, take the largest later extension minus the smallest
earlier extension for the upper rate, and vice versa for the
lower rate. The extremum of the weighted sum is found at a shifted
knot or strip boundary. Between those events, each minimum over
one window is a concave minimum of affine candidates. The lower
and upper rate each include one attaining pair of source coordinates.
All used coordinates are supported by the measured profiles.

Apply the inherited exact radius solver to those expanded rate
ranges. Compute edge clearance from each frame's entire translated
strip. Compare one shared energy coordinate with separate
coordinates by specimen. Repeat with each coupon omitted.
The independent audit reconstructs the rate and clearance extrema
from literal CSV and checks lower bounds on every reported radius
via the axial difference graph. An edge contact at the infimum is
reported separately from a strictly feasible witness. A negative
uniform translation of all axial offsets within a specimen leaves
its rates unchanged, so every larger radius admits strict edge
clearance when the closed infimum contacts the edge.

The measured specimens are GFRP plates from a wind-energy benchmark.
The translation bounds are authored sensitivities. Actual image
calibration, local energy release, fatigue life and transfer to
rotating components remain open.

Use `python3.12 -B run_robust.py seal` once, then `capture
--freeze-sha256 PIN`. Replay with `replay --freeze-sha256 PIN
--study-sha256 HASH`. Run `audit_robust.py` with both pins.
