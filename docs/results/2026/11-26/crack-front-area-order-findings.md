# Pointwise advance tightens projected delamination growth

At an assumed ±5 mm shared transverse shift and ±0.25 mm axial reading
error, requiring pointwise advance raises the lower bound on projected
area growth by **75.13 mm² on average** relative to requiring only a
nonnegative total area change. In the 50 N·m cohort, **53 of 70** injected
cases certify strictly positive growth, up from **10 of 70**. All 70
intervals cover the corresponding archived area change.
[Published GFRP profiles](https://data.mendeley.com/datasets/vbs8kbv9wt/2) ·
[Placement comparison](crack-front-area-placement-findings.md)

| Transverse placement at 5 mm radius | Projected changes covered | Positive lower bound with total constraint | Positive lower bound with pointwise constraint | Mean lower-bound lift |
|:---|---:|---:|---:|---:|
| Known positions | 350/350 | 50/350 | 216/350 | 68.55 mm² |
| Shared unknown shift | 70/70 | 10/70 | 53/70 | 75.13 mm² |

For the nominal DEM_02 readings from 5,902 to 45,002 cycles,
the shared-shift lower bound rises from 0 to **183.04 mm²**.
The upper bound stays at 2,367.40 mm², and the archived change is
1,150.69 mm². The order constraint prevents an apparent retreat at
unobserved transverse positions from cancelling growth forced by
the readings elsewhere.

All 2,432 known-position cases and 512 admitted shared-shift cases
cover their archived area changes across the registered radii and
specimen roles. In five roles, at least one full archived front exceeds
the fitted donor tube. The area-change coverage in those roles leaves
that profile-level discrepancy unresolved.

The exact lower bound integrates the positive part of the later lower
envelope minus the earlier upper envelope. The independent audit checks
the gap integrals, coincidence constraints and interior shared shifts.
Continuous approximations to the envelopes preserve the donor tube.
An infimum over the slope-limited cones gives a slope-limited trend, and
the residual has range at most the fitted tube diameter.

The study reuses measured checkpoint order and modeled position errors.
The result concerns projected area over the observed span, with a
shared unknown shift or known coordinates. Independent unknown drift,
between-checkpoint behavior, optical calibration and inspection limits
remain open.

[Protocol](../../../../successors/crack-front-area-order-v1/protocol.json) ·
[Exact results](../../../../successors/crack-front-area-order-v1/results/study.json) ·
[Verification](crack-front-area-order-verification.json)
