# Can a static relative tilt reconcile the GFRP fronts?

This test retains the two archived demonstrators, both four-frame load phases,
and the 50–100 mm strip from `gfrp-autonomous-front-v1`. All DEM_04 images
receive the same affine correction `h*(y-75)/25`. Here `h` is axial displacement
in millimetres at the 100 mm endpoint, and `2*abs(h)` is the edge-to-edge axial
difference. Every frame can also receive a constant axial translation. The
registered tilt bounds include the unbounded case. Clocks may differ by an
offset alone or also by an affine rate multiplier between one half and two.
The shared case uses one tilt and one relative clock across both load phases.

For any chronological order, the maximum difference between adjacent fronts
is an upper envelope of affine functions of `h`. At fixed tilt, the largest
contiguous sum of those differences is the minimum translation range required
for strict advance, with zero as a floor. A positive maximum requires strict
slack at the boundary. All cross-specimen differences in the selected phases
are nonaffine, so no tied time can be made compatible by an affine correction
and translation. The optimizer enumerates the distinct strict orders in the
clock domain and builds exact convex piecewise-affine envelopes of the chain
sums. Their slopes determine each minimum over the registered tilt intervals.

The independent audit reconstructs point values with a decimal parser,
enumerates the clock line arrangement, and intersects the tilt intervals
permitted by strict chain constraints. Its readback checks every selected
translation against the full strip. This is a retrospective compatibility
test. The tilt parameter is a modeled axial correction. Physical camera
calibration, the mechanism of the specimen differences and predictive
transfer require additional evidence.
