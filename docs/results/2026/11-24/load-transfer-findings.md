# Cross-specimen transfer of nominal-load delamination rates

In **all 40 comparisons**, rates calibrated on one specimen require
a larger coordinate allowance on the other than a fit to that specimen
alone. This remains true when the most favorable rate vector is picked
from the entire training-optimal set. The best-tie penalty ranges from
**0.960 to 2.666 mm** across both transfer directions, all four shapes
and the five registered switch margins. Each value compares against
the held-out specimen's own optimum under the same shape and margin.
[Proof and scope](../../../../successors/load-transfer-v1/reference.md)

| Training → test | Switch margin | Test-only optimum (mm) | Frozen ordered rates (mm) | Best training tie (mm) |
| --- | ---: | ---: | ---: | ---: |
| DEM01 → DEM02 | 0% | 0.766 | 3.111 | 2.913 |
| DEM02 → DEM01 | 0% | 1.666 | 4.555 | 4.139 |
| DEM01 → DEM02 | 50% | 0.844 | 3.802 | 3.203 |
| DEM02 → DEM01 | 50% | 1.736 | 5.065 | 4.402 |

In the frozen-rate arm the held-out observations determine only the
initial coordinate and switch times allowed by each gap. The best-tie
arm additionally uses held-out observations to select the most
favorable training-optimal rates. It gives a retrospective lower
bound for transfer using a training-optimal rate vector.

Convexity reduces the error of the **frozen** rate vector in eight of
ten matched comparisons with the unrestricted ordered shape. For
DEM01 → DEM02 at 50% margin, the frozen allowance falls from 3.802
to 3.212 mm. Under favorable tie breaking convexity gives a smaller
error in two of the ten comparisons. The result distinguishes the
performance of the archived training witness from the best outcome
over all its training ties. [All 40 comparisons](../../../../successors/load-transfer-v1/results/study.json)

The audit reopens all 16,777 source observations, 46 observed blocks
and 52 planned slots, including the six absent slots and DEM02's
fixture-wire censoring. It checks 1,006,620 coordinate predictions,
2,640 transitions and 1,332 dual supporting rows. Two singular
numerical proposals were retained and a subsequent exact basis
certified the affected comparison. The transfer study and audit
reproduce byte for byte in Python 3.11 and 3.12. The native source
archive verifies the committed baseline separately.
[Audit](../../../../successors/load-transfer-v1/results/audit.json) ·
[Basis attempts](../../../../successors/load-transfer-v1/results/bases/m4-convex-s0.json) ·
[Verification](load-transfer-verification.json)

These comparisons reuse two previously exposed specimens. Physical
switch timing, metrology, drivers of the specimen difference, transfer
beyond the sampled load grid and fatigue life remain unresolved.
[Source experiment](https://doi.org/10.1016/j.ijfatigue.2023.107595)
