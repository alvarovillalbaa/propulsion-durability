# GFRP registration at the exported coordinate spacing

The [preceding study](../gfrp-autonomous-front-bow-threshold-v1/README.md)
gives an exact absolute-translation threshold under one static
tilt and quadratic bow. This successor allows an axial reading
error of `r pᵢ` in frame i, where `pᵢ` is the frame's mean
transverse knot spacing from its first and last exported points.
There is no other per-image correction beyond the static geometry
and the registered reading budget. Both archived repeats and both
load phases are retained.
[Carreras et al. source coordinates](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

First audit the transverse grid and test whether the axial
coordinate changes in each frame lie near integer multiples of
that frame's own pitch. This is a measurement of the exported
coordinates. The article describes a registered, smoothed
image-processing pipeline. A half-pitch reading allowance is
hypothetical and the lattice does not identify raw sensor
resolution or the accuracy of the processing.
[Experimental method](https://doi.org/10.1016/j.compositesb.2023.110529)

For any proposed direction i before j, the observed front
difference after static registration must be less than
`r(pᵢ+pⱼ)` at every transverse location. At a tie both
directions must hold weakly. These necessary inequalities hold
even with spatially varying errors. For low values of r, the
previous uniform 25 µm certificates exclude the same alternative
orders because each frame's budget is no greater than 25 µm.
For the remaining higher-load pair, lift the two earlier bounds
on bow using the pitch sum of each source inequality's own pair.
An excluded reverse order also excludes a tie. The crossing of
the forward bounds gives a strict lower threshold.

For sufficiency use constant errors within each frame and
the previously certified clock. Every consecutive-time
comparison gives a lower bound on the difference of two axial
errors. With unequal frame widths, every contiguous sum of
these bounds must be no greater than the **two endpoint budgets**
of that subsequence. These inequalities are also sufficient
by propagating the smallest permitted error through the sequence.
Continuous quadratic maxima check all these sums at the lower
threshold. If the threshold is attained in closure, increasing
r alone gives strictly ordered corrected profiles arbitrarily
close above it. The half-pitch witness uses the same static
correction and a positive slack at every adjacency.

The correction family and position-dependent travel-time
law are unchanged. The result is a sensitivity of archived
profile compatibility. Actual residuals of the optical
registration and prospective crack-growth behavior require
independent measurements.
