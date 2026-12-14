# Where detected delamination grows across the width

Use all 24 publisher-matched GFRP front profiles. For each demonstrator,
compare seven consecutive checkpoint pairs and the first-to-last pair.
The main comparison counts the signs among consecutive DEM_02 pairs
at the 50 N·m program. Repeat the calculation for DEM_03 and DEM_04.
[Published data](https://doi.org/10.17632/vbs8kbv9wt.2) ·
[Source cohort](../benchmark-crack-front-v1/README.md)

Use the interior 5–140 mm segment of the common 0–145 mm camera span
so all shifts through ±5 mm remain observed. Split that interior into
equal quarters. Define the contrast as the projected extension area
in the two outer quarters minus the corresponding area in the two
middle quarters. Subtract the earlier contrast from the later one.
A positive result means more projected growth in the outer bands.
Equal widths and symmetry give the signed weighting zero integral and
zero first moment. An arbitrary independent axial offset or linear
tilt in either image therefore has exactly zero effect on this
contrast. The nominal total area change, which does depend on axial
registration, is also reported for context.

For each image evaluate the contrast with the entire curve translated
transversely by its own shift. Compare zero shift, shared shift,
successive shift difference of at most 2.5 mm, and independent shifts.
Every nonzero-shift arm gives each image the same ±5 mm limits. These
are sensitivity inputs inherited from the earlier geometry work.
They give neither a calibrated error distribution nor a claim that
registration errors in the archive reached those magnitudes.

The contrast as a function of one image's shift is piecewise quadratic.
Breakpoints occur when a band boundary crosses a recorded front knot.
For a fixed earlier shift, the later-image optimum can occur at an
interior stationary point, a knot, an endpoint of its shift box, or a
drift limit. Evaluate the earlier extrema with each fixed later
candidate. On both coupled drift limits, partition at the union of
the shifted breakpoint sets and solve the resulting one-dimensional
quadratics. Retain attainable rational endpoints and shift witnesses.
Zero is inconclusive when it belongs to the interval. The independent
audit pivots the other way and rebuilds each quadratic from exact
trapezoid integrations at three shifts.

The statistic measures projected growth distribution within the
camera span on three GFRP demonstrators. Physical free-edge behavior,
fracture-energy distribution, optical detection error and transfer
to propulsion hardware remain unverified.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit.py <recorded-pin>
```

[Findings](../../docs/results/2026/11-26/crack-front-band-growth-findings.md) ·
[Verification](../../docs/results/2026/11-26/crack-front-band-growth-verification.json)
