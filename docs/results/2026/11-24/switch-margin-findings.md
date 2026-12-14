# AE05 the coordinate cost of interior switch margins

Requiring the transition in every observed gap to sit at its midpoint raises
the shared-rate pooled minimum from **1.949725 to 2.238666 mm**. The increase
is **0.288941 mm**. Allowing separate rates for each record lowers the midpoint
minimum to **1.735975 mm**. Thus a single shared rate function costs an
additional **0.502691 mm** at the midpoint, compared with **0.283985 mm**
when endpoints are permitted. These are optima for the stated continuous
piecewise-affine model under the reported cycle coordinates and nominal load
groups. [Exact cases](../../../../successors/switch-margin-v1/results/study.json)

Margin is the fraction of each intersample gap excluded from **each** end.
At 50%, only the midpoint remains. The table rounds the rationals to six
decimals in mm. The pooled separate-rate minimum equals DEM01 at every
listed margin. The zero-margin row is the accepted earlier result.

| Margin | DEM01 | DEM02 | Pool with separate rates | Pool with shared rates |
| --- | ---: | ---: | ---: | ---: |
| 0% | 1.665740 | 0.766275 | 1.665740 | 1.949725 |
| 1% | 1.667511 | 0.767774 | 1.667511 | 1.951565 |
| 10% | 1.683342 | 0.781703 | 1.683342 | 1.979250 |
| 25% | 1.707114 | 0.806019 | 1.707114 | 2.055829 |
| 50% | 1.735975 | 0.843854 | 1.735975 | 2.238666 |

The old dual support and a positive opposite slack give an explicit positive
error penalty for **every positive margin**, including margins below 1%.
The proof extends the earlier result about nonattainment to an inequality on
all feasible profiles. Mixing the old solution with a midpoint seed gives an
upper profile approaching the closed-gap optimum as the margin tends to zero.
Monotonicity also bounds every intermediate optimum between adjacent solved
points. Exact attainment has been checked at the 16 listed positive roles.
[Whole-interval bounds](../../../../successors/switch-margin-v1/reference.md)

All 16,777 rows, 100,662 numeric slots, 46 observed blocks and six absent
slots retain their source meaning. The auditor reconstructs 201,324 source
prediction roles, 528 bridges, 453 dual terms and four continuum bounds.
Four pooled fits are composed from the two single-record fits at each
margin. The shared midpoint required three proposals. Its first two bases
were singular in exact arithmetic and remain recorded. Across all cases,
12 of 14 proposals passed exact reconstruction. Replay uses the accepted
bases and does not repeat floating discovery.

Five authored controls pass per interpreter. The exact study and audit
reproduce in Python 3.11 and 3.12. Six altered reports are refused. Three
FND envelopes pass, with twelve refusal controls. Thirteen native regression
commands pass under their recorded interpreters. The historical strict
Python 3.11 native replay failure remains a separate result. The reported
resolution is still not a calibrated coordinate error. Fixture-stop
censoring, actual timing, load verification, physical damage law, lifetime,
physical validation and operating authority remain separate. Fresh source
export and installation remain storage-gated.
[Audit](../../../../successors/switch-margin-v1/results/audit.json) ·
[Portable evidence](switch-margin-portable.json) · [Verification](switch-margin-verification.json)
