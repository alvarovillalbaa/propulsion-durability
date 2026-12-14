# Joint front constraints for the DEM_02 images

Intermediate images do not change the projected growth interval in
any of the **301 compatible prefixes** across the registered fixed
drift rates and retreat allowances. The joint exact interval equals
the interval based on the first and latest image under the same
camera trajectory. The remaining **42 cases** have an empty camera
shift interval. They come from the two extreme linear drift rates
over prefixes longer than four transitions.

The camera model holds one initial translation continuous inside
the ±5 mm box and varies the fixed per-transition drift across seven
values. The eight nominal DEM_02 images use the existing 145 mm span,
three probe sites, directional front tube and ±0.25 mm axial error.
Zero drift reproduces the existing shared-shift pair controls and
retains all 49 nominal reference area changes. The producer sends
intervals, conflicts and shift witnesses. The reference area changes
stay with the producer.

## Exact area bounds inside each conditional model

Subtract the common transverse tilt and add the cumulative retreat
allowance to the axial coordinate. The transformed fronts can only
increase with time. A height band propagates between distinct sites
with cost equal to the symmetric slope term plus the registered
diameter allowance. Coincident sites use zero cost. The triangle
inequality makes direct earlier-to-later band compatibility sufficient
for a full feasible sequence.

The earliest front's upper envelope is the pointwise minimum of
the upper tubes through the issue. The latest lower envelope is the
pointwise maximum of the corresponding lower tubes. Choose the
earliest front at its propagated upper envelope. Each later front
can then be the greater of that earliest front and the running lower
envelope. Its bands and spatial constraints are preserved by this
construction. It realizes the minimum difference in the registered
tube, given by the positive part of the difference between the
two envelopes. For the upper endpoint, an earliest lower front and
latest upper front extend to a compatible sequence. Thus the upper
bound depends only on the endpoints whenever the prefix is feasible.
Probe-point corrections affect compatibility and have zero integral
over the transverse span.

The initial translation moves an integration window over these
piecewise-linear envelopes. Extremizing on every segment boundary
and stationary point gives exact rational bounds and a common
camera shift attaining each optimum in the tube. A separate
calculation integrates the envelopes directly and reconstructs the
quadratic in shift using three values per cell.
[Protocol](../../../../successors/crack-front-joint-prefix-v1/protocol.json) ·
[Payload](../../../../successors/crack-front-joint-prefix-v1/results/prefix-bounds.json) ·
[Verification](crack-front-joint-prefix-verification.json)

This comparison addresses one observed optical sequence and a finite
catalogue of fixed drift rates. Variable camera drift, physical
metrology and structural service decisions remain outside the evidence.
[Published GFRP archive](https://data.mendeley.com/datasets/vbs8kbv9wt/2)
