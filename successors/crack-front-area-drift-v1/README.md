# Ordered area bounds with independent image shifts

The [ordered area study](../crack-front-area-order-v1/README.md) uses
nondecreasing axial extension at every transverse coordinate to bound the
change in projected delamination area. This version allows the earlier and
later images to have different unknown whole-image translations.

The difference between translations controls compatibility between probe
bands. It is partitioned at crossings of the signed distance inequalities
and at coincident probes. At coincidence the distance is zero. An excluded
coincidence can still contribute a one-sided limit from compatible shifts.

Fix the difference between translations. Changing their common component
moves an integration window over an unchanged envelope. At the two span
ends, which stay outside the shifted probe sets, the derivative of the
ordered lower integral decreases with common placement. The derivative of
the upper integral increases. The two extremes of common placement
therefore suffice.

Along each of those edges the spatial breakpoints of the active lower
cones are affine in relative shift between successive arrangement events.
Integrating an affine gap between affine endpoints gives a quadratic.
The solver checks the endpoints and stationary points, including excluded
one-sided limits. The audit independently interpolates the quadratics from
cone integrals and checks the reported certificates.

The result applies to processed optical profiles from the same specimen
at observed checkpoints. Measured registration, local motion and between-
checkpoint behavior remain open.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_drift.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit_drift.py --freeze-sha256 <recorded-pin>
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-26/crack-front-area-drift-findings.md) · [Verification](../../docs/results/2026/11-26/crack-front-area-drift-verification.json)
