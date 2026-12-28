# How much axial scale error can reconcile the GFRP fronts?

The [first attempt](../gfrp-axial-scale-v1/results/failure.json)
stopped on a variable-shadowing error. The
[second attempt](../gfrp-axial-scale-v1.0.1/results/failure.json)
exhausted the pivot budget on a translated profile. Version 1.0.2
proposes bases on small sets of inequalities, adding the most violated
row for each profile pair and sign. Acceptance requires exact primal
and dual agreement on the entire registered grid.

Use the [full supported coupon rate projection](../gfrp-spatial-drive-span-v1/README.md),
the same pre-edge fronts and the same independent transverse translation
range. Keep the 25 µm reading allowance per frame. Permit an axial
magnification factor for each image between 1−r and 1+r. Separate this
unitless scale from axial offset, axial tilt, and transverse translation.
The benchmark specimens are torsional GFRP demonstrators.
[Benchmark article](https://vbn.aau.dk/en/publications/benchmark-test-for-mode-i-fatigue-driven-delamination-in-gfrp-com/)

Find the exact minimum r at nominal registration for each interval.
Also fit all five nominal DEM_02 frames jointly, with one affine
correction and one reading-error field per frame. Compare independent
frame magnifications and one common magnification in the joint fit.

## Joint nominal constraints

Subtract the endpoint chord from each front. This only changes the
affine terms and improves conditioning. After removing the cumulative
coupon minimum growth from the frame origins, the allowed growth
between cycles i and j is the interval from zero to their cycle gap
times the coupon rate width. Model each corrected frame as its
scaled chord residual plus one affine term. Fix the first frame's
affine term to zero and store other affine terms by their two
endpoint ordinates.

At each transverse coordinate, an admissible reading error must be
shared across every pair that uses that frame. Write X for the vector
of scaled, affine-corrected observations before the reading adjustment.
For every i < j require

    −2e ≤ X[j] − X[i] ≤ (N[j] − N[i]) B + 2e.

To see sufficiency, take the pointwise maximum of all lower reading
endpoints X[i]−e extended forward with slope zero and backward with
slope B on the cycle axis. The maximum obeys both growth constraints
and fits below every upper reading endpoint by the pair inequalities.
The front differences are piecewise linear on the merged knots, so
knot-wise inequalities cover the continuous strip. The audit rebuilds
this shared reading field at the full union of knots.

## Transverse uncertainty

Bracket the global minimum r for each of the three early intervals
over the independent ±5 mm box. Exact solutions at fixed shifts
provide attaining upper bounds. Retain the earlier triangle
partition as a baseline lower bound. A triangle annihilates both
the constant and linear axial corrections. At scale allowance r,
each frame's contrast can change by at most r times its absolute
value. Its extrema over a shift interval occur at the endpoints
or its shifted source knots.

Refine the shift rectangles adaptively. Each rectangle center gives
an exact primal and dual coefficient set. When the shifts vary,
only the scale columns of the combined dual row can change. For
each frame, bound that column by evaluating its weighted chord
residual at every event in the shift interval. If the column could
drop to M, the extra support in the upper bound on −r is the
larger of −M times 1−R and −M times 1+R, where R is the
attained incumbent radius. This reasoning covers all r ≤ R.
Clamping the certified lower endpoint to R covers the other
solutions as well. The least bound on the complete rectangle
partition is a lower bound for the entire shift box.

Pairwise shift bounds also give a necessary lower bound for any
joint solution with independent transverse shifts on all five
frames. The joint nominal fit supplies an upper witness for that
larger problem. Physical camera calibration, local energy release,
reinforcement edge clearance under re-registration and transfer
to a rotating component remain open.
