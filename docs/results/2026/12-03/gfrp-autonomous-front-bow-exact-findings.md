# Exact quadratic registration frontier for two GFRP load phases

The least magnitude of the static quadratic edge correction is an open
infimum on the whole interval from ±25 to ±50 µm of per-image axial
translation. It is about 168.986968 µm at ±25 µm and 77.116963 µm at
±50 µm. With zero translation, both phases cannot be fit by a common
tilt and quadratic bow within the registered ±4 mm bow range, even if
their specimen clocks can vary independently.

The correction to DEM_04 is `h*u + q*u²` on the 50–100 mm strip, with
`u = (y − 75 mm) / 25 mm`. The table gives positive magnitudes of the
negative bow coefficient. Each exact endpoint is a rational number
stored in the frozen study. With the translation halfwidth `e` in
millimetres, the magnitude is the affine interpolation of those
endpoints on `[0.025, 0.050]`, approximately
`0.260856973062 − 3.674800207696*e` mm.

| Translation halfwidth | Open infimum of abs(q) | Strict fit at exact infimum |
|---|---:|---|
| 25 µm | 0.168986967870 mm | Excluded |
| 50 µm | 0.077116962678 mm | Excluded |

Two measured-knot constraints give a strict bound for both endpoints and
every interpolation between them. The same two pair orientations are
mandatory throughout the interval. Independently reconstructed continuous
chain demands are exactly twice the translation halfwidth in both phases
at each boundary endpoint. Thus the endpoints are feasible in closure.
Convexity preserves that property across the interval. Interpolating
toward the previous strict fits with the same shared clock produces
strict full-history fits arbitrarily close to the lower bound. Equality
itself would violate the strict bound from the decisive knots.

At zero translation, the decisive pairs leave only one joint orientation
within the registered bow range. The higher-load pair DEM_03 at cycle
600,366 and DEM_04 at cycle 670,578 then has no viable order. One direction
imposes a bow lower bound of about +0.765 mm against an upper bound of
about −0.261 mm. The reverse requires a bow below the registered lower
limit of −4 mm. A tie would require a spatially constant corrected
difference, which is excluded by the raw nonaffine profile difference
and the curvature of a nonzero quadratic. The joint certificate also
shows that the 33 forced order constraints cannot hold together. The
pair orientations suffice even when the phases use different clocks.

The audit reopened 29,048 source rows, checked 28 continuous boundary
comparisons, and verified 60 directional projections and 32 tie exclusions
at zero. The initial brackets and their unresolved zero result are
retained as the predecessor's recorded outcome. The interval between
zero and ±25 µm is still uncharacterized here. These are geometric
compatibility results for the observed profiles. Camera calibration and
prospective crack-growth behavior require independent data.

[Frozen method](../../../../successors/gfrp-autonomous-front-bow-exact-v1/README.md) ·
[Exact first outcome](../../../../successors/gfrp-autonomous-front-bow-exact-v1/results/study.json) ·
[Verification](gfrp-autonomous-front-bow-exact-verification.json) ·
[Initial brackets](gfrp-autonomous-front-bow-findings.md)
