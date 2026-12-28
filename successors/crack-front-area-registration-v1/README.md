# Registration drift and projected delamination area change

The three area-optimized optical positions and donor shape tube
are fixed in each fold. Apply the [earlier affine registration
model](../crack-front-registration-v1/README.md) to the difference
of two integrated fronts. Score adjacent pairs and the first-to-last
pair on the same 145 mm observed span. [Published GFRP fronts](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

A reported coordinate adds an axial shift, a centered tilt and a
local error. The centered tilt integrates to zero over the span,
but it changes the readings after subtracting camera error and
therefore changes the shape bounds. A shared axial shift cancels
from area change. Independent shifts add twice the shift cap times
span to either side of the interval. A bound on shift difference
gives the corresponding bound times span.

For a fixed feasible tilt, the single-frame bounds are the
integrated cones from the [area study](../crack-front-area-v1/README.md).
Their gap integrals have parallel families of rising and falling
lines. Pairwise line crossings at the two gap ends partition tilt
into pieces where the active lines and the presence of a pivot
are fixed. The resulting integrals are piecewise quadratic. A sum
of upper-cone integrals for either extreme of area difference is
concave in the tilts. Evaluate end points and stationary points.
When the independent optimum violates a limit on tilt difference,
an optimum can be taken on one of the two limit faces. In fact a
line segment from a feasible optimizer to the independent one
reaches a face without decreasing the objective.

The independent calculation re-integrates every saved extremum by
intersecting cones in spatial coordinates. It computes one-sided
tilt derivatives on that envelope and tests all feasible
directions. Within each quadrant the derivative is linear, so the
vertices obtained by cutting the feasible polygon with both axes
through the reported optimum suffice. Concavity makes these
checks global, including flat extrema and simultaneous cone ties.

The closed intervals contain conditional infima and suprema
over continuous fronts. The registration errors are modeled.
Registration measurements, placement uncertainty, hidden edges,
and life or component-level decisions remain separate.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_registration.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit_registration.py
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-26/crack-front-area-registration-findings.md) · [Verification](../../docs/results/2026/11-26/crack-front-area-registration-verification.json)
