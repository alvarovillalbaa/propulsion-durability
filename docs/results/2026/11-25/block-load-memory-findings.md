# Prior load improves delamination forecasts on the repeated schedule

With a 1,000-cycle taper, a transient proportional to the preceding
decrease in nominal energy release rate lowers the pooled equal-block
mean absolute error from **0.417 to 0.400 mm**. Error falls in both
cross-specimen directions. The matched transient that uses elapsed
time alone gives **0.414 mm**. Weighting every coordinate equally,
the decrease from the constant-rate fit is **0.411 to 0.338 mm**.
[Frozen protocol](../../../../successors/block-load-memory-v1/protocol.json) ·
[Jensen et al. source study](https://doi.org/10.1016/j.ijfatigue.2023.107595) ·
[Raw data](https://data.mendeley.com/datasets/gj69dy4pcp/1)

| Target specimen | Blocks | Constant rate (mm) | Same early term in every block (mm) | Downward step (mm) | Upward step (mm) |
| --- | ---: | ---: | ---: | ---: | ---: |
| DEM02 | 19 | 0.358 | 0.348 | 0.323 | 0.351 |
| DEM01 | 25 | 0.461 | 0.464 | 0.459 | 0.511 |
| Pooled | 44 | 0.417 | 0.414 | 0.400 | 0.442 |

The downward-step forecast beats the constant rate in 13 of 44
blocks, ties in 18 and raises the error in 13. In the 23 actual
downward transitions, pooled equal-block error falls from
0.400 to 0.372 mm. That subgroup improves on DEM02 and worsens
from 0.401 to 0.414 mm on DEM01. When the taper is shortened to
200 cycles, the primary improvement over constant rate holds only on
DEM02. The 5,000-cycle taper improves the constant comparator in both
directions.

On the 38 blocks with a load pair represented in training, the primary
arm reduces equal-block MAE from 0.419 to 0.395 mm. The six blocks
after previously unseen load pairs all belong to the tail of DEM01.
Equal-block MAE rises from 0.401 to 0.432 mm in that stratum.
Weighting individual coordinates, the same stratum improves from
0.531 to 0.301 mm. The six blocks provide four previously unseen
directed load pairs.
[All per-block results and fitted coefficients](../../../../successors/block-load-memory-v1/results/study.json)

## Scope and verification

The exact fit uses reported crack-coordinate increments and the
nominal previous and current energy release rate labels. It never
uses the reported smoothed derivative as an input. The first
recorded coordinate anchors each prediction. Observed block age
measures elapsed cycles from that anchor. Among 46 observed blocks,
two lack a recorded predecessor. The study scores all 15,821 later
coordinates in the other 44 blocks and preserves the six absent slots
and the recorded test interruption.

The two specimens follow one archived schedule with different
observed endpoints. The result is conditional on its nominal loads
and sampled query cycles. Independent loading schedules, mechanisms
and component lifetime remain unverified. Exact rational
reconstruction checks 158,210 signed prediction errors and 180
coefficient optimality conditions. Python 3.11, Python 3.12 and
the network-denied source export reproduce both result files.
[Audit](../../../../successors/block-load-memory-v1/results/audit.json) ·
[Verification](block-load-memory-verification.json)
